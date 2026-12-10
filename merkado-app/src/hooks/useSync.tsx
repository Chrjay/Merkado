import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { createSyncEngine, type SyncEngine } from '../lib/sync';
import { registerSyncTrigger } from '../lib/events';
import { db, type ServerSale } from '../lib/db';
import { supabase } from '../lib/supabase';
import { manilaDate } from '../lib/time';
import { submitResultSchema, type AppEvent, type SubmitResult, type Payment, type SaleLine } from '../types/events';
import type { Json } from '../types/database';
import { useAuth } from './useAuth';

export type SyncStatus = 'idle' | 'syncing' | 'offline' | 'error';

export interface SyncState {
  status: SyncStatus;
  lastSyncAt: number | null;
  lastError: string | null;
  trigger(): void;
  clockSkewMs: number | null;
}

const SyncContext = createContext<SyncState | null>(null);

const SYNC_INTERVAL_MS = 60_000;
const BATCH_SIZE = 50;

/** Submit a batch of events through the submit_events RPC. */
async function submitEvents(events: AppEvent[]): Promise<SubmitResult> {
  if (!supabase) throw new Error('offline: no supabase client');
  const { data, error } = await supabase.rpc('submit_events', {
    p_events: events as unknown as Json,
  });
  if (error) throw new Error(error.message);
  const parsed = submitResultSchema.safeParse(data);
  if (!parsed.success) throw new Error('Invalid server response');
  return parsed.data;
}

/** Fetch today's and yesterday's (Manila) non-deleted sales plus their lines. */
async function fetchTodaySales(): Promise<ServerSale[]> {
  if (!supabase) return [];
  const today = manilaDate();
  const yesterday = manilaDate(new Date(Date.now() - 24 * 60 * 60 * 1000));
  const { data, error } = await supabase
    .from('sales')
    .select('trans_id, sale_date, sale_time, payment, voided, sale_items(product_id, qty, unit_price)')
    .gte('sale_date', yesterday <= today ? yesterday : today);
  if (error) throw new Error(error.message);

  type Row = {
    trans_id: string;
    sale_date: string;
    sale_time: string;
    payment: string;
    voided: boolean;
    sale_items: { product_id: number; qty: number; unit_price: number | null }[] | null;
  };
  return ((data ?? []) as unknown as Row[]).map((r) => ({
    trans_id: r.trans_id,
    sale_date: r.sale_date,
    sale_time: r.sale_time,
    payment: r.payment as Payment,
    voided: r.voided,
    items: (r.sale_items ?? []) as SaleLine[],
  }));
}

export function SyncProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const [status, setStatus] = useState<SyncStatus>('idle');
  const [lastSyncAt, setLastSyncAt] = useState<number | null>(null);
  const [lastError, setLastError] = useState<string | null>(null);
  const [clockSkewMs, setClockSkewMs] = useState<number | null>(null);

  const engineRef = useRef<SyncEngine | null>(null);
  if (engineRef.current === null) {
    engineRef.current = createSyncEngine({
      rpc: submitEvents,
      batchSize: BATCH_SIZE,
      refreshTodaySales: fetchTodaySales,
    });
  }

  const sessionRef = useRef(session);

  // failures drives exponential backoff via engine.nextDelayMs.
  const failuresRef = useRef(0);
  const nextAllowedAtRef = useRef(0);
  const backoffTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const inFlightRef = useRef(false);
  const queuedTriggerRef = useRef(false);
  const runSyncRef = useRef<(opts?: { manual?: boolean; refreshIfEmpty?: boolean }) => Promise<void>>(
    async () => {},
  );

  const clearBackoffTimer = useCallback(() => {
    if (backoffTimerRef.current !== null) {
      clearTimeout(backoffTimerRef.current);
      backoffTimerRef.current = null;
    }
  }, []);

  const runSync = useCallback(
    async (opts: { manual?: boolean; refreshIfEmpty?: boolean } = {}) => {
      const { manual = false, refreshIfEmpty = false } = opts;
      const engine = engineRef.current!;

      // Never hit RPCs before authentication completes.
      if (!sessionRef.current) return;

      if (typeof navigator !== 'undefined' && navigator.onLine === false) {
        clearBackoffTimer();
        setStatus('offline');
        return;
      }

      if (inFlightRef.current) {
        // Remember saves/triggers that arrived mid-sync so they flush immediately after.
        if (manual) queuedTriggerRef.current = true;
        return;
      }

      if (!manual && Date.now() < nextAllowedAtRef.current) {
        return;
      }

      clearBackoffTimer();
      inFlightRef.current = true;
      setStatus('syncing');

      let hadError: string | null = null;
      try {
        let totalSent = 0;
        while (true) {
          const report = await engine.syncOnce();
          if (report.error) {
            hadError = report.error;
            break;
          }
          totalSent += report.sent;
          const resolved = report.accepted + report.duplicates + report.rejected;
          // Drain remaining batches immediately when offline queue exceeds BATCH_SIZE,
          // stopping if a batch was partial or made no forward progress.
          if (report.sent < BATCH_SIZE || resolved === 0) break;
        }

        if (!hadError && totalSent === 0 && refreshIfEmpty && supabase) {
          try {
            const sales = await fetchTodaySales();
            await db.transaction('rw', db.todaySales, async () => {
              await db.todaySales.clear();
              await db.todaySales.bulkPut(sales);
            });
          } catch {
            // Non-fatal: keep cached todaySales until the next sync succeeds.
          }
        }

        if (hadError) {
          failuresRef.current += 1;
          const delay = engine.nextDelayMs(failuresRef.current);
          nextAllowedAtRef.current = Date.now() + delay;
          backoffTimerRef.current = setTimeout(() => {
            backoffTimerRef.current = null;
            void runSyncRef.current({ manual: false });
          }, delay);
          setStatus('error');
          setLastError(hadError);
        } else {
          failuresRef.current = 0;
          nextAllowedAtRef.current = 0;
          setLastError(null);
          setLastSyncAt(Date.now());
          setStatus('idle');
        }

        const skew = (await db.meta.get('server_skew_ms'))?.value;
        if (typeof skew === 'number') setClockSkewMs(skew);
      } catch (err) {
        hadError = err instanceof Error ? err.message : String(err);
        failuresRef.current += 1;
        const delay = engine.nextDelayMs(failuresRef.current);
        nextAllowedAtRef.current = Date.now() + delay;
        backoffTimerRef.current = setTimeout(() => {
          backoffTimerRef.current = null;
          void runSyncRef.current({ manual: false });
        }, delay);
        setStatus('error');
        setLastError(hadError);
      } finally {
        inFlightRef.current = false;
        if (!hadError && queuedTriggerRef.current) {
          queuedTriggerRef.current = false;
          setTimeout(() => void runSyncRef.current({ manual: true }), 0);
        }
      }
    },
    [clearBackoffTimer],
  );

  useEffect(() => {
    runSyncRef.current = runSync;
  }, [runSync]);

  const trigger = useCallback(() => {
    void runSync({ manual: true, refreshIfEmpty: true });
  }, [runSync]);

  // Register the trigger so events.ts can kick a sync after every save.
  useEffect(() => {
    registerSyncTrigger(trigger);
    return () => registerSyncTrigger(null);
  }, [trigger]);

  // Sync automatically as soon as the user logs in; reset transient state on logout.
  const userId = session?.user.id ?? null;
  useEffect(() => {
    sessionRef.current = session;
    if (!userId) {
      clearBackoffTimer();
      failuresRef.current = 0;
      nextAllowedAtRef.current = 0;
      queuedTriggerRef.current = false;
      const resetId = setTimeout(() => {
        setStatus('idle');
        setLastError(null);
      }, 0);
      return () => clearTimeout(resetId);
    }
    const startId = setTimeout(() => void runSync({ manual: true, refreshIfEmpty: true }), 0);
    return () => clearTimeout(startId);
  }, [session, userId, runSync, clearBackoffTimer]);

  // Triggers: 'online' event and a 60 s interval (gated by backoff).
  useEffect(() => {
    const onOnline = () => {
      failuresRef.current = 0;
      nextAllowedAtRef.current = 0;
      void runSync({ manual: true, refreshIfEmpty: true });
    };
    const onOffline = () => {
      clearBackoffTimer();
      setStatus('offline');
    };
    if (typeof window !== 'undefined') {
      window.addEventListener('online', onOnline);
      window.addEventListener('offline', onOffline);
    }
    const id = setInterval(() => void runSync({ manual: false }), SYNC_INTERVAL_MS);
    return () => {
      clearBackoffTimer();
      clearInterval(id);
      if (typeof window !== 'undefined') {
        window.removeEventListener('online', onOnline);
        window.removeEventListener('offline', onOffline);
      }
    };
  }, [runSync, clearBackoffTimer]);

  const value = useMemo<SyncState>(
    () => ({ status, lastSyncAt, lastError, trigger, clockSkewMs }),
    [status, lastSyncAt, lastError, trigger, clockSkewMs],
  );

  return <SyncContext.Provider value={value}>{children}</SyncContext.Provider>;
}

export function useSync(): SyncState {
  const ctx = useContext(SyncContext);
  if (!ctx) throw new Error('useSync must be used inside <SyncProvider>');
  return ctx;
}
