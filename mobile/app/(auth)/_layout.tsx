import { Redirect, Stack } from 'expo-router';

import { useAuth } from '@/src/auth/AuthProvider';
import { LoadingState } from '@/src/components/States';

export default function AuthLayout() {
  const { status } = useAuth();
  if (status === 'initializing') return <LoadingState />;
  if (status === 'authenticated') return <Redirect href="/home" />;
  return <Stack screenOptions={{ headerShown: false }} />;
}
