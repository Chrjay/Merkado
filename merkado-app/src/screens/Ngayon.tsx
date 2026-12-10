import { useState } from 'react';
import { Clock, CloudCheck, CloudOff, RefreshCw, Trash2, TriangleAlert, Undo2 } from 'lucide-react';
import { useClockCheck } from '../hooks/useClockCheck';
import { useOutbox } from '../hooks/useOutbox';
import { useProducts } from '../hooks/useProducts';
import { useSync } from '../hooks/useSync';
import { useTodaySales } from '../hooks/useTodaySales';
import { deleteOutboxRow, voidSale } from '../lib/events';
import type { AppEvent, OutboxRow } from '../types/events';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { formatClock, formatPeso, formatTimestamp } from '../components/format';
import { useI18n } from '../components/i18nContext';
import { SyncBadge } from '../components/SyncBadge';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Ngayon.module.css';

type Sale = ReturnType<typeof useTodaySales>['sales'][number];

function isNetworkError(message: string | null): boolean {
  return message !== null && /fetch|network|offline|load failed|timed? ?out/i.test(message);
}

export function Ngayon() {
  const { sales, totalPeso, totalUnits } = useTodaySales();
  const { pending, rejected, unsentCount } = useOutbox();
  const { status, lastSyncAt, lastError, trigger } = useSync();
  const { warning } = useClockCheck();
  const { products } = useProducts();
  const { t } = useI18n();
  const toast = useToast();

  const [voiding, setVoiding] = useState<Sale | null>(null);
  const [removing, setRemoving] = useState<OutboxRow | null>(null);

  const names = new Map(products.map((p) => [p.product_id, p.product]));
  const prices = new Map(products.map((p) => [p.product_id, p.price]));
  const productName = (id: number) => names.get(id) ?? t.ngayon.fallbackProduct(id);
  const voidQueued = new Set(
    pending.flatMap((r) => (r.event.type === 'void' ? [r.event.trans_id] : [])),
  );

  const byPayment = { Cash: 0, GCash: 0, Utang: 0 };
  let activeSalesCount = 0;
  for (const s of sales) {
    if (s.voided || voidQueued.has(s.trans_id)) continue;
    activeSalesCount += 1;
    const saleTotal = s.items.reduce(
      (sum, i) => sum + (i.unit_price ?? prices.get(i.product_id) ?? 0) * i.qty,
      0,
    );
    byPayment[s.payment] = Math.round((byPayment[s.payment] + saleTotal) * 100) / 100;
  }

  function describe(event: AppEvent): string {
    switch (event.type) {
      case 'sale':
        return event.items.map((i) => `${i.qty}× ${productName(i.product_id)}`).join(', ');
      case 'stockout':
        return productName(event.product_id);
      case 'stock_count':
        return `${productName(event.product_id)}: ${event.count}`;
      case 'void':
        return event.trans_id;
      case 'void_day_event':
        return event.event_type === 'stockout' && event.product_id !== undefined
          ? productName(event.product_id)
          : t.ngayon.eventLabels[event.event_type];
      default:
        return event.date;
    }
  }

  return (
    <div className={ui.screen}>
      <header className={ui.header}>
        <h1 className={ui.title}>{t.ngayon.title}</h1>
        <SyncBadge status={status} unsentCount={unsentCount} />
      </header>

      {warning && (
        <p className={ui.notice} role="alert">
          <Clock size={20} aria-hidden />
          <span>{warning}</span>
        </p>
      )}

      <section className={styles.summaryCard} aria-label={t.ngayon.summaryLabel}>
        <div className={styles.summary}>
          <div>
            <span className={ui.muted}>{t.ngayon.totalToday}</span>
            <span className={`${styles.bigNumber} tabular`} data-testid="today-total">
              {formatPeso(totalPeso)}
            </span>
          </div>
          <div className={styles.units}>
            <span className={`${styles.unitsNumber} tabular`}>{totalUnits}</span>
            <span className={ui.muted}>{t.ngayon.piecesAndSales(totalUnits, activeSalesCount)}</span>
          </div>
        </div>
        <div className={styles.breakdown} aria-label={t.ngayon.breakdownLabel}>
          {(['Cash', 'GCash', 'Utang'] as const).map((method) => (
            <div key={method} className={styles.breakdownItem}>
              <span className={styles.breakdownLabel}>{t.payment.labels[method]}</span>
              <span className={`${styles.breakdownValue} tabular`}>{formatPeso(byPayment[method])}</span>
            </div>
          ))}
        </div>
      </section>

      <div className={styles.syncRow}>
        <button
          type="button"
          className={`${ui.btn} ${ui.secondary} ${styles.sendBtn}`}
          onClick={trigger}
          disabled={status === 'syncing'}
        >
          <RefreshCw size={20} aria-hidden className={status === 'syncing' ? styles.spin : undefined} />
          {t.ngayon.send}
        </button>
        <p className={ui.muted} data-testid="unsent-count">
          {unsentCount === 0 ? t.ngayon.noneUnsent : t.ngayon.nUnsent(unsentCount)}
          {lastSyncAt !== null && <>{t.ngayon.lastSent(formatTimestamp(lastSyncAt))}</>}
        </p>
      </div>
      {(status === 'offline' || (status === 'error' && isNetworkError(lastError))) && unsentCount > 0 && (
        <p className={ui.notice}>
          <CloudOff size={20} aria-hidden />
          <span>{t.ngayon.offlineNotice}</span>
        </p>
      )}
      {status === 'error' && lastError && !isNetworkError(lastError) && (
        <p className={`${ui.notice} ${ui.noticeDanger}`}>
          <TriangleAlert size={20} aria-hidden />
          <span>{t.ngayon.sendError(lastError)}</span>
        </p>
      )}

      {rejected.length > 0 && (
        <section className={ui.section} aria-labelledby="rejected-title">
          <h2 id="rejected-title" className={ui.sectionTitle}>
            {t.ngayon.rejectedTitle(rejected.length)}
          </h2>
          <ul className={styles.list}>
            {rejected.map((row) => (
              <li key={row.seq ?? row.event.id} className={styles.rejected}>
                <div className={styles.saleMain}>
                  <span className={styles.saleTitle}>
                    {t.ngayon.eventLabels[row.event.type]} · {formatClock(row.event.time)}
                  </span>
                  <span className={styles.items}>{describe(row.event)}</span>
                  <span className={styles.reason}>
                    {t.ngayon.reasonPrefix} {row.reason ?? t.ngayon.noReason}
                  </span>
                </div>
                <button
                  type="button"
                  className={`${ui.btn} ${ui.dangerGhost}`}
                  onClick={() => setRemoving(row)}
                  disabled={row.seq === undefined}
                >
                  <Trash2 size={20} aria-hidden />
                  {t.ngayon.deleteBtn}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className={ui.section} aria-labelledby="sales-title">
        <h2 id="sales-title" className={ui.sectionTitle}>
          {t.ngayon.salesTitle}
        </h2>
        {sales.length === 0 ? (
          <p className={ui.empty}>{t.ngayon.noSalesToday}</p>
        ) : (
          <ul className={styles.list}>
            {[...sales]
              .sort((a, b) => b.sale_time.localeCompare(a.sale_time))
              .map((sale) => {
                const queued = voidQueued.has(sale.trans_id);
                const total = sale.items.reduce(
                  (sum, i) => sum + (i.unit_price ?? prices.get(i.product_id) ?? 0) * i.qty,
                  0,
                );
                return (
                  <li key={sale.trans_id} className={styles.sale} data-voided={sale.voided || queued}>
                    <div className={styles.saleMain}>
                      <span className={styles.saleTitle}>
                        <span className="tabular">{formatClock(sale.sale_time)}</span>
                        <span className={styles.payment} data-payment={sale.payment}>
                          {t.payment.labels[sale.payment]}
                        </span>
                      </span>
                      <span className={styles.items}>
                        {sale.items.map((i) => `${i.qty}× ${productName(i.product_id)}`).join(', ')}
                      </span>
                      <span className={styles.status}>
                        {queued ? (
                          <>{t.ngayon.voidQueued}</>
                        ) : sale.voided ? (
                          <>{t.ngayon.voided}</>
                        ) : sale.synced ? (
                          <>
                            <CloudCheck size={16} aria-hidden /> {t.ngayon.synced}
                          </>
                        ) : (
                          <span className={styles.unsent}>
                            <CloudOff size={16} aria-hidden /> {t.ngayon.unsent}
                          </span>
                        )}
                      </span>
                    </div>
                    <div className={styles.saleSide}>
                      <span className={`${styles.saleTotal} tabular`}>{formatPeso(total)}</span>
                      {!sale.voided && !queued && (
                        <button
                          type="button"
                          className={`${ui.btn} ${ui.secondary}`}
                          onClick={() => setVoiding(sale)}
                          aria-label={t.ngayon.voidAria(formatClock(sale.sale_time))}
                        >
                          <Undo2 size={20} aria-hidden />
                          {t.ngayon.voidBtn}
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
          </ul>
        )}
      </section>

      <ConfirmDialog
        open={voiding !== null}
        title={t.ngayon.voidDialogTitle}
        message={
          voiding && (
            <>
              {formatClock(voiding.sale_time)} · {t.payment.labels[voiding.payment]}
              <br />
              {voiding.items.map((i) => `${i.qty}× ${productName(i.product_id)}`).join(', ')}
            </>
          )
        }
        confirmLabel={t.ngayon.voidDialogConfirm}
        danger
        onCancel={() => setVoiding(null)}
        onConfirm={async () => {
          if (!voiding) return;
          try {
            const result = await voidSale(voiding.trans_id);
            toast(result === 'removed-from-outbox' ? t.ngayon.voidRemovedToast : t.ngayon.voidQueuedToast);
          } catch (err) {
            toast(t.ngayon.voidFailed(err instanceof Error ? err.message : String(err)), 'error');
          }
          setVoiding(null);
        }}
      />

      <ConfirmDialog
        open={removing !== null}
        title={t.ngayon.deleteDialogTitle}
        message={t.ngayon.deleteDialogMessage}
        confirmLabel={t.ngayon.deleteDialogConfirm}
        danger
        onCancel={() => setRemoving(null)}
        onConfirm={async () => {
          if (removing?.seq !== undefined) await deleteOutboxRow(removing.seq);
          setRemoving(null);
        }}
      />
    </div>
  );
}
