import { Search, X } from 'lucide-react';
import ui from '../styles/ui.module.css';
import styles from './SearchBar.module.css';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  label?: string;
}

export function SearchBar({
  value,
  onChange,
  placeholder = 'Maghanap ng produkto...',
  label = 'Maghanap ng produkto',
}: SearchBarProps) {
  return (
    <div className={styles.wrap}>
      <Search size={20} className={styles.icon} aria-hidden />
      <input
        type="search"
        className={`${ui.input} ${styles.input}`}
        aria-label={label}
        placeholder={placeholder}
        autoComplete="off"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      {value !== '' && (
        <button
          type="button"
          className={styles.clear}
          aria-label="Burahin ang hanap"
          onClick={() => onChange('')}
        >
          <X size={20} aria-hidden />
        </button>
      )}
    </div>
  );
}
