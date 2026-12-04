import { useI18n } from './i18nContext';
import type { CategoryId, CategoryOption } from './productCategories';
import styles from './CategoryChips.module.css';

interface CategoryChipsProps {
  options: CategoryOption[];
  value: CategoryId;
  onChange: (next: CategoryId) => void;
}

export function CategoryChips({ options, value, onChange }: CategoryChipsProps) {
  const { t } = useI18n();
  if (options.length === 0) return null;
  return (
    <div className={styles.rail} role="group" aria-label={t.categories.groupLabel}>
      {options.map((opt) => (
        <button
          key={opt.id}
          type="button"
          className={styles.chip}
          aria-pressed={value === opt.id}
          onClick={() => onChange(opt.id)}
        >
          {t.categories.labels[opt.id]}
        </button>
      ))}
    </div>
  );
}
