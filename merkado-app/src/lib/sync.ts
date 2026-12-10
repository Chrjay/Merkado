import { db } from './db';
import type { AppEvent, OutboxRow, SubmitResult } from '../types/events';
import type { ServerSale } from './db';

export interface SyncReport {
  sent: number;
  accepted: number;
  duplicates: number;
  rejected: number;
  error?: string;
  serverTime?: string;
}

export interface SyncEngineOptions {
  /** Submits a batch of events to the server (supabase.rpc('submit_events')). */
  rpc: (events: AppEvent[]) => Promise<SubmitResult>;
  /** Clock source, injectable for tests. */
  now?: () => number;
  /** Max events per rpc call. Default 50. */
  batchSize?: number;
  /**
   * Refreshes the local todaySales cache from the server (sales + sale_items for
   * today and yesterday, Manila). Called after a sync that accepted sales.
   * Optional so the engine stays unit-testable without supabase.
   */
  refreshTodaySales?: () => Promise<ServerSale[]>;
}

export interface SyncEngine {
  syncOnce(): Promise<SyncReport>;
  nextDelayMs(failures: number): number;
}

const BACKOFF = [10_000, 30_000, 120_000, 300_000];

// Event IDs currently being sent to the server. Prevents voidSale/cancelDayEvent
// from silently deleting an outbox row while its RPC upload is already in flight.
const inFlightIds = new Set<string>();

export function isEventInFlight(id: string): boolean {
  return inFlightIds.has(id);
}

export function createSyncEngine(opts: SyncEngineOptions): SyncEngine {
  const now = opts.now ?? (() => Date.now());
  const batchSize = opts.batchSize ?? 50;
  let running = false;

  function nextDelayMs(failures: number): number {
    if (failures <= 0) return 0;
    const idx = Math.min(failures, BACKOFF.length) - 1;
    return BACKOFF[idx];
  }

  async function syncOnce(): Promise<SyncReport> {
    // Concurrency guard: a single loop, two syncs never run at once.
    if (running) {
      return { sent: 0, accepted: 0, duplicates: 0, rejected: 0 };
    }
    running = true;
    const batchIds: string[] = [];
    try {
      // Oldest-first batch of pending rows in strict insertion order (rejected rows are never resent).
      const batch = await db.outbox
        .where('status')
        .equals('pending')
        .sortBy('seq')
        .then((rows) => rows.slice(0, batchSize));

      if (batch.length === 0) {
        return { sent: 0, accepted: 0, duplicates: 0, rejected: 0 };
      }

      const events = batch.map((r) => r.event);
      for (const ev of events) {
        batchIds.push(ev.id);
        inFlightIds.add(ev.id);
      }

      let result: SubmitResult;
      try {
        result = await opts.rpc(events);
      } catch (err) {
        // Network / RPC error: bump attempts, keep rows pending for backoff.
        await db.transaction('rw', db.outbox, async () => {
          for (const row of batch) {
            if (row.seq != null) {
              await db.outbox.update(row.seq, { attempts: row.attempts + 1 });
            }
          }
        });
        return {
          sent: 0,
          accepted: 0,
          duplicates: 0,
          rejected: 0,
          error: err instanceof Error ? err.message : String(err),
        };
      }

      const byEventId = new Map<string, OutboxRow[]>();
      for (const row of batch) {
        const list = byEventId.get(row.event.id);
        if (list) list.push(row);
        else byEventId.set(row.event.id, [row]);
      }

      const removeIds = new Set<string>([...result.accepted, ...result.duplicates]);

      await db.transaction('rw', db.outbox, async () => {
        // Accepted + duplicates leave the outbox.
        for (const id of removeIds) {
          for (const row of byEventId.get(id) ?? []) {
            if (row.seq != null) await db.outbox.delete(row.seq);
          }
        }
        // Rejected rows stay, marked with the server's reason, not resent.
        for (const rej of result.rejected) {
          for (const row of byEventId.get(rej.id) ?? []) {
            if (row.seq != null) {
              await db.outbox.update(row.seq, { status: 'rejected', reason: rej.reason });
            }
          }
        }
      });

      // Clock-skew check against server_time (CONTRACT §6.2).
      if (result.server_time) {
        const serverMs = Date.parse(result.server_time);
        if (!Number.isNaN(serverMs)) {
          await db.meta.put({ key: 'server_skew_ms', value: serverMs - now() });
          await db.meta.put({ key: 'server_time', value: result.server_time });
        }
      }

      // Refresh todaySales cache whenever a sale or void was accepted or already present on server.
      const needsSalesRefresh = [...removeIds].some((id) =>
        (byEventId.get(id) ?? []).some(
          (row) => row.event.type === 'sale' || row.event.type === 'void',
        ),
      );
      if (needsSalesRefresh && opts.refreshTodaySales) {
        try {
          const sales = await opts.refreshTodaySales();
          await db.transaction('rw', db.todaySales, async () => {
            await db.todaySales.clear();
            await db.todaySales.bulkPut(sales);
          });
        } catch {
          // A failed refresh must not fail the whole sync; the next sync retries.
        }
      }

      return {
        sent: batch.length,
        accepted: result.accepted.length,
        duplicates: result.duplicates.length,
        rejected: result.rejected.length,
        serverTime: result.server_time,
      };
    } finally {
      for (const id of batchIds) inFlightIds.delete(id);
      running = false;
    }
  }

  return { syncOnce, nextDelayMs };
}
