import type { Cart } from '../lib/cart';
import type { Product } from '../lib/db';
import { useI18n } from './i18nContext';
import { ProductButton } from './ProductButton';
import styles from './ProductGrid.module.css';

interface ProductGridProps {
  products: Product[];
  cart: Cart;
  onTap: (product: Product) => void;
  onLongPress: (product: Product) => void;
}

export function ProductGrid({ products, cart, onTap, onLongPress }: ProductGridProps) {
  const { t } = useI18n();
  return (
    <>
      <p id="grid-help" className="visually-hidden">
        {t.benta.gridHelp}
      </p>
      <ul className={styles.grid} aria-label={t.benta.gridLabel}>
        {products.map((p) => (
          <li key={p.product_id}>
            <ProductButton product={p} qty={cart[p.product_id] ?? 0} onTap={onTap} onLongPress={onLongPress} />
          </li>
        ))}
      </ul>
    </>
  );
}
