import * as Network from 'expo-network';
import { AppState, Platform } from 'react-native';
import { createContext, type PropsWithChildren, useCallback, useContext, useEffect, useMemo, useState } from 'react';

interface ConnectivityValue {
  isOffline: boolean;
  refresh: () => Promise<void>;
}

const ConnectivityContext = createContext<ConnectivityValue>({
  isOffline: false,
  refresh: async () => undefined,
});

export function ConnectivityProvider({ children }: PropsWithChildren) {
  const [isOffline, setOffline] = useState(false);

  const refresh = useCallback(async () => {
    if (Platform.OS === 'web' && typeof navigator !== 'undefined') {
      setOffline(!navigator.onLine);
      return;
    }
    try {
      const state = await Network.getNetworkStateAsync();
      setOffline(state.isConnected === false || state.isInternetReachable === false);
    } catch {
      // A failed reachability probe should not hide already-loaded information.
    }
  }, []);

  useEffect(() => {
    const initialCheck = setTimeout(() => void refresh(), 0);
    const networkState = Network.addNetworkStateListener((state) => {
      setOffline(state.isConnected === false || state.isInternetReachable === false);
    });
    const appState = AppState.addEventListener('change', (state) => {
      if (state === 'active') void refresh();
    });
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      window.addEventListener('online', refresh);
      window.addEventListener('offline', refresh);
    }
    return () => {
      clearTimeout(initialCheck);
      networkState.remove();
      appState.remove();
      if (Platform.OS === 'web' && typeof window !== 'undefined') {
        window.removeEventListener('online', refresh);
        window.removeEventListener('offline', refresh);
      }
    };
  }, [refresh]);

  const value = useMemo(() => ({ isOffline, refresh }), [isOffline, refresh]);
  return <ConnectivityContext.Provider value={value}>{children}</ConnectivityContext.Provider>;
}

export function useConnectivity(): ConnectivityValue {
  return useContext(ConnectivityContext);
}
