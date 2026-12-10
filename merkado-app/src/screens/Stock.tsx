import { useState } from 'react';
import { Check } from 'lucide-react';
import { useProducts } from '../hooks/useProducts';
import { saveStockCounts } from '../lib/events';
import { CategoryChips } from '../components/CategoryChips';
import { filterProducts } from '../components/filterProducts';
import { useI18n } from '../components/i18nContext';
import { availableCategories, filterByCategory, type CategoryId } from '../components/productCategories';
import { SearchBar } from '../components/SearchBar';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Stock.module.css';

export function Stock() {
  const { products } = useProducts();
  const { t } = useI18n();
  const toast = useToast();
  const [values, setValues] = useState<Record<number, string>>({});
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryId>('all');
  const [onlyFilled, setOnlyFilled] = useState(false);
  const [saving, setSaving] = useState(false);

  const filled = Object.entries(values).filter(([, v]) => v !== '');
  const categories = availableCategories(products);
  const base = onlyFilled && filled.length > 0 ? products.filter((p) => (values[p.product_id] ?? '') !== '') : products;
  const filtered = filterProducts(filterByCategory(base, category), query);
  const isFiltering = query.trim() !== '' || category !== 'all' || onlyFilled;

  async function save() {
    if (filled.length === 0 || saving) return;
    const counts: Record<number, number> = {};
    for (const [id, v] of filled) counts[Number(id)] = Number(v);
    setSaving(true);
    try {
      await saveStockCounts(counts);
      setValues({});
      setQuery('');
      setCategory('all');
      setOnlyFilled(false);
      navigator.vibrate?.(30);
      toast(t.stock.savedToast);
    } catch (err) {
      toast(t.notSaved(err instanceof Error ? err.message : String(err)), 'error');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className={`${ui.screen} ${styles.screen}`}>
      <header className={ui.header}>
        <h1 className={ui.title}>{t.stock.title}</h1>
        {filled.length > 0 && (
          <button
            type="button"
            className={`${ui.btn} ${ui.ghost}`}
            onClick={() => setOnlyFilled((v) => !v)}
          >
            {onlyFilled ? t.stock.allBtn : t.stock.countedBtn(filled.length)}
          </button>
        )}
      </header>
      <p className={ui.muted}>{t.stock.help}</p>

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
                    setOnlyFilled(false);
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
            <ul className={styles.list}>
              {filtered.map((p) => {
                const id = `count-${p.product_id}`;
                const val = values[p.product_id] ?? '';
                return (
                  <li key={p.product_id} className={styles.row} data-filled={val !== ''}>
                    <label htmlFor={id} className={styles.name}>
                      {p.product}
                      {p.unit !== 'pc' && <span className={ui.muted}>{p.unit}</span>}
                    </label>
                    <input
                      id={id}
                      className={`${ui.input} ${styles.count} tabular`}
                      inputMode="numeric"
                      pattern="[0-9]*"
                      enterKeyHint="next"
                      autoComplete="off"
                      placeholder="0"
                      value={val}
                      onChange={(e) => {
                        const v = e.target.value.replace(/\D/g, '').slice(0, 5);
                        setValues((prev) => ({ ...prev, [p.product_id]: v }));
                      }}
                    />
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}

      <div className={ui.stickyFooter}>
        <button
          type="button"
          className={`${ui.btn} ${ui.primary} ${ui.large} ${ui.block}`}
          disabled={filled.length === 0 || saving}
          onClick={save}
        >
          <Check size={24} strokeWidth={2.5} aria-hidden />
          {t.stock.saveCounts(filled.length)}
        </button>
      </div>
    </div>
  );
}
