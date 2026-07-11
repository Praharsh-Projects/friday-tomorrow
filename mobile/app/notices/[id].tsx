import { type Href, useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useRef } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useAcknowledgeNotice, useMarkNoticeRead, useNotice } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { Pill } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function NoticeDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const query = useNotice(id);
  const markRead = useMarkNoticeRead();
  const acknowledge = useAcknowledgeNotice();
  const marked = useRef(false);
  const notice = query.data;

  useEffect(() => {
    if (notice && !notice.readAt && !marked.current && !isOffline) {
      marked.current = true;
      markRead.mutate(notice.id);
    }
  }, [isOffline, markRead, notice]);

  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="notice-detail-screen">
      <BackBar onBack={() => router.back()} title={notice?.title} />
      {query.isPending ? <LoadingState /> : query.isError || !notice ? <ErrorState onRetry={() => void query.refetch()} /> : (
        <>
          <PageIntro
            action={notice.kind === 'action_required' ? <Pill tone="yellow">{t('inbox.action')}</Pill> : notice.kind === 'important' ? <Pill>{t('inbox.important')}</Pill> : undefined}
            body={formatDate(notice.publishedAt, language)}
            eyebrow={t('inbox.eyebrow')}
            title={notice.title}
          />
          <View style={styles.noticeBody}>
            <Text style={styles.quote}>“</Text>
            <BodyText style={styles.body}>{notice.body}</BodyText>
          </View>
          <View style={styles.actions}>
            {notice.acknowledgementRequired && !notice.acknowledgedAt ? (
              <Button
                disabled={isOffline}
                icon="checkmark"
                loading={acknowledge.isPending}
                onPress={() => acknowledge.mutate(notice.id)}
                testID={`notice-acknowledge-${notice.id}`}
                variant="yellow"
              >
                {t('inbox.acknowledge')}
              </Button>
            ) : null}
            {notice.actionPath ? <Button icon="arrow-forward" onPress={() => router.push(notice.actionPath as Href)} variant="outline">{t('common.open')}</Button> : null}
          </View>
          {notice.acknowledgedAt ? <BodyText style={styles.success}>✓ {t('inbox.acknowledged')} · {formatDate(notice.acknowledgedAt, language)}</BodyText> : null}
          {markRead.error || acknowledge.error ? <BodyText accessibilityRole="alert" style={styles.error}>{(markRead.error ?? acknowledge.error as Error)?.message}</BodyText> : null}
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  noticeBody: { borderBottomColor: colors.ink, borderBottomWidth: 1, borderTopColor: colors.ink, borderTopWidth: 1, flexDirection: 'row', gap: spacing.xl, paddingVertical: spacing.xxl },
  quote: { color: colors.yellow, fontFamily: typography.regular, fontSize: 68, lineHeight: 65 },
  body: { flex: 1, fontSize: 19, lineHeight: 31, maxWidth: 720 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, marginTop: spacing.xxl },
  success: { color: colors.success, fontFamily: typography.medium, marginTop: spacing.lg },
  error: { color: colors.danger, marginTop: spacing.lg },
});
