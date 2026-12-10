import { useEffect, useState } from 'react';
import { Check, LogOut, RefreshCw, TriangleAlert } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useOutbox } from '../hooks/useOutbox';
import { useProducts } from '../hooks/useProducts';
import { getDeviceId, setDeviceId } from '../lib/events';
import { configError } from '../lib/supabase';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { formatTimestamp } from '../components/format';
import { useI18n } from '../components/i18nContext';
import { LangToggle } from '../components/LangToggle';
import { useToast } from '../components/toastContext';
import ui from '../styles/ui.module.css';
import styles from './Settings.module.css';

const APP_VERSION: string = import.meta.env.PACKAGE_VERSION ?? 'dev';

export function Settings() {
  const { session, signOut } = useAuth();
  const { products, refresh, lastRefreshed } = useProducts();
  const { unsentCount } = useOutbox();
  const { t } = useI18n();
  const toast = useToast();

  const [device, setDevice] = useState('');
  const [savedDevice, setSavedDevice] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const [confirmLogout, setConfirmLogout] = useState(false);

  useEffect(() => {
    let alive = true;
    getDeviceId().then((id) => {
      if (!alive) return;
      setDevice(id);
      setSavedDevice(id);
    });
    return () => {
      alive = false;
    };
  }, []);

  const deviceValid = /^[A-Za-z0-9_-]{1,32}$/.test(device);

  async function saveDevice() {
    try {
      await setDeviceId(device);
      setSavedDevice(device);
      toast(t.settings.deviceSavedToast);
    } catch (err) {
      toast(t.notSaved(err instanceof Error ? err.message : String(err)), 'error');
    }
  }

  async function doRefresh() {
    setRefreshing(true);
    try {
      const res = await refresh();
      if (res.ok) toast(t.settings.refreshedToast);
      else toast(t.settings.refreshFailed(res.error ?? t.settings.noSignal), 'error');
    } catch (err) {
      toast(t.settings.refreshFailed(err instanceof Error ? err.message : t.settings.noSignal), 'error');
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <div className={ui.screen}>
      <header className={ui.header}>
        <h1 className={ui.title}>{t.settings.title}</h1>
      </header>

      {configError && (
        <p className={`${ui.notice} ${ui.noticeDanger}`} role="alert">
          <TriangleAlert size={20} aria-hidden />
          <span>{configError}</span>
        </p>
      )}

      <section className={`${ui.section} ${styles.group}`}>
        <h2 className={ui.sectionTitle}>{t.settings.languageTitle}</h2>
        <p className={ui.muted}>{t.settings.languageHelp}</p>
        <LangToggle block />
      </section>

      <section className={`${ui.section} ${styles.group}`}>
        <label className={ui.field}>
          <span className={ui.label}>{t.settings.deviceLabel}</span>
          <span className={ui.muted} id="device-help">
            {t.settings.deviceHelp}
          </span>
          <div className={styles.inline}>
            <input
              className={ui.input}
              value={device}
              onChange={(e) => setDevice(e.target.value.trim())}
              aria-describedby="device-help"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
            />
            <button
              type="button"
              className={`${ui.btn} ${ui.primary}`}
              onClick={saveDevice}
              disabled={!deviceValid || device === savedDevice}
            >
              <Check size={20} aria-hidden />
              {t.save}
            </button>
          </div>
        </label>
      </section>

      <section className={`${ui.section} ${styles.group}`}>
        <h2 className={ui.sectionTitle}>{t.settings.productsTitle}</h2>
        <p className={ui.muted}>
          {t.settings.productsOnPhone(products.length)}
          {lastRefreshed !== null && t.settings.lastRefresh(formatTimestamp(lastRefreshed))}
        </p>
        <button
          type="button"
          className={`${ui.btn} ${ui.secondary} ${ui.block}`}
          onClick={doRefresh}
          disabled={refreshing || !session}
        >
          <RefreshCw size={20} aria-hidden className={refreshing ? styles.spin : undefined} />
          {t.settings.refreshBtn}
        </button>
      </section>

      <section className={`${ui.section} ${styles.group}`}>
        <h2 className={ui.sectionTitle}>{t.settings.accountTitle}</h2>
        {session?.user.email && <p className={styles.email}>{session.user.email}</p>}
        <button
          type="button"
          className={`${ui.btn} ${ui.dangerGhost} ${ui.block}`}
          onClick={() => setConfirmLogout(true)}
        >
          <LogOut size={20} aria-hidden />
          {t.settings.logoutBtn}
        </button>
      </section>

      <p className={`${ui.muted} ${styles.version}`}>
        {t.settings.versionPrefix} <span className="tabular">{APP_VERSION}</span>
      </p>

      <ConfirmDialog
        open={confirmLogout}
        title={t.settings.logoutTitle}
        message={unsentCount > 0 ? t.settings.logoutUnsent(unsentCount) : t.settings.logoutMessage}
        confirmLabel={t.settings.logoutBtn}
        danger
        onCancel={() => setConfirmLogout(false)}
        onConfirm={async () => {
          setConfirmLogout(false);
          await signOut();
        }}
      />
    </div>
  );
}
