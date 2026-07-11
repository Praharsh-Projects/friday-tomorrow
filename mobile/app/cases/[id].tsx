import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { ApiError } from '@/src/api/http';
import { useReplyToCase, useSupportCase } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { Pill, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatTime } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function CaseDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const query = useSupportCase(id);
  const reply = useReplyToCase(id);
  const [message, setMessage] = useState('');
  const [error, setError] = useState<string | null>(null);
  const supportCase = query.data;

  const sendReply = async () => {
    const body = message.trim();
    if (body.length < 2) return;
    setError(null);
    try {
      await reply.mutateAsync(body);
      setMessage('');
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : t('error.body'));
    }
  };

  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="case-detail-screen">
      <BackBar onBack={() => router.back()} title={supportCase?.caseNumber} />
      {query.isPending ? <LoadingState /> : query.isError || !supportCase ? <ErrorState onRetry={() => void query.refetch()} /> : (
        <>
          <PageIntro
            action={<Pill tone={supportCase.status === 'resolved' ? 'success' : supportCase.status === 'waiting_for_customer' ? 'yellow' : 'info'}>{t(`case.${supportCase.status}`)}</Pill>}
            body={`${supportCase.caseNumber} · ${supportCase.categoryLabel}`}
            eyebrow={t('support.eyebrow')}
            title={supportCase.subject}
          />
          <View style={styles.original}>
            <Text style={styles.originalLabel}>{formatTime(supportCase.createdAt, language)}</Text>
            <BodyText style={styles.originalBody}>{supportCase.description}</BodyText>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('support.timeline')} />
            <View style={styles.timeline}>
              {supportCase.timeline.map((event, index) => (
                <View key={`${event.status}-${index}`} style={styles.timelineRow}>
                  <View style={[styles.timelineDot, event.completed && styles.timelineDotComplete]} />
                  <View style={styles.timelineCopy}>
                    <Text style={[styles.timelineLabel, !event.completed && styles.timelineMuted]}>{event.label}</Text>
                    {event.at ? <Text style={styles.timelineDate}>{formatTime(event.at, language)}</Text> : null}
                  </View>
                </View>
              ))}
            </View>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('support.messages')} />
            <View style={styles.messages}>
              {supportCase.messages.map((item) => (
                <View key={item.id} style={[styles.message, item.sender === 'customer' ? styles.customerMessage : styles.supportMessage]}>
                  <Text style={styles.sender}>{item.sender === 'customer' ? (language === 'sv' ? 'Du' : 'You') : 'Customer care'}</Text>
                  <BodyText style={styles.messageBody}>{item.body}</BodyText>
                  <Text style={styles.messageTime}>{formatTime(item.createdAt, language)}</Text>
                </View>
              ))}
            </View>
          </View>

          {supportCase.status !== 'resolved' ? (
            <View style={styles.reply}>
              <Field
                label={t('support.reply')}
                maxLength={2000}
                multiline
                onChangeText={setMessage}
                placeholder={t('support.replyPlaceholder')}
                testID="case-message-input"
                value={message}
              />
              <Button
                disabled={isOffline || message.trim().length < 2}
                icon="arrow-up"
                loading={reply.isPending}
                onPress={() => void sendReply()}
                testID="case-reply-button"
              >
                {t('common.send')}
              </Button>
              {error ? <BodyText accessibilityRole="alert" style={styles.error}>{error}</BodyText> : null}
            </View>
          ) : null}
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  original: { backgroundColor: colors.yellowSoft, gap: spacing.sm, padding: spacing.xl },
  originalLabel: { color: colors.muted, fontFamily: typography.medium, fontSize: 11 },
  originalBody: { fontSize: 17, lineHeight: 27 },
  section: { marginTop: spacing.hero },
  timeline: { paddingVertical: spacing.xl },
  timelineRow: { flexDirection: 'row', gap: spacing.lg, minHeight: 64 },
  timelineDot: { backgroundColor: colors.paper, borderColor: colors.mist, borderRadius: 99, borderWidth: 2, height: 16, marginTop: 3, width: 16 },
  timelineDotComplete: { backgroundColor: colors.yellow, borderColor: colors.ink },
  timelineCopy: { borderBottomColor: colors.mist, borderBottomWidth: 1, flex: 1, gap: 3, paddingBottom: spacing.lg },
  timelineLabel: { color: colors.ink, fontFamily: typography.semibold, fontSize: 14 },
  timelineMuted: { color: colors.muted },
  timelineDate: { color: colors.muted, fontFamily: typography.regular, fontSize: 11 },
  messages: { gap: spacing.md, paddingVertical: spacing.xl },
  message: { gap: spacing.sm, maxWidth: 640, padding: spacing.lg },
  customerMessage: { alignSelf: 'flex-end', backgroundColor: colors.yellowSoft },
  supportMessage: { alignSelf: 'flex-start', backgroundColor: colors.canvas },
  sender: { color: colors.ink, fontFamily: typography.semibold, fontSize: 11, textTransform: 'uppercase' },
  messageBody: { fontSize: 15, lineHeight: 23 },
  messageTime: { color: colors.muted, fontFamily: typography.regular, fontSize: 10 },
  reply: { borderTopColor: colors.ink, borderTopWidth: 1, gap: spacing.lg, marginTop: spacing.xxl, paddingTop: spacing.xl },
  error: { color: colors.danger },
});
