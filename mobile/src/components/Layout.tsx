import { Ionicons } from '@expo/vector-icons';
import type { PropsWithChildren, ReactNode } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useI18n } from '@/src/i18n/I18nProvider';
import { isHovered } from '@/src/lib/pressableState';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, layout, spacing, typography } from '@/src/theme/tokens';

import { BodyText, Display, Eyebrow } from './Typography';
import { Brand } from './Brand';

interface ScreenProps extends PropsWithChildren {
  refreshing?: boolean;
  onRefresh?: (() => void) | undefined;
  background?: 'paper' | 'canvas';
  footer?: ReactNode;
  testID?: string;
}

export function Screen({ children, refreshing, onRefresh, background = 'paper', footer, testID }: ScreenProps) {
  const { width } = useWindowDimensions();
  const horizontal = width >= 900 ? 48 : width >= 600 ? 32 : 20;
  return (
    <SafeAreaView edges={['top']} style={[styles.safe, background === 'canvas' && styles.canvas]} testID={testID}>
      <OfflineBanner />
      <ScrollView
        contentContainerStyle={[
          styles.scroll,
          { paddingHorizontal: horizontal },
          width >= 900 && styles.scrollWide,
        ]}
        keyboardShouldPersistTaps="handled"
        refreshControl={
          onRefresh ? (
            <RefreshControl refreshing={Boolean(refreshing)} onRefresh={onRefresh} tintColor={colors.ink} />
          ) : undefined
        }
      >
        {children}
      </ScrollView>
      {footer}
    </SafeAreaView>
  );
}

export function PageIntro({ eyebrow, title, body, action }: { eyebrow: string; title: string; body?: string; action?: ReactNode }) {
  return (
    <View style={styles.intro}>
      <View style={styles.introCopy}>
        <Eyebrow>{eyebrow}</Eyebrow>
        <Display style={styles.introTitle}>{title}</Display>
        {body ? <BodyText style={styles.introBody}>{body}</BodyText> : null}
      </View>
      {action}
    </View>
  );
}

export function TopBar({ onProfile }: { onProfile: () => void }) {
  const { t } = useI18n();
  return (
    <View style={styles.topBar}>
      <Brand />
      <View style={styles.topBarActions}>
        <Pressable
          accessibilityLabel={t('home.profile')}
          accessibilityRole="button"
          hitSlop={8}
          onPress={onProfile}
          style={(state) => [styles.profile, (state.pressed || isHovered(state)) && { backgroundColor: colors.yellow }]}
          testID="profile-button"
        >
          <Ionicons color={colors.ink} name="person-outline" size={19} />
        </Pressable>
      </View>
    </View>
  );
}

export function Rule() {
  return <View style={styles.rule} />;
}

export function BackBar({ title, onBack }: { title?: string | undefined; onBack: () => void }) {
  const { t } = useI18n();
  return (
    <View style={styles.backBar}>
      <Pressable
        accessibilityLabel={t('common.back')}
        accessibilityRole="button"
        hitSlop={10}
        onPress={onBack}
        style={({ pressed }) => [styles.backButton, pressed && { opacity: 0.5 }]}
      >
        <Ionicons color={colors.ink} name="arrow-back" size={20} />
        <Text style={styles.backText}>{t('common.back')}</Text>
      </Pressable>
      {title ? <Text numberOfLines={1} style={styles.backTitle}>{title}</Text> : null}
    </View>
  );
}

function OfflineBanner() {
  const { isOffline } = useConnectivity();
  const { t } = useI18n();
  if (!isOffline) return null;
  return (
    <View accessibilityLiveRegion="polite" style={styles.offline}>
      <Ionicons color={colors.ink} name="cloud-offline-outline" size={17} />
      <Text style={styles.offlineText}>{t('common.offline')}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { backgroundColor: colors.paper, flex: 1 },
  canvas: { backgroundColor: colors.canvas },
  scroll: { flexGrow: 1, paddingBottom: spacing.hero, paddingTop: spacing.xl, width: '100%' },
  scrollWide: { alignSelf: 'center', maxWidth: layout.maxWidth },
  intro: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.xl,
    justifyContent: 'space-between',
    paddingBottom: spacing.xxxl,
    paddingTop: spacing.lg,
  },
  introCopy: { flex: 1, gap: spacing.md, minWidth: 260, maxWidth: 700 },
  introTitle: { fontSize: 48, lineHeight: 52 },
  introBody: { color: colors.muted, maxWidth: 580 },
  rule: { backgroundColor: colors.ink, height: StyleSheet.hairlineWidth, width: '100%' },
  backBar: { alignItems: 'center', flexDirection: 'row', gap: 20, marginBottom: spacing.xxxl, minHeight: 44 },
  backButton: { alignItems: 'center', flexDirection: 'row', gap: 8, minHeight: 44 },
  backText: { color: colors.ink, fontFamily: typography.semibold, fontSize: 13 },
  backTitle: { color: colors.muted, flex: 1, fontFamily: typography.medium, fontSize: 13 },
  offline: {
    alignItems: 'center',
    backgroundColor: colors.yellow,
    flexDirection: 'row',
    gap: 10,
    justifyContent: 'center',
    minHeight: 42,
    paddingHorizontal: 20,
    paddingVertical: 8,
  },
  offlineText: { color: colors.ink, flexShrink: 1, fontFamily: typography.medium, fontSize: 12, lineHeight: 17 },
  topBar: {
    alignItems: 'center',
    borderBottomColor: colors.mist,
    borderBottomWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: spacing.xl,
    paddingBottom: spacing.lg,
  },
  topBarActions: { alignItems: 'center', flexDirection: 'row', gap: spacing.md },
  profile: {
    alignItems: 'center',
    borderColor: colors.ink,
    borderRadius: 999,
    borderWidth: 1,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
});
