import { useState } from 'react';
import { Eye, EyeOff, LogIn, Store, TriangleAlert } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { configError } from '../lib/supabase';
import { useI18n } from '../components/i18nContext';
import { LangToggle } from '../components/LangToggle';
import ui from '../styles/ui.module.css';
import styles from './Login.module.css';

export function Login() {
  const { signIn } = useAuth();
  const { t } = useI18n();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rawError, setRawError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const disabled = busy || configError !== null;
  const error = rawError ? t.login.error(rawError) : null;

  return (
    <main className={styles.page}>
      <div className={styles.topBar}>
        <LangToggle />
      </div>

      <div className={styles.brand}>
        <span className={styles.logo} aria-hidden>
          <Store size={32} strokeWidth={2} />
        </span>
        <h1 className={ui.title}>MerkaDo Tindahan</h1>
        <p className={ui.muted}>{t.login.subtitle}</p>
      </div>

      {configError && (
        <p className={`${ui.notice} ${ui.noticeDanger}`} role="alert">
          <TriangleAlert size={20} aria-hidden />
          <span>{configError}</span>
        </p>
      )}

      <form
        className={styles.form}
        onSubmit={async (e) => {
          e.preventDefault();
          if (disabled) return;
          setBusy(true);
          setRawError(null);
          try {
            const res = await signIn(email.trim(), password);
            if (res.error) setRawError(res.error);
          } catch (err) {
            setRawError(err instanceof Error ? err.message : String(err));
          } finally {
            setBusy(false);
          }
        }}
      >
        <label className={ui.field}>
          <span className={ui.label}>{t.login.email}</span>
          <input
            className={ui.input}
            type="email"
            autoComplete="username"
            inputMode="email"
            autoCapitalize="none"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <div className={ui.field}>
          <label htmlFor="login-password" className={ui.label}>
            {t.login.password}
          </label>
          <div className={styles.passwordWrap}>
            <input
              id="login-password"
              className={`${ui.input} ${styles.passwordInput}`}
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              className={styles.eyeBtn}
              aria-label={showPassword ? t.login.hidePassword : t.login.showPassword}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((v) => !v)}
            >
              {showPassword ? <EyeOff size={20} aria-hidden /> : <Eye size={20} aria-hidden />}
            </button>
          </div>
        </div>
        {error && (
          <p className={ui.error} role="alert">
            {error}
          </p>
        )}
        <button type="submit" className={`${ui.btn} ${ui.primary} ${ui.large} ${ui.block}`} disabled={disabled}>
          <LogIn size={22} aria-hidden />
          {busy ? t.login.submitting : t.login.submit}
        </button>
      </form>
    </main>
  );
}
