import type { Product } from '../lib/db';

export type CategoryId =
  | 'all'
  | 'condiments'
  | 'pasta'
  | 'canned'
  | 'dairy'
  | 'frozen'
  | 'baking_sweets';

export interface CategoryOption {
  id: CategoryId;
  label: string;
}

const CATEGORIES: CategoryOption[] = [
  { id: 'all', label: 'Lahat' },
  { id: 'condiments', label: 'Sarsa & Toyo' },
  { id: 'pasta', label: 'Tomato & Pasta' },
  { id: 'canned', label: 'De-lata' },
  { id: 'dairy', label: 'Gatas & Keso' },
  { id: 'frozen', label: 'Frozen' },
  { id: 'baking_sweets', label: 'Baking & Matamis' },
];

export function classifyProduct(product: Product): Exclude<CategoryId, 'all'> | null {
  const n = product.product.toLowerCase();
  if (/cornstarch|flour/.test(n)) return 'baking_sweets';
  if (/cream of mushroom|mushroom|tuna|pimiento|garbanzos|green peas|corned beef|luncheon meat|black beans|pork & beans/.test(n)) {
    return 'canned';
  }
  if (/tomato sauce|tomato paste|spaghetti sauce|pasta sauce|carbonara/.test(n)) return 'pasta';
  if (/catsup|sarsa|chili sauce|soy sauce|vinegar|patis|hot sauce/.test(n)) return 'condiments';
  if (/sausage|tapa|sisig|hotdog|cheesedog|franks/.test(n)) return 'frozen';
  if (/condensada|condensed|evap|kremdensada|kremquezo|all-purpose cream|crema|cheese|quezo|quickmelt/.test(n)) {
    return 'dairy';
  }
  if (/\b(nata|kaong|ube|beans|mongo|macapuno)\b/.test(n)) return 'baking_sweets';
  return null;
}

/** Returns only categories that have matching products (hidden for tiny test catalogs). */
export function availableCategories(products: Product[]): CategoryOption[] {
  if (products.length < 12) return [];
  const present = new Set<Exclude<CategoryId, 'all'>>();
  for (const p of products) {
    const cat = classifyProduct(p);
    if (cat) present.add(cat);
  }
  if (present.size < 2) return [];
  return CATEGORIES.filter((c) => c.id === 'all' || present.has(c.id));
}

export function filterByCategory(products: Product[], category: CategoryId): Product[] {
  if (category === 'all') return products;
  return products.filter((p) => classifyProduct(p) === category);
}
