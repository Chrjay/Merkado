import { createContext, useContext } from 'react';
import { STRINGS, type Lang, type Messages } from '../lib/i18n';

export interface I18nContextValue {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: Messages;
}

export const I18nContext = createContext<I18nContextValue>({
  lang: 'tl',
  setLang: () => {},
  t: STRINGS.tl,
});

export function useI18n(): I18nContextValue {
  return useContext(I18nContext);
}
