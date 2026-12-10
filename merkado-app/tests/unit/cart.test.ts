import { describe, expect, it } from 'vitest';
import { addOne, setQty, cartTotal, cartUnits, type Cart } from '../../src/lib/cart';
import type { Product } from '../../src/lib/db';

const products: Product[] = [
  { product_id: 1, product: 'Kape', unit: 'pc', pack_multiplier: 1, price: 8, sort_order: 1, active: true },
  { product_id: 2, product: 'Tinapay', unit: 'pc', pack_multiplier: 1, price: 12.5, sort_order: 2, active: true },
  { product_id: 3, product: 'Walang presyo', unit: 'pc', pack_multiplier: 1, price: null, sort_order: 3, active: true },
];

describe('cart', () => {
  it('addOne increments quantity immutably', () => {
    const c0: Cart = {};
    const c1 = addOne(c0, 1);
    const c2 = addOne(c1, 1);
    expect(c2[1]).toBe(2);
    expect(c0).toEqual({}); // original untouched
  });

  it('setQty sets a quantity', () => {
    const c = setQty({}, 2, 5);
    expect(c[2]).toBe(5);
  });

  it('setQty with 0 removes the line', () => {
    const c = setQty({ 1: 3, 2: 1 }, 1, 0);
    expect(c).toEqual({ 2: 1 });
  });

  it('setQty with a negative quantity removes the line', () => {
    const c = setQty({ 1: 3 }, 1, -2);
    expect(c[1]).toBeUndefined();
  });

  it('cartTotal sums price * qty, treating null-priced items as 0', () => {
    const cart: Cart = { 1: 2, 2: 2, 3: 5 };
    // 8*2 + 12.5*2 = 41; product 3 has no price -> contributes 0
    expect(cartTotal(cart, products)).toBe(41);
  });

  it('cartUnits sums all quantities', () => {
    expect(cartUnits({ 1: 2, 2: 3 })).toBe(5);
    expect(cartUnits({})).toBe(0);
  });

  it('setQty guards against NaN, Infinity, and fractional quantities', () => {
    expect(setQty({ 1: 2 }, 1, Number.NaN)).toEqual({});
    expect(setQty({ 1: 2 }, 1, Number.POSITIVE_INFINITY)).toEqual({});
    expect(setQty({ 1: 2 }, 1, 0.5)).toEqual({});
    expect(setQty({}, 1, 2.9)).toEqual({ 1: 2 });
  });

  it('addOne recovers safely from corrupted cart quantities', () => {
    expect(addOne({ 1: Number.NaN }, 1)).toEqual({ 1: 1 });
    expect(addOne({ 1: -5 }, 1)).toEqual({ 1: 1 });
  });

  it('cartTotal avoids floating-point drift and uses pack price directly (not * pack_multiplier)', () => {
    const floatProducts: Product[] = [
      { product_id: 10, product: 'Candy', unit: 'pc', pack_multiplier: 1, price: 0.1, sort_order: 1, active: true },
      { product_id: 11, product: 'Sachet', unit: 'pc', pack_multiplier: 1, price: 0.2, sort_order: 2, active: true },
      { product_id: 12, product: 'Shampoo', unit: 'banig', pack_multiplier: 12, price: 96, sort_order: 3, active: true },
    ];
    expect(cartTotal({ 10: 1, 11: 1 }, floatProducts)).toBe(0.3);
    expect(cartTotal({ 10: 3 }, floatProducts)).toBe(0.3);
    // 1 banig at ₱96.00 = ₱96.00 (pack_multiplier is for downstream piece analytics, not checkout multiplication)
    expect(cartTotal({ 12: 2 }, floatProducts)).toBe(192);
    // Defensive guard against corrupted negative/NaN quantities
    expect(cartTotal({ 12: -2, 10: Number.NaN }, floatProducts)).toBe(0);
    expect(cartUnits({ 12: -2, 10: Number.NaN, 11: 3 })).toBe(3);
  });
});
