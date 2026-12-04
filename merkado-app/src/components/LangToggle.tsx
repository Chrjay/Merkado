import { Languages } from 'lucide-react';
import { useI18n } from './i18nContext';
import styles from './LangToggle.module.css';

interface LangToggleProps {
  block?: boolean;
}

export function LangToggle({ block = false }: LangToggleProps) {
  const { lang, setLang } = useI18n();
  return (
    <div
      className={`${styles.group} ${block ? styles.block : ''}`}
      role="group"
      aria-label="Wika / Language"
    >
      <button
        type="button"
        className={styles.option}
        aria-pressed={lang === 'tl'}
        onClick={() => setLang('tl')}
      >
        <Languages size={16} aria-hidden />
        Tagalog
      </button>
      <button
        type="button"
        className={styles.option}
        aria-pressed={lang === 'en'}
        onClick={() => setLang('en')}
      >
        English
      </button>
    </div>
  );
}
