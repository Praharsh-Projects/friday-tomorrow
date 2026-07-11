import { Ionicons } from '@expo/vector-icons';
import { Redirect, Tabs } from 'expo-router';
import type { ComponentProps } from 'react';
import { type ColorValue, Platform, StyleSheet } from 'react-native';

import { useDashboard } from '@/src/api/hooks';
import { useAuth } from '@/src/auth/AuthProvider';
import { LoadingState } from '@/src/components/States';
import { useI18n } from '@/src/i18n/I18nProvider';
import { colors, typography } from '@/src/theme/tokens';

type IconName = ComponentProps<typeof Ionicons>['name'];

function TabIcon({ color, focused, focusedName, name, size }: { color: ColorValue; focused: boolean; focusedName: IconName; name: IconName; size: number }) {
  return <Ionicons color={color} name={focused ? focusedName : name} size={size} />;
}

export default function TabsLayout() {
  const { status } = useAuth();
  const { t } = useI18n();
  const dashboard = useDashboard();

  if (status === 'initializing') return <LoadingState />;
  if (status === 'anonymous') return <Redirect href="/login" />;

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        sceneStyle: styles.scene,
        tabBarActiveTintColor: colors.ink,
        tabBarInactiveTintColor: colors.muted,
        tabBarHideOnKeyboard: true,
        tabBarLabelStyle: styles.label,
        tabBarStyle: styles.bar,
        tabBarItemStyle: styles.item,
      }}
    >
      <Tabs.Screen
        name="home"
        options={{
          title: t('tabs.home'),
          tabBarIcon: (props) => <TabIcon {...props} focusedName="home" name="home-outline" />,
          tabBarButtonTestID: 'tab-home',
        }}
      />
      <Tabs.Screen
        name="products"
        options={{
          title: t('tabs.products'),
          tabBarIcon: (props) => <TabIcon {...props} focusedName="wallet" name="wallet-outline" />,
          tabBarButtonTestID: 'tab-products',
        }}
      />
      <Tabs.Screen
        name="documents"
        options={{
          title: t('tabs.documents'),
          tabBarIcon: (props) => <TabIcon {...props} focusedName="document-text" name="document-text-outline" />,
          tabBarButtonTestID: 'tab-documents',
        }}
      />
      <Tabs.Screen
        name="inbox"
        options={{
          title: t('tabs.inbox'),
          tabBarIcon: (props) => <TabIcon {...props} focusedName="mail" name="mail-outline" />,
          tabBarBadgeStyle: styles.badge,
          tabBarButtonTestID: 'tab-inbox',
          ...(dashboard.data?.unreadNotices ? { tabBarBadge: dashboard.data.unreadNotices } : {}),
        }}
      />
      <Tabs.Screen
        name="support"
        options={{
          title: t('tabs.support'),
          tabBarIcon: (props) => <TabIcon {...props} focusedName="chatbubble-ellipses" name="chatbubble-ellipses-outline" />,
          tabBarButtonTestID: 'tab-support',
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  scene: { backgroundColor: colors.paper },
  bar: {
    backgroundColor: colors.paper,
    borderTopColor: colors.ink,
    borderTopWidth: 1,
    elevation: 0,
    height: Platform.OS === 'ios' ? 86 : 70,
    paddingBottom: Platform.OS === 'ios' ? 20 : 8,
    paddingTop: 7,
    shadowOpacity: 0,
  },
  item: { paddingVertical: 3 },
  label: { fontFamily: typography.medium, fontSize: 10 },
  badge: { backgroundColor: colors.yellow, color: colors.ink, fontFamily: typography.semibold, fontSize: 9 },
});
