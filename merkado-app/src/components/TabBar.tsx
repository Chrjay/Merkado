import { CloudSun, PackageCheck, ReceiptText, Settings, ShoppingBasket, type LucideIcon } from 'lucide-react';
import { useI18n } from './i18nContext';
import styles from './TabBar.module.css';

export type TabId = 'benta' | 'araw' | 'stock' | 'ngayon' | 'settings';

const TABS: { id: TabId; Icon: LucideIcon }[] = [
  { id: 'benta', Icon: ShoppingBasket },
  { id: 'araw', Icon: CloudSun },
  { id: 'stock', Icon: PackageCheck },
  { id: 'ngayon', Icon: ReceiptText },
  { id: 'settings', Icon: Settings },
];

interface TabBarProps {
  current: TabId;
  onSelect: (tab: TabId) => void;
  /** Shown as a dot count on Ngayon so unsent work is visible from every screen. */
  unsentCount: number;
}

export function TabBar({ current, onSelect, unsentCount }: TabBarProps) {
  const { t } = useI18n();
  return (
    <nav className={styles.bar} aria-label={t.tabs.navLabel}>
      <ul className={styles.list}>
        {TABS.map(({ id, Icon }) => {
          const active = id === current;
          const label = t.tabs[id];
          return (
            <li key={id}>
              <button
                type="button"
                className={styles.tab}
                aria-current={active ? 'page' : undefined}
                onClick={() => onSelect(id)}
              >
                <span className={styles.iconWrap}>
                  <Icon size={24} strokeWidth={active ? 2.5 : 2} aria-hidden />
                  {id === 'ngayon' && unsentCount > 0 && (
                    <span className={`${styles.count} tabular`} aria-label={t.tabs.unsentAria(unsentCount)}>
                      {unsentCount > 99 ? '99+' : unsentCount}
                    </span>
                  )}
                </span>
                <span className={styles.label}>{label}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
