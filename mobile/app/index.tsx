import { Redirect } from 'expo-router';

import { useAuth } from '@/src/auth/AuthProvider';
import { LoadingState } from '@/src/components/States';

export default function IndexScreen() {
  const { status } = useAuth();
  if (status === 'initializing') return <LoadingState />;
  return <Redirect href={status === 'authenticated' ? '/home' : '/login'} />;
}
