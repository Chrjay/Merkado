import { useLiveQuery } from 'dexie-react-hooks';
import { useI18n } from '../components/i18nContext';
import { db, type ServerSale } from '../lib/db';
import type { OutboxRow } from '../types/events';

export interface ClockCheckState {
  warning: string | null;
}

const TEN_MIN_MS = 10 * 60 * 1000;

export function useClockCheck(): ClockCheckState {
  const { t } = useI18n();
  const skew = useLiveQuery(() => db.meta.get('server_skew_ms'), [], undefined)?.value;
  const outbox =
    useLiveQuery(() => db.outbox.toArray(), [], [] as OutboxRow[]) ?? [];
  const serverSales =
    useLiveQuery(() => db.todaySales.toArray(), [], [] as ServerSale[]) ?? [];

  // 1) Phone clock more than 10 minutes off from the server.
  if (typeof skew === 'number' && Math.abs(skew) > TEN_MIN_MS) {
    const mins = Math.round(Math.abs(skew) / 60000);
    return {
      warning: t.clock.skew(mins),
    };
  }

  // 2) The most recently created pending sale is dated before an earlier
  //    recorded sale — the clock may have gone backwards.
  const pendingSales = outbox
    .filter((r) => r.status === 'pending' && r.event.type === 'sale')
    .sort((a, b) => (a.seq ?? 0) - (b.seq ?? 0));

  const latestPending = pendingSales.at(-1);
  if (latestPending) {
    const latestStamp = `${latestPending.event.date} ${latestPending.event.time}`;
    const earlierStamps = [
      ...serverSales.map((s) => `${s.sale_date} ${s.sale_time}`),
      ...pendingSales.slice(0, -1).map((r) => `${r.event.date} ${r.event.time}`),
    ].sort();
    const newestEarlier = earlierStamps.at(-1);
    if (newestEarlier && latestStamp < newestEarlier) {
      return { warning: t.clock.backwards };
    }
  }

  return { warning: null };
}
