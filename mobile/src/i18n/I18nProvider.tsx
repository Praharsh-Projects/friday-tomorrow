import { getLocales } from 'expo-localization';
import { useQueryClient } from '@tanstack/react-query';
import { createContext, type PropsWithChildren, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import { setApiLanguage } from '@/src/api/http';
import type { Language } from '@/src/api/types';
import { getStoredLanguage, setStoredLanguage } from '@/src/lib/storage';

import { en, sv, type TranslationKey } from './translations';

interface I18nContextValue {
  language: Language;
  ready: boolean;
  setLanguage: (language: Language) => Promise<void>;
  t: (key: TranslationKey, variables?: Record<string, string | number>) => string;
}

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({ children }: PropsWithChildren) {
  const queryClient = useQueryClient();
  const [language, setLanguageState] = useState<Language>('en');
  const [ready, setReady] = useState(false);

  useEffect(() => {
    void (async () => {
      const stored = await getStoredLanguage();
      const deviceLanguage = getLocales()[0]?.languageCode === 'sv' ? 'sv' : 'en';
      const selected = stored ?? deviceLanguage;
      setLanguageState(selected);
      setApiLanguage(selected);
      setReady(true);
    })();
  }, []);

  const setLanguage = useCallback(async (next: Language) => {
    setLanguageState(next);
    setApiLanguage(next);
    await setStoredLanguage(next);
    await queryClient.invalidateQueries();
  }, [queryClient]);

  const t = useCallback(
    (key: TranslationKey, variables?: Record<string, string | number>) => {
      let value = (language === 'sv' ? sv : en)[key];
      for (const [name, replacement] of Object.entries(variables ?? {})) {
        value = value.replace(`{{${name}}}`, String(replacement));
      }
      return value;
    },
    [language],
  );

  const value = useMemo(() => ({ language, ready, setLanguage, t }), [language, ready, setLanguage, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  const value = useContext(I18nContext);
  if (!value) throw new Error('useI18n must be used within I18nProvider');
  return value;
}
