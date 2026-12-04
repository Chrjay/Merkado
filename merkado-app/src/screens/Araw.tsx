import { useState } from 'react';
import { Check, CloudRain, DoorClosed, PackageX } from 'lucide-react';
import { useOutbox } from '../hooks/useOutbox';
import { useProducts } from '../hooks/useProducts';
import { saveDayEvent } from '../lib/events';
import { manilaDate } from '../lib/time';
import { CategoryChips } from '../components/CategoryChips';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { markLogged, useLoggedToday } from '../components/dayLog';
import { filterProducts } from '../components/filterProducts';
import { useI18n } from '../components/i18nContext';
import { availableCategories, filterByCategory, type CategoryId } from '../components/productCategories';
import { SearchBar } from '../components/SearchBar';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Araw.module.css';

export function Araw() {
  const { products } = useProducts();
  const { pending, rejected } = useOutbox();
  const { t } = useI18n();
  const toast = useToast();
  const today = manilaDate();
  const local = useLoggedToday(today);

  const logged = new Set(local);
  for (const row of [...pending, ...rejected]) {
    const e = row.event;
    if (e.date !== today) continue;
    if (e.type === 'rainy' || e.type === 'closed') logged.add(e.type);
    if (e.type === 'stockout') logged.add(`stockout:${e.product_id}`);
  }

  const [ticked, setTicked] = useState<Set<number>>(new Set());
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryId>('all');
  const [confirmClosed, setConfirmClosed] = useState(false);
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

  const saveStockouts = () =>
    run(async () => {
      for (const id of ticked) {
        await saveDayEvent('stockout', id);
        markLogged(today, `stockout:${id}`);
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
          disabled={rainyLogged || busy}
          onClick={() =>
            run(async () => {
              await saveDayEvent('rainy');
              markLogged(today, 'rainy');
            }, t.araw.rainyToast)
          }
        >
          {rainyLogged ? <Check size={28} strokeWidth={2.5} aria-hidden /> : <CloudRain size={28} aria-hidden />}
          <span className={styles.dayLabel}>{t.araw.rainy}</span>
          {rainyLogged && <span className={styles.dayState}>{t.araw.loggedToday}</span>}
        </button>

        <button
          type="button"
          className={`${styles.dayButton} ${styles.closed}`}
          data-done={closedLogged}
          disabled={closedLogged || busy}
          onClick={() => setConfirmClosed(true)}
        >
          {closedLogged ? <Check size={28} strokeWidth={2.5} aria-hidden /> : <DoorClosed size={28} aria-hidden />}
          <span className={styles.dayLabel}>{t.araw.closed}</span>
          {closedLogged && <span className={styles.dayState}>{t.araw.loggedToday}</span>}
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
                    <li key={p.product_id}>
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
            await saveDayEvent('closed');
            markLogged(today, 'closed');
          }, t.araw.closedToast);
        }}
      />
    </div>
  );
}
