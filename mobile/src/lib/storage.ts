import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

const REFRESH_TOKEN_KEY = 'tomorrow.refresh-token';
const LANGUAGE_KEY = 'tomorrow.language';

function webStorage(): Storage | null {
  if (Platform.OS !== 'web' || typeof window === 'undefined') return null;
  return window.localStorage;
}

export async function getRefreshToken(): Promise<string | null> {
  // Web refresh tokens are intentionally never exposed to JavaScript. The API
  // restores that session from its Secure/HttpOnly cookie instead.
  if (Platform.OS === 'web') return null;
  return SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
}

export async function setRefreshToken(token: string | null | undefined): Promise<void> {
  if (Platform.OS === 'web' || !token) return;
  await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, token, {
    keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
  });
}

export async function clearRefreshToken(): Promise<void> {
  if (Platform.OS === 'web') return;
  await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
}

export async function getStoredLanguage(): Promise<'sv' | 'en' | null> {
  const value =
    Platform.OS === 'web'
      ? webStorage()?.getItem(LANGUAGE_KEY)
      : await SecureStore.getItemAsync(LANGUAGE_KEY);
  return value === 'sv' || value === 'en' ? value : null;
}

export async function setStoredLanguage(language: 'sv' | 'en'): Promise<void> {
  if (Platform.OS === 'web') {
    webStorage()?.setItem(LANGUAGE_KEY, language);
    return;
  }
  await SecureStore.setItemAsync(LANGUAGE_KEY, language);
}
