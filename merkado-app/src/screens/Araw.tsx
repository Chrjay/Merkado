import { useState } from 'react';
import { Check, CloudRain, DoorClosed, PackageX, Undo2 } from 'lucide-react';
import { useOutbox } from '../hooks/useOutbox';
import { useProducts } from '../hooks/useProducts';
import { cancelDayEvent, saveDayEvent } from '../lib/events';
import { manilaDate } from '../lib/time';
import { CategoryChips } from '../components/CategoryChips';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { markLogged, unmarkLogged, useLoggedToday } from '../components/dayLog';
import { filterProducts } from '../components/filterProducts';
import { useI18n } from '../components/i18nContext';
import { availableCategories, filterByCategory, type CategoryId } from '../components/productCategories';
import { SearchBar } from '../components/SearchBar';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Araw.module.css';

type PendingCancel =
  | { type: 'rainy'; label: string }
  | { type: 'closed'; label: string }
  | { type: 'stockout'; product_id: number; label: string };

export function Araw() {
  const { products } = useProducts();
  const { pending, rejected } = useOutbox();
  const { t } = useI18n();
  const toast = useToast();
  const today = manilaDate();
  const local = useLoggedToday(today);

  const logged = new Set(local);
  // If a day event was rejected by the server, don't claim it was logged unless
  // a newer pending event re-queued it below.
  for (const row of rejected) {
    const e = row.event;
    if (e.date !== today) continue;
    if (e.type === 'rainy' || e.type === 'closed') logged.delete(e.type);
    if (e.type === 'stockout') logged.delete(`stockout:${e.product_id}`);
  }
  for (const row of pending) {
    const e = row.event;
    if (e.date !== today) continue;
    if (e.type === 'rainy' || e.type === 'closed') logged.add(e.type);
    if (e.type === 'stockout') logged.add(`stockout:${e.product_id}`);
    if (e.type === 'void_day_event') {
      if (e.event_type === 'stockout' && e.product_id !== undefined) logged.delete(`stockout:${e.product_id}`);
      else if (e.event_type === 'rainy' || e.event_type === 'closed') logged.delete(e.event_type);
    }
  }

  const [ticked, setTicked] = useState<Set<number>>(new Set());
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryId>('all');
  const [confirmClosed, setConfirmClosed] = useState(false);
  const [canceling, setCanceling] = useState<PendingCancel | null>(null);
  const [busy, setBusy] = useState(false);

  const categories = availableCategories(products);
  const filtered = filterProducts(filterByCategory(products, category), query);
  const isFiltering = query.trim() !== '' || category !== 'all';

  function toggle(id: number) {
    setTicked((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function run(action: () => Promise<void>, success: string) {
    setBusy(true);
    try {
      await action();
      navigator.vibrate?.(30);
      toast(success);
    } catch (err) {
      toast(t.notSaved(err instanceof Error ? err.message : String(err)), 'error');
    } finally {
      setBusy(false);
    }
  }

  async function confirmCancel() {
    if (!canceling) return;
    const target = canceling;
    setCanceling(null);
    setBusy(true);
    try {
      const result =
        target.type === 'stockout'
          ? await cancelDayEvent('stockout', target.product_id)
          : await cancelDayEvent(target.type);
      unmarkLogged(today, target.type === 'stockout' ? `stockout:${target.product_id}` : target.type);
      navigator.vibrate?.(30);
      toast(result === 'removed-from-outbox' ? t.araw.canceledToast : t.araw.canceledQueuedToast);
    } catch (err) {
      toast(t.notSaved(err instanceof Error ? err.message : String(err)), 'error');
    } finally {
      setBusy(false);
    }
  }

  const saveStockouts = () =>
    run(async () => {
      for (const id of ticked) {
        const ev = await saveDayEvent('stockout', id);
        markLogged(ev.date, `stockout:${id}`);
      }
      setTicked(new Set());
      setQuery('');
      setCategory('all');
    }, t.araw.stockoutToast);

  const rainyLogged = logged.has('rainy');
  const closedLogged = logged.has('closed');

  return (
    <div className={`${ui.screen} ${styles.screen}`}>
      <header className={ui.header}>
        <h1 className={ui.title}>{t.araw.title}</h1>
      </header>

      <div className={styles.dayActions}>
        <button
          type="button"
          className={styles.dayButton}
          data-done={rainyLogged}
          disabled={busy}
          onClick={() => {
            if (rainyLogged) {
              setCanceling({ type: 'rainy', label: t.araw.rainy });
              return;
            }
            void run(async () => {
              const ev = await saveDayEvent('rainy');
              markLogged(ev.date, 'rainy');
            }, t.araw.rainyToast);
          }}
        >
          {rainyLogged ? <Check size={28} strokeWidth={2.5} aria-hidden /> : <CloudRain size={28} aria-hidden />}
          <span className={styles.dayLabel}>{t.araw.rainy}</span>
          {rainyLogged && (
            <>
              <span className={styles.dayState}>{t.araw.loggedToday}</span>
              <span className={styles.dayUndo}>
                <Undo2 size={14} aria-hidden />
                {t.araw.tapToCancel}
              </span>
            </>
          )}
        </button>

        <button
          type="button"
          className={`${styles.dayButton} ${styles.closed}`}
          data-done={closedLogged}
          disabled={busy}
          onClick={() => {
            if (closedLogged) {
              setCanceling({ type: 'closed', label: t.araw.closed });
              return;
            }
            setConfirmClosed(true);
          }}
        >
          {closedLogged ? <Check size={28} strokeWidth={2.5} aria-hidden /> : <DoorClosed size={28} aria-hidden />}
          <span className={styles.dayLabel}>{t.araw.closed}</span>
          {closedLogged && (
            <>
              <span className={styles.dayState}>{t.araw.loggedToday}</span>
              <span className={styles.dayUndo}>
                <Undo2 size={14} aria-hidden />
                {t.araw.tapToCancel}
              </span>
            </>
          )}
        </button>
      </div>

      <section className={ui.section} aria-labelledby="ubos-title">
        <div className={styles.sectionHead}>
          <PackageX size={22} aria-hidden className={styles.sectionIcon} />
          <h2 id="ubos-title" className={ui.sectionTitle}>
            {t.araw.stockoutTitle}
          </h2>
        </div>
        <p className={ui.muted}>{t.araw.stockoutHelp}</p>

        {products.length === 0 ? (
          <p className={ui.empty}>{t.noProducts}</p>
        ) : (
          <>
            <div className={ui.stickyControls}>
              <SearchBar value={query} onChange={setQuery} />
              <CategoryChips options={categories} value={category} onChange={setCategory} />
              {isFiltering && (
                <div className={ui.filterMeta}>
                  <span className="tabular">{t.nOfTotal(filtered.length, products.length)}</span>
                  <button
                    type="button"
                    className={styles.clearBtn}
                    onClick={() => {
                      setQuery('');
                      setCategory('all');
                    }}
                  >
                    {t.showAll}
                  </button>
                </div>
              )}
            </div>

            {filtered.length === 0 ? (
              <p className={ui.empty}>{t.noMatchingProducts}</p>
            ) : (
              <ul className={styles.checklist}>
                {filtered.map((p) => {
                  const done = logged.has(`stockout:${p.product_id}`);
                  const checked = done || ticked.has(p.product_id);
                  return (
                    <li key={p.product_id} className={styles.rowWrap} data-done={done}>
                      <label className={styles.checkRow} data-done={done} data-ticked={!done && checked}>
                        <input
                          type="checkbox"
                          className={styles.checkbox}
                          checked={checked}
                          disabled={done}
                          onChange={() => toggle(p.product_id)}
                        />
                        <span className={styles.checkName}>
                          {p.product}
                          {p.unit !== 'pc' && <span className={ui.muted}> · {p.unit}</span>}
                        </span>
                        {done && <span className={styles.tag}>{t.araw.loggedTag}</span>}
                      </label>
                      {done && (
                        <button
                          type="button"
                          className={`${ui.btn} ${ui.secondary} ${styles.undoBtn}`}
                          disabled={busy}
                          aria-label={t.araw.undoStockoutAria(p.product)}
                          onClick={() =>
                            setCanceling({ type: 'stockout', product_id: p.product_id, label: p.product })
                          }
                        >
                          <Undo2 size={18} aria-hidden />
                          {t.araw.undoBtn}
                        </button>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
          </>
        )}
      </section>

      <div className={ui.stickyFooter}>
        <button
          type="button"
          className={`${ui.btn} ${ui.primary} ${ui.large} ${ui.block}`}
          disabled={ticked.size === 0 || busy}
          onClick={saveStockouts}
        >
          <Check size={24} strokeWidth={2.5} aria-hidden />
          {t.araw.saveStockouts(ticked.size)}
        </button>
      </div>

      <ConfirmDialog
        open={confirmClosed}
        title={t.araw.closedDialogTitle}
        message={t.araw.closedDialogMessage}
        confirmLabel={t.araw.closedDialogConfirm}
        onCancel={() => setConfirmClosed(false)}
        onConfirm={async () => {
          setConfirmClosed(false);
          await run(async () => {
            const ev = await saveDayEvent('closed');
            markLogged(ev.date, 'closed');
          }, t.araw.closedToast);
        }}
      />

      <ConfirmDialog
        open={canceling !== null}
        title={canceling ? t.araw.cancelDialogTitle(canceling.label) : ''}
        message={t.araw.cancelDialogMessage}
        confirmLabel={t.araw.cancelDialogConfirm}
        danger
        onCancel={() => setCanceling(null)}
        onConfirm={confirmCancel}
      />
    </div>
  );
}
