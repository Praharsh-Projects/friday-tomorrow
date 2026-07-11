import 'react-native-gesture-handler';

import {
  Manrope_400Regular,
  Manrope_500Medium,
  Manrope_600SemiBold,
  useFonts,
} from '@expo-google-fonts/manrope';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { Brand } from '@/src/components/Brand';
import { useAuth } from '@/src/auth/AuthProvider';
import { LoadingState } from '@/src/components/States';
import { AppProviders } from '@/src/providers/AppProviders';
import { colors } from '@/src/theme/tokens';

void SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [loaded] = useFonts({ Manrope_400Regular, Manrope_500Medium, Manrope_600SemiBold });

  useEffect(() => {
    if (loaded) void SplashScreen.hideAsync();
  }, [loaded]);

  if (!loaded) {
    return (
      <View style={styles.launch}>
        <Brand inverse />
      </View>
    );
  }

  return (
    <SafeAreaProvider>
      <AppProviders>
        <StatusBar style="dark" />
        <RootNavigator />
      </AppProviders>
    </SafeAreaProvider>
  );
}

function RootNavigator() {
  const { status } = useAuth();
  if (status === 'initializing') return <LoadingState />;

  return (
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.paper } }}>
      <Stack.Screen name="index" />
      <Stack.Protected guard={status === 'anonymous'}>
        <Stack.Screen name="(auth)" />
      </Stack.Protected>
      <Stack.Protected guard={status === 'authenticated'}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="profile" options={{ presentation: 'modal' }} />
        <Stack.Screen name="products/[id]" />
        <Stack.Screen name="products/[id]/simulate" />
        <Stack.Screen name="documents/[id]" />
        <Stack.Screen name="notices/[id]" />
        <Stack.Screen name="cases/[id]" />
        <Stack.Screen name="transactions" />
        <Stack.Screen name="security" />
        <Stack.Screen name="lab" />
      </Stack.Protected>
    </Stack>
  );
}

const styles = StyleSheet.create({
  launch: { alignItems: 'center', backgroundColor: colors.ink, flex: 1, justifyContent: 'center' },
});
