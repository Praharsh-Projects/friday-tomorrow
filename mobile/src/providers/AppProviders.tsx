import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { type PropsWithChildren, useState } from 'react';

import { AuthProvider } from '@/src/auth/AuthProvider';
import { I18nProvider } from '@/src/i18n/I18nProvider';

import { ConnectivityProvider } from './ConnectivityProvider';

export function AppProviders({ children }: PropsWithChildren) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            gcTime: 30 * 60_000,
            retry: (attempts, error) => {
              if (typeof error === 'object' && error && 'status' in error) {
                const status = Number(error.status);
                if (status >= 400 && status < 500) return false;
              }
              return attempts < 2;
            },
          },
          mutations: { retry: false },
        },
      }),
  );

  return (
    <QueryClientProvider client={queryClient}>
      <I18nProvider>
        <ConnectivityProvider>
          <AuthProvider>{children}</AuthProvider>
        </ConnectivityProvider>
      </I18nProvider>
    </QueryClientProvider>
  );
}
