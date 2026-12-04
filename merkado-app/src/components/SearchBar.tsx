import { Search, X } from 'lucide-react';
import ui from '../styles/ui.module.css';
import { useI18n } from './i18nContext';
import styles from './SearchBar.module.css';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  label?: string;
}

export function SearchBar({ value, onChange, placeholder, label }: SearchBarProps) {
  const { t } = useI18n();
  return (
    <div className={styles.wrap}>
      <Search size={20} className={styles.icon} aria-hidden />
      <input
        type="search"
        className={`${ui.input} ${styles.input}`}
        aria-label={label ?? t.searchLabel}
        placeholder={placeholder ?? t.searchPlaceholder}
        autoComplete="off"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      {value !== '' && (
        <button
          type="button"
          className={styles.clear}
          aria-label={t.clearSearch}
          onClick={() => onChange('')}
        >
          <X size={20} aria-hidden />
        </button>
      )}
    </div>
  );
}
