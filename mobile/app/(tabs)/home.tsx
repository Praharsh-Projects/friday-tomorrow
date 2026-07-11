import { Ionicons } from '@expo/vector-icons';
import { type Href, useRouter } from 'expo-router';
import { Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';

import { useActionCenter, useDashboard } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { PageIntro, Screen, TopBar } from '@/src/components/Layout';
import { Pill, SectionTitle } from '@/src/components/Rows';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { BodyText, Eyebrow } from '@/src/components/Typography';
import { ProductRow } from '@/src/features/products/ProductRow';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate, formatMoney } from '@/src/lib/format';
import { isHovered } from '@/src/lib/pressableState';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function HomeScreen() {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const dashboard = useDashboard();
  const actionCenter = useActionCenter();
  const { language, t } = useI18n();

  return (
    <Screen onRefresh={() => void Promise.all([dashboard.refetch(), actionCenter.refetch()])} refreshing={dashboard.isRefetching || actionCenter.isRefetching} testID="home-screen">
      <TopBar onProfile={() => router.push('/profile')} />
      {dashboard.isPending ? <LoadingState /> : dashboard.isError || !dashboard.data ? (
        <ErrorState onRetry={() => void dashboard.refetch()} />
      ) : (
        <>
          <PageIntro eyebrow={t('home.eyebrow')} title={dashboard.data.greeting || t('home.heroTitle')} />
          <View style={[styles.balanceBand, width >= 700 && styles.balanceBandWide]}>
            <View style={styles.balanceLead}>
              <Eyebrow style={styles.inverseMuted}>{t('home.assets')}</Eyebrow>
              <Text adjustsFontSizeToFit numberOfLines={1} style={styles.balanceValue}>
                {formatMoney(dashboard.data.totalAssetsMinor, language, dashboard.data.currency)}
              </Text>
            </View>
            <View style={styles.balanceSecondary}>
              <Eyebrow style={styles.inverseMuted}>{t('home.debt')}</Eyebrow>
              <Text style={styles.debtValue}>{formatMoney(dashboard.data.totalDebtMinor, language, dashboard.data.currency)}</Text>
            </View>
          </View>

          <View style={styles.quickStats}>
            <QuickStat icon="mail-outline" label={t('home.unread', { count: dashboard.data.unreadNotices })} onPress={() => router.push('/inbox')} />
            <QuickStat icon="document-text-outline" label={t('home.pending', { count: dashboard.data.pendingDocuments })} onPress={() => router.push('/documents')} />
            <QuickStat icon="chatbubble-outline" label={t('home.openCases', { count: dashboard.data.openCases })} onPress={() => router.push('/support')} />
          </View>

          <View style={styles.section}>
            <SectionTitle
              action={actionCenter.data?.highPriorityCount ? <Pill tone="yellow">{actionCenter.data.highPriorityCount} {language === 'sv' ? 'prioriterade' : 'priority'}</Pill> : undefined}
              title={t('home.next')}
            />
            {actionCenter.isPending ? <LoadingState /> : actionCenter.isError ? <ErrorState onRetry={() => void actionCenter.refetch()} /> : actionCenter.data.items.length ? actionCenter.data.items.map((action) => (
              <Pressable
                accessibilityRole="button"
                key={action.id}
                onPress={() => router.push(action.actionPath as Href)}
                style={(state) => [styles.action, (state.pressed || isHovered(state)) && styles.actionPressed]}
                testID={`action-center-item-${action.id}`}
              >
                <View style={[styles.actionNumber, action.priority === 'high' && styles.actionNumberHigh]}><Text style={[styles.actionNumberText, action.priority === 'high' && styles.actionNumberTextHigh]}>→</Text></View>
                <View style={styles.actionCopy}>
                  <Text style={styles.actionTitle}>{action.title}</Text>
                  {action.description ? <BodyText style={styles.actionBody}>{action.description}</BodyText> : null}
                  {action.dueAt ? <Text style={styles.actionDue}>{formatDate(action.dueAt, language)}</Text> : null}
                </View>
                <Ionicons color={colors.ink} name="arrow-forward" size={18} />
              </Pressable>
            )) : <EmptyState title={t('home.nextEmpty')} />}
          </View>

          <View style={styles.section}>
            <SectionTitle
              action={<Button onPress={() => router.push('/products')} variant="outline">{t('home.allProducts')}</Button>}
              title={t('home.products')}
            />
            {dashboard.data.products.slice(0, 3).map((product) => <ProductRow key={product.id} product={product} />)}
          </View>
        </>
      )}
    </Screen>
  );
}

function QuickStat({ icon, label, onPress }: { icon: React.ComponentProps<typeof Ionicons>['name']; label: string; onPress: () => void }) {
  return (
    <Pressable accessibilityRole="button" onPress={onPress} style={({ pressed }) => [styles.stat, pressed && { opacity: 0.55 }]}>
      <Ionicons color={colors.ink} name={icon} size={19} />
      <Text style={styles.statLabel}>{label}</Text>
      <Ionicons color={colors.ink} name="chevron-forward" size={14} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  balanceBand: { backgroundColor: colors.ink, gap: spacing.xxxl, padding: spacing.xxl },
  balanceBandWide: { alignItems: 'flex-end', flexDirection: 'row', justifyContent: 'space-between', padding: 44 },
  balanceLead: { flex: 1, gap: spacing.sm },
  balanceSecondary: { gap: spacing.sm },
  inverseMuted: { color: '#BABAB4' },
  balanceValue: { color: colors.paper, fontFamily: typography.regular, fontSize: 45, letterSpacing: -2.2, lineHeight: 52 },
  debtValue: { color: colors.yellow, fontFamily: typography.medium, fontSize: 21 },
  quickStats: { borderBottomColor: colors.ink, borderBottomWidth: 1, flexDirection: 'row', flexWrap: 'wrap' },
  stat: { alignItems: 'center', flexDirection: 'row', gap: spacing.sm, minHeight: 58, minWidth: 210, paddingHorizontal: spacing.md },
  statLabel: { color: colors.ink, flex: 1, fontFamily: typography.medium, fontSize: 12 },
  section: { marginTop: spacing.hero },
  action: { alignItems: 'center', borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', gap: spacing.lg, minHeight: 94, paddingVertical: spacing.lg },
  actionPressed: { backgroundColor: colors.canvas, paddingHorizontal: spacing.md },
  actionNumber: { alignItems: 'center', backgroundColor: colors.yellow, borderRadius: 999, height: 36, justifyContent: 'center', width: 36 },
  actionNumberHigh: { backgroundColor: colors.ink },
  actionNumberText: { color: colors.ink, fontFamily: typography.medium, fontSize: 16 },
  actionNumberTextHigh: { color: colors.yellow },
  actionCopy: { flex: 1, gap: 4 },
  actionTitle: { color: colors.ink, fontFamily: typography.semibold, fontSize: 15 },
  actionBody: { color: colors.muted, fontSize: 13, lineHeight: 19 },
  actionDue: { color: colors.ink, fontFamily: typography.semibold, fontSize: 10, textTransform: 'uppercase' },
});
