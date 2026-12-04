import { describe, expect, it } from 'vitest';
import { filterProducts } from '../../src/components/filterProducts';
import type { Product } from '../../src/lib/db';

const products: Product[] = [
  { product_id: 1, product: 'UFC Banana Catsup 100g', unit: 'pc', pack_multiplier: 1, price: 15, sort_order: 1, active: true },
  { product_id: 2, product: 'Century Tuna Hot & Spicy Small', unit: 'pc', pack_multiplier: 1, price: 43, sort_order: 2, active: true },
  { product_id: 3, product: 'Frabelle Hotdog King Size 1kg', unit: 'pc', pack_multiplier: 1, price: 165, sort_order: 3, active: true },
];

describe('filterProducts', () => {
  it('returns all products when query is empty or whitespace', () => {
    expect(filterProducts(products, '')).toEqual(products);
    expect(filterProducts(products, '   ')).toEqual(products);
  });

  it('matches case-insensitively across multiple tokens', () => {
    const res = filterProducts(products, 'tuna small');
    expect(res.map((p) => p.product_id)).toEqual([2]);
  });

  it('matches brand, size, or unit tokens', () => {
    expect(filterProducts(products, 'ufc 100g').map((p) => p.product_id)).toEqual([1]);
    expect(filterProducts(products, 'frabelle 1kg').map((p) => p.product_id)).toEqual([3]);
    expect(filterProducts(products, 'nonexistent')).toEqual([]);
  });
});
