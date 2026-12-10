import type { Product } from './db';

/** Cart is a plain map of product_id -> quantity. Lives in React state. */
export type Cart = Record<number, number>;

function normalizeQty(qty: number | undefined): number {
  if (typeof qty !== 'number' || !Number.isFinite(qty)) return 0;
  const whole = Math.trunc(qty);
  return whole > 0 ? whole : 0;
}

/** Add one unit of a product, returning a new cart. */
export function addOne(cart: Cart, productId: number): Cart {
  return { ...cart, [productId]: normalizeQty(cart[productId]) + 1 };
}

/** Set a product's quantity. A quantity of 0 (or less / invalid) removes the line. */
export function setQty(cart: Cart, productId: number, qty: number): Cart {
  const next = { ...cart };
  const whole = normalizeQty(qty);
  if (whole <= 0) {
    delete next[productId];
  } else {
    next[productId] = whole;
  }
  return next;
}

/** Total peso value. Products without a price contribute 0. */
export function cartTotal(cart: Cart, products: Product[]): number {
  const priceOf = new Map(products.map((p) => [p.product_id, p.price]));
  let total = 0;
  for (const [id, rawQty] of Object.entries(cart)) {
    const qty = normalizeQty(rawQty);
    if (qty <= 0) continue;
    const price = priceOf.get(Number(id));
    if (price != null && Number.isFinite(price) && price >= 0) {
      total += price * qty;
    }
  }
  return Math.round(total * 100) / 100;
}

/** Total number of units across all lines. */
export function cartUnits(cart: Cart): number {
  let units = 0;
  for (const rawQty of Object.values(cart)) {
    units += normalizeQty(rawQty);
  }
  return units;
}
