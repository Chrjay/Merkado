import type { Product } from '../lib/db';

/** Case-insensitive multi-word match against product name and unit. */
export function filterProducts(products: Product[], query: string): Product[] {
  const tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return products;
  return products.filter((p) => {
    const hay = `${p.product} ${p.unit}`.toLowerCase();
    return tokens.every((t) => hay.includes(t));
  });
}
