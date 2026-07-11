import { useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { ApiError } from '@/src/api/http';
import { queryKeys, useAcknowledgeDocument, useDocument, useExplainDocument } from '@/src/api/hooks';
import { documentService } from '@/src/api/services';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, Pill, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { openCustomerDocument, openPdfResponse } from '@/src/features/documents/openDocument';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function DocumentDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const client = useQueryClient();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const query = useDocument(id);
  const acknowledge = useAcknowledgeDocument();
  const explain = useExplainDocument(id);
  const [opening, setOpening] = useState(false);
  const [openingReceipt, setOpeningReceipt] = useState(false);
  const [question, setQuestion] = useState('');
  const [error, setError] = useState<string | null>(null);
  const document = query.data;

  const openPdf = async () => {
    if (!document) return;
    setOpening(true);
    setError(null);
    try {
      await openCustomerDocument(document.id, document.fileName);
      await client.invalidateQueries({ queryKey: queryKeys.documents });
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : t('documents.pdfError'));
    } finally {
      setOpening(false);
    }
  };

  const openAcknowledgementReceipt = async () => {
    if (!document) return;
    setOpeningReceipt(true);
    setError(null);
    try {
      const response = await documentService.acknowledgementReceipt(document.id);
      await openPdfResponse(response, `acknowledgement-${document.fileName}`, `acknowledgement-${document.id}`);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : t('documents.pdfError'));
    } finally {
      setOpeningReceipt(false);
    }
  };

  const explainDocument = async () => {
    setError(null);
    try {
      await explain.mutateAsync({
        language,
        ...(question.trim() ? { question: question.trim() } : {}),
      });
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : t('error.body'));
    }
  };

  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="document-detail-screen">
      <BackBar onBack={() => router.back()} title={document?.title} />
      {query.isPending ? <LoadingState /> : query.isError || !document ? <ErrorState onRetry={() => void query.refetch()} /> : (
        <>
          <PageIntro
            action={document.requiresAcknowledgement && !document.acknowledgedAt ? <Pill tone="yellow">{t('documents.review')}</Pill> : document.acknowledgedAt ? <Pill tone="success">{t('documents.reviewed')}</Pill> : undefined}
            body={document.category}
            eyebrow="PDF"
            title={document.title}
          />
          <View style={styles.documentPanel}>
            <View style={styles.pdfMark}>
              <Text style={styles.pdfText}>PDF</Text>
            </View>
            <View style={styles.meta}>
              <KeyValue label={t('common.updated')} value={formatDate(document.publishedAt, language)} />
              <KeyValue label="File" value={document.fileName} />
            </View>
          </View>
          <View style={styles.actions}>
            <Button
              disabled={isOffline}
              icon="open-outline"
              loading={opening}
              onPress={() => void openPdf()}
              testID={`document-open-${document.id}`}
              variant="yellow"
            >
              {opening ? t('documents.opening') : t('documents.openPdf')}
            </Button>
            {document.requiresAcknowledgement && !document.acknowledgedAt ? (
              <Button
                disabled={isOffline}
                icon="checkmark"
                loading={acknowledge.isPending}
                onPress={() => acknowledge.mutate(document.id)}
                testID={`document-acknowledge-${document.id}`}
                variant="outline"
              >
                {acknowledge.isPending ? t('documents.acknowledging') : t('documents.acknowledge')}
              </Button>
            ) : null}
          </View>
          {error || acknowledge.error ? (
            <BodyText accessibilityRole="alert" style={styles.error}>{error ?? (acknowledge.error as Error).message}</BodyText>
          ) : null}
          {document.acknowledgedAt ? <BodyText style={styles.success}>✓ {t('documents.acknowledged')} · {formatDate(document.acknowledgedAt, language)}</BodyText> : null}
          {document.acknowledgedAt ? (
            <View style={styles.receiptAction}>
              <Button
                icon="receipt-outline"
                loading={openingReceipt}
                onPress={() => void openAcknowledgementReceipt()}
                testID={`document-ack-receipt-${document.id}`}
                variant="quiet"
              >
                {t('documents.ackReceipt')}
              </Button>
            </View>
          ) : null}

          <View style={styles.explainSection}>
            <SectionTitle title={t('documents.explain')} />
            <BodyText style={styles.explainIntro}>{t('documents.aiDisclaimer')}</BodyText>
            <Field
              label={t('documents.question')}
              maxLength={500}
              multiline
              onChangeText={setQuestion}
              placeholder={t('documents.questionPlaceholder')}
              testID="document-explanation-question"
              value={question}
            />
            <Button
              disabled={isOffline}
              icon="sparkles-outline"
              loading={explain.isPending}
              onPress={() => void explainDocument()}
              testID={`document-explain-${document.id}`}
              variant="yellow"
            >
              {explain.isPending ? t('documents.explaining') : t('documents.explain')}
            </Button>
            {explain.data ? (
              <View accessibilityLiveRegion="polite" style={styles.explanation} testID="document-explanation-result">
                <View style={styles.explanationMeta}>
                  <Pill tone={explain.data.safetyState === 'grounded' ? 'success' : 'yellow'}>{explain.data.safetyState}</Pill>
                  <Text style={styles.confidence}>{Math.round(explain.data.confidence * 100)}% · {explain.data.mode}</Text>
                </View>
                {explain.data.safetyState === 'blocked' ? <BodyText>{t('documents.blocked')}</BodyText> : explain.data.safetyState === 'insufficientEvidence' ? <BodyText>{t('documents.insufficient')}</BodyText> : <BodyText style={styles.answer}>{explain.data.answer}</BodyText>}
                {explain.data.citations.length ? (
                  <View style={styles.citations}>
                    <SectionTitle title={t('documents.evidence')} />
                    {explain.data.citations.map((citation) => (
                      <View key={citation.chunkId} style={styles.citation} testID={`document-citation-${citation.chunkId}`}>
                        <Text style={styles.citationLabel}>{t('documents.page', { page: citation.page })} · {citation.section}</Text>
                        <BodyText style={styles.citationQuote}>“{citation.excerpt}”</BodyText>
                        <Button onPress={() => void openPdf()} variant="outline">{t('documents.openPdf')}</Button>
                      </View>
                    ))}
                  </View>
                ) : null}
              </View>
            ) : null}
          </View>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  documentPanel: { alignItems: 'stretch', borderBottomColor: colors.ink, borderBottomWidth: 1, borderTopColor: colors.ink, borderTopWidth: 1, flexDirection: 'row', gap: spacing.xl, paddingVertical: spacing.xl },
  pdfMark: { alignItems: 'center', backgroundColor: colors.ink, height: 100, justifyContent: 'center', width: 78 },
  pdfText: { color: colors.yellow, fontFamily: typography.semibold, fontSize: 15, letterSpacing: 1.5 },
  meta: { flex: 1 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, marginTop: spacing.xxl },
  error: { color: colors.danger, marginTop: spacing.lg },
  success: { color: colors.success, fontFamily: typography.medium, marginTop: spacing.lg },
  receiptAction: { marginTop: spacing.md },
  explainSection: { gap: spacing.lg, marginTop: spacing.hero },
  explainIntro: { color: colors.muted, fontSize: 13, maxWidth: 680 },
  explanation: { backgroundColor: colors.canvas, gap: spacing.lg, padding: spacing.xl },
  explanationMeta: { alignItems: 'center', flexDirection: 'row', gap: spacing.md, justifyContent: 'space-between' },
  confidence: { color: colors.muted, fontFamily: typography.medium, fontSize: 11 },
  answer: { fontSize: 18, lineHeight: 29 },
  citations: { gap: spacing.md },
  citation: { borderBottomColor: colors.mist, borderBottomWidth: 1, gap: spacing.md, paddingVertical: spacing.lg },
  citationLabel: { color: colors.ink, fontFamily: typography.semibold, fontSize: 11, textTransform: 'uppercase' },
  citationQuote: { color: colors.muted, fontSize: 14, lineHeight: 22 },
});
