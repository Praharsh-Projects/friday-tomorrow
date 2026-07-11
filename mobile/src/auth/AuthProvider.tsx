import { useQueryClient } from '@tanstack/react-query';
import { createContext, type PropsWithChildren, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';

import { configureSession, setAccessToken } from '@/src/api/http';
import { authService } from '@/src/api/services';
import type { User } from '@/src/api/types';
import { clearRefreshToken, getRefreshToken, setRefreshToken } from '@/src/lib/storage';

type AuthStatus = 'initializing' | 'authenticated' | 'anonymous';

interface AuthContextValue {
  status: AuthStatus;
  user: User | null;
  login: (email: string, pin: string) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: PropsWithChildren) {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<AuthStatus>('initializing');
  const [user, setUser] = useState<User | null>(null);
  const mounted = useRef(true);
  const recoveryPromiseRef = useRef<Promise<boolean> | null>(null);

  const applySession = useCallback(async (session: Awaited<ReturnType<typeof authService.refresh>>) => {
    setAccessToken(session.accessToken);
    await setRefreshToken(session.refreshToken);
    if (mounted.current) {
      setUser(session.user);
      setStatus('authenticated');
    }
  }, []);

  const clearSession = useCallback(async () => {
    setAccessToken(null);
    await clearRefreshToken();
    if (mounted.current) {
      setUser(null);
      setStatus('anonymous');
    }
  }, []);

  const recover = useCallback((): Promise<boolean> => {
    if (recoveryPromiseRef.current) return recoveryPromiseRef.current;

    const pending = (async () => {
      try {
        const refreshToken = await getRefreshToken();
        const session = await authService.refresh(refreshToken);
        await applySession(session);
        return true;
      } catch {
        await clearSession();
        return false;
      } finally {
        recoveryPromiseRef.current = null;
      }
    })();
    recoveryPromiseRef.current = pending;
    return pending;
  }, [applySession, clearSession]);

  useEffect(() => {
    mounted.current = true;
    configureSession({ token: null, recover });
    void recover();
    return () => {
      mounted.current = false;
    };
  }, [recover]);

  const login = useCallback(
    async (email: string, pin: string) => {
      const session = await authService.login(email.trim().toLowerCase(), pin);
      await applySession(session);
      queryClient.clear();
    },
    [applySession, queryClient],
  );

  const logout = useCallback(async () => {
    const refreshToken = await getRefreshToken();
    try {
      await authService.logout(refreshToken);
    } finally {
      queryClient.clear();
      await clearSession();
    }
  }, [clearSession, queryClient]);

  const value = useMemo(
    () => ({ status, user, login, logout, setUser }),
    [status, user, login, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used within AuthProvider');
  return value;
}
