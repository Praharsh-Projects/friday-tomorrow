import { useRouter } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';

import { useLabEvaluations, useLabEvents, useLabOverview, useRunLabEvaluation } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, Pill, SectionTitle } from '@/src/components/Rows';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatTime } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function EngineeringLabScreen() {
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const overview = useLabOverview();
  const entitled = overview.data?.entitled === true;
  const events = useLabEvents(entitled);
  const evaluations = useLabEvaluations(entitled);
  const run = useRunLabEvaluation();

  const runSuite = async (suite: 'offline' | 'provider') => {
    try {
      await run.mutateAsync(suite);
    } catch {
      // TanStack Query exposes the localized server error directly below the controls.
    }
  };

  const refresh = () => void Promise.all([overview.refetch(), events.refetch(), evaluations.refetch()]);
  return (
    <Screen background="canvas" onRefresh={refresh} refreshing={overview.isRefetching || events.isRefetching || evaluations.isRefetching} testID="engineering-lab-screen">
      <BackBar onBack={() => router.back()} />
      <PageIntro body={t('lab.body')} eyebrow={t('lab.eyebrow')} title={t('lab.title')} />
      {overview.isPending ? <LoadingState /> : overview.isError ? <ErrorState onRetry={() => void overview.refetch()} /> : !overview.data.entitled ? (
        <EmptyState icon="lock-closed-outline" title={t('lab.notEntitled')} />
      ) : (
        <>
          <View style={styles.demoBand}>
            <Pill tone="yellow">DEMO ONLY</Pill>
            <BodyText style={styles.demoCopy}>{language === 'sv' ? 'Tekniska signaler visas endast för den fiktiva demokunden.' : 'Technical signals are visible only to the fictional demo customer.'}</BodyText>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('lab.providers')} />
            {overview.data.providers.map((provider) => (
              <View key={provider.id} style={styles.provider}>
                <View style={styles.providerCopy}>
                  <Text style={styles.providerName}>{provider.id}</Text>
                  <Text style={styles.providerModel}>{provider.model}</Text>
                </View>
                <Pill tone={provider.enabled && provider.configured ? 'success' : 'neutral'}>{provider.enabled && provider.configured ? 'ready' : provider.enabled ? 'not configured' : 'disabled'}</Pill>
              </View>
            ))}
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('lab.outbox')} />
            <View style={styles.metrics}>
              <KeyValue large label={t('lab.processed')} value={String(overview.data.outbox.processed)} />
              <KeyValue large label={t('lab.pending')} value={String(overview.data.outbox.pending)} />
              <KeyValue large label={t('lab.failed')} value={String(overview.data.outbox.failed)} />
            </View>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('lab.capabilities')} />
            <View style={styles.capabilities}>
              {overview.data.capabilities.map((capability) => <Pill key={capability} tone="info">{capability}</Pill>)}
            </View>
          </View>

          <View style={styles.section}>
            <SectionTitle
              action={<Pill tone="success">{t('lab.passRate')} {Math.round((overview.data.evaluations.passRate <= 1 ? overview.data.evaluations.passRate * 100 : overview.data.evaluations.passRate))}%</Pill>}
              title={t('lab.evaluations')}
            />
            <View style={styles.actions}>
              <Button disabled={isOffline} icon="flash-outline" loading={run.isPending} onPress={() => void runSuite('offline')} testID="lab-run-offline" variant="yellow">{t('lab.runOffline')}</Button>
              <Button disabled={isOffline} icon="cloud-outline" loading={run.isPending} onPress={() => void runSuite('provider')} testID="lab-run-provider" variant="outline">{t('lab.runProvider')}</Button>
            </View>
            {run.error ? <BodyText accessibilityRole="alert" style={styles.error}>{run.error.message}</BodyText> : null}
            {evaluations.isPending ? <LoadingState /> : evaluations.isError ? <ErrorState onRetry={() => void evaluations.refetch()} /> : evaluations.data.map((evaluation) => (
              <View key={evaluation.id} style={styles.evaluation} testID={`lab-eval-${evaluation.id}`}>
                <View style={styles.providerCopy}>
                  <Text style={styles.providerName}>{evaluation.suite} · {evaluation.provider}</Text>
                  <Text style={styles.providerModel}>{formatTime(evaluation.createdAt, language)} · {evaluation.durationMs} ms</Text>
                </View>
                <Text style={styles.score}>{Math.round((evaluation.score <= 1 ? evaluation.score * 100 : evaluation.score))}%</Text>
                <Pill tone={evaluation.status === 'passed' ? 'success' : 'yellow'}>{evaluation.status}</Pill>
              </View>
            ))}
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('lab.events')} />
            {events.isPending ? <LoadingState /> : events.isError ? <ErrorState onRetry={() => void events.refetch()} /> : events.data.map((event) => (
              <View key={event.id} style={styles.event}>
                <Text style={styles.eventType}>{event.type}</Text>
                <BodyText style={styles.eventDetail}>{event.detail}</BodyText>
                <Text style={styles.providerModel}>{event.source} · {event.status} · {formatTime(event.createdAt, language)}</Text>
              </View>
            ))}
          </View>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  demoBand: { alignItems: 'center', backgroundColor: colors.yellowSoft, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, padding: spacing.lg },
  demoCopy: { color: colors.muted, flex: 1, fontSize: 12, minWidth: 220 },
  section: { marginTop: spacing.xxxl },
  provider: { alignItems: 'center', backgroundColor: colors.paper, borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', gap: spacing.lg, minHeight: 74, padding: spacing.lg },
  providerCopy: { flex: 1, gap: 4 },
  providerName: { color: colors.ink, fontFamily: typography.semibold, fontSize: 14, textTransform: 'capitalize' },
  providerModel: { color: colors.muted, fontFamily: typography.regular, fontSize: 11 },
  metrics: { backgroundColor: colors.paper, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xxl, padding: spacing.xl },
  capabilities: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, paddingTop: spacing.xl },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, paddingVertical: spacing.xl },
  evaluation: { alignItems: 'center', backgroundColor: colors.paper, borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, padding: spacing.lg },
  score: { color: colors.ink, fontFamily: typography.medium, fontSize: 20 },
  event: { borderBottomColor: colors.mist, borderBottomWidth: 1, gap: 6, paddingVertical: spacing.lg },
  eventType: { color: colors.ink, fontFamily: typography.semibold, fontSize: 12, textTransform: 'uppercase' },
  eventDetail: { fontSize: 14, lineHeight: 21 },
  error: { color: colors.danger },
});
