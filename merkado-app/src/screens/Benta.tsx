import { useEffect, useState } from 'react';
import { Check, ChevronDown, ChevronUp, ShoppingBasket } from 'lucide-react';
import { useProducts } from '../hooks/useProducts';
import { addOne, cartTotal, cartUnits, setQty } from '../lib/cart';
import type { Product } from '../lib/db';
import { saveSale } from '../lib/events';
import type { Payment } from '../types/events';
import { CartList } from '../components/CartList';
import { useCart } from '../components/cartContext';
import { CategoryChips } from '../components/CategoryChips';
import { filterProducts } from '../components/filterProducts';
import { formatPeso } from '../components/format';
import { useI18n } from '../components/i18nContext';
import { PaymentButtons } from '../components/PaymentButtons';
import { availableCategories, filterByCategory, type CategoryId } from '../components/productCategories';
import { ProductGrid } from '../components/ProductGrid';
import { QtyDialog } from '../components/QtyDialog';
import { SearchBar } from '../components/SearchBar';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Benta.module.css';

export function Benta() {
  const { products } = useProducts();
  const { cart, setCart, isEmpty } = useCart();
  const { t } = useI18n();
  const toast = useToast();
  const [payment, setPayment] = useState<Payment | null>(null);
  const [editing, setEditing] = useState<Product | null>(null);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<CategoryId>('all');
  const [cartOpen, setCartOpen] = useState(false);
  const [saving, setSaving] = useState(false);

  // If a catalog refresh deactivates a product already in the cart, drop it so
  // the cart never contains hidden/inactive items that the server would reject.
  useEffect(() => {
    if (products.length === 0) return;
    const activeIds = new Set(products.map((p) => p.product_id));
    setCart((prev) => {
      const keys = Object.keys(prev);
      if (keys.every((id) => activeIds.has(Number(id)))) return prev;
      const next: Record<number, number> = {};
      for (const id of keys) {
        const pid = Number(id);
        if (activeIds.has(pid)) next[pid] = prev[pid];
      }
      return next;
    });
  }, [products, setCart]);

  const categories = availableCategories(products);
  const byCat = filterByCategory(products, category);
  const filtered = filterProducts(byCat, query);
  const isFiltering = query.trim() !== '' || category !== 'all';

  const total = cartTotal(cart, products);
  const units = cartUnits(cart);
  const lineCount = Object.values(cart).filter((q) => q > 0).length;
  const canSave = !isEmpty && payment !== null && !saving;
  const showDrawer = cartOpen && !isEmpty;

  async function save() {
    if (!canSave || payment === null) return;
    setSaving(true);
    try {
      await saveSale(cart, payment, products);
      setCart({});
      setPayment(null);
      setQuery('');
      setCartOpen(false);
      navigator.vibrate?.(30);
      toast(t.benta.savedToast);
    } catch (err) {
      toast(t.notSaved(err instanceof Error ? err.message : String(err)), 'error');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className={`${ui.screen} ${styles.screen}`}>
      <header className={ui.header}>
        <h1 className={ui.title}>{t.benta.title}</h1>
        {!isEmpty && (
          <button
            type="button"
            className={`${ui.btn} ${ui.ghost}`}
            onClick={() => {
              setCart({});
              setCartOpen(false);
            }}
          >
            {t.benta.clearAll}
          </button>
        )}
      </header>

      {products.length === 0 ? (
        <p className={ui.empty}>
          {t.benta.emptyPrefix} <strong>{t.settings.title}</strong> {t.benta.emptyMiddle}{' '}
          <strong>{t.benta.emptyRefresh}</strong>.
        </p>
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
                  className={ui.ghost}
                  style={{ border: 0, padding: 0, fontWeight: 600 }}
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
            <ProductGrid
              products={filtered}
              cart={cart}
              onTap={(p) => setCart((c) => addOne(c, p.product_id))}
              onLongPress={setEditing}
            />
          )}
        </>
      )}

      <section className={styles.checkout} aria-label={t.benta.checkoutLabel}>
        {showDrawer && (
          <div className={styles.drawer}>
            <CartList
              cart={cart}
              products={products}
              onChange={(id, qty) => setCart((c) => setQty(c, id, qty))}
              onEditQty={setEditing}
            />
          </div>
        )}

        <div className={styles.totalRow}>
          <button
            type="button"
            className={`${styles.cartToggle} tabular`}
            disabled={isEmpty}
            aria-expanded={showDrawer}
            onClick={() => setCartOpen((open) => !open)}
          >
            <ShoppingBasket size={18} aria-hidden />
            {isEmpty ? (
              <span>{t.benta.zeroPieces}</span>
            ) : (
              <>
                <span>{t.benta.cartSummary(units, lineCount)}</span>
                {showDrawer ? <ChevronDown size={18} aria-hidden /> : <ChevronUp size={18} aria-hidden />}
              </>
            )}
          </button>
          <span className={`${styles.total} tabular`} data-testid="cart-total">
            {formatPeso(total)}
          </span>
        </div>
        <PaymentButtons value={payment} onChange={setPayment} />
        <button
          type="button"
          className={`${ui.btn} ${ui.primary} ${ui.large} ${ui.block}`}
          disabled={!canSave}
          onClick={save}
        >
          <Check size={24} strokeWidth={2.5} aria-hidden />
          {t.save}
        </button>
        {!isEmpty && payment === null && <p className={`${ui.muted} ${styles.hint}`}>{t.benta.choosePaymentHint}</p>}
      </section>

      <QtyDialog
        product={
          editing ? { name: editing.product, unit: editing.unit, qty: cart[editing.product_id] ?? 0 } : null
        }
        onCancel={() => setEditing(null)}
        onSubmit={(qty) => {
          if (editing) setCart((c) => setQty(c, editing.product_id, qty));
          setEditing(null);
        }}
      />
    </div>
  );
}
