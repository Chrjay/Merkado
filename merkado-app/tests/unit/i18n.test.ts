import { describe, expect, it, beforeEach } from 'vitest';
import { LANG_STORAGE_KEY, loadLang, saveLang, STRINGS } from '../../src/lib/i18n';

describe('i18n', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('defaults to Tagalog when no preference is stored', () => {
    expect(loadLang()).toBe('tl');
  });

  it('persists and loads language preference', () => {
    saveLang('en');
    expect(window.localStorage.getItem(LANG_STORAGE_KEY)).toBe('en');
    expect(loadLang()).toBe('en');
    saveLang('tl');
    expect(loadLang()).toBe('tl');
  });

  it('provides translated labels in both Tagalog and English', () => {
    expect(STRINGS.tl.tabs.benta).toBe('Benta');
    expect(STRINGS.en.tabs.benta).toBe('Sales');
    expect(STRINGS.tl.payment.labels.Utang).toBe('Utang');
    expect(STRINGS.en.payment.labels.Utang).toBe('Credit');
    expect(STRINGS.en.login.error('Invalid login credentials')).toBe('Incorrect email or password.');
    expect(STRINGS.tl.login.error('Invalid login credentials')).toBe('Mali ang email o password.');
  });
});
