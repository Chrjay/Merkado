import { describe, expect, it } from 'vitest';
import { filterProducts } from '../../src/components/filterProducts';
import { availableCategories, classifyProduct, filterByCategory } from '../../src/components/productCategories';
import type { Product } from '../../src/lib/db';

const products: Product[] = [
  { product_id: 1, product: 'UFC Banana Catsup 100g', unit: 'pc', pack_multiplier: 1, price: 15, sort_order: 1, active: true },
  { product_id: 2, product: 'Century Tuna Hot & Spicy Small', unit: 'pc', pack_multiplier: 1, price: 43, sort_order: 2, active: true },
  { product_id: 3, product: 'Frabelle Hotdog King Size 1kg', unit: 'pc', pack_multiplier: 1, price: 165, sort_order: 3, active: true },
  { product_id: 4, product: 'Jersey Condensada - Ube', unit: 'pc', pack_multiplier: 1, price: 65, sort_order: 4, active: true },
  { product_id: 5, product: 'Cream Cornstarch 200g', unit: 'pc', pack_multiplier: 1, price: 35, sort_order: 5, active: true },
  { product_id: 6, product: "Campbell's Cream of Mushroom", unit: 'pc', pack_multiplier: 1, price: 110, sort_order: 6, active: true },
  { product_id: 7, product: 'Del Monte Spaghetti Sauce - Filipino 500g', unit: 'pc', pack_multiplier: 1, price: 80, sort_order: 7, active: true },
  { product_id: 8, product: 'Frabelle Cheesedog King Size 1kg', unit: 'pc', pack_multiplier: 1, price: 175, sort_order: 8, active: true },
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
    expect(filterProducts(products, 'frabelle 1kg').map((p) => p.product_id)).toEqual([3, 8]);
    expect(filterProducts(products, 'nonexistent')).toEqual([]);
  });
});

describe('productCategories', () => {
  it('classifies edge-case items accurately', () => {
    expect(classifyProduct(products[0])).toBe('condiments');
    expect(classifyProduct(products[1])).toBe('canned');
    expect(classifyProduct(products[2])).toBe('frozen');
    expect(classifyProduct(products[3])).toBe('dairy');
    expect(classifyProduct(products[4])).toBe('baking_sweets');
    expect(classifyProduct(products[5])).toBe('canned');
    expect(classifyProduct(products[6])).toBe('pasta');
    expect(classifyProduct(products[7])).toBe('frozen');
  });

  it('hides category chips on tiny catalogs and shows them on larger catalogs', () => {
    expect(availableCategories(products)).toEqual([]);
    const large = [...products, ...products.map((p, i) => ({ ...p, product_id: 100 + i }))];
    const cats = availableCategories(large);
    expect(cats.map((c) => c.id)).toContain('all');
    expect(cats.map((c) => c.id)).toContain('dairy');
    expect(filterByCategory(products, 'frozen').map((p) => p.product_id)).toEqual([3, 8]);
  });
});
