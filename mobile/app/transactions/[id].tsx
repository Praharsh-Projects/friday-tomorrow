import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { useCancelTransaction, useTransaction } from '@/src/api/hooks';
import { transactionService } from '@/src/api/services';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, Pill, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { openPdfResponse } from '@/src/features/documents/openDocument';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatMoney, formatTime } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing } from '@/src/theme/tokens';

export default function TransactionDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const query = useTransaction(id);
  const cancel = useCancelTransaction(id);
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const transaction = query.data;

  const receipt = async () => {
    if (!transaction) return;
    setOpening(true);
    setError(null);
    try {
      const response = await transactionService.receipt(transaction.id);
      await openPdfResponse(response, `receipt-${transaction.reference}.pdf`, `transaction-${transaction.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('documents.pdfError'));
    } finally {
      setOpening(false);
    }
  };

  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="transaction-detail-screen">
      <BackBar onBack={() => router.back()} title={transaction?.reference} />
      {query.isPending ? <LoadingState /> : query.isError || !transaction ? <ErrorState onRetry={() => void query.refetch()} /> : (
        <>
          <PageIntro
            action={<Pill tone={transaction.status === 'completed' ? 'success' : transaction.status === 'pending' ? 'yellow' : 'neutral'}>{t(`transactions.${transaction.status}`)}</Pill>}
            body={`${t('transactions.reference')} ${transaction.reference}`}
            eyebrow={t('transactions.eyebrow')}
            title={transaction.kind === 'mortgageExtraPayment' ? t('transactions.extraPayment') : t('transactions.transfer')}
          />
          <View style={styles.summary}>
            <KeyValue large label={t('transactions.amount')} value={formatMoney(transaction.amountMinor, language, transaction.currency)} />
            <KeyValue label={t('transactions.fee')} value={formatMoney(transaction.feeMinor, language, transaction.currency)} />
            <KeyValue label={t('common.updated')} value={formatTime(transaction.createdAt, language)} />
            {transaction.scheduledFor ? <KeyValue label={t('transactions.scheduled')} value={formatTime(transaction.scheduledFor, language)} /> : null}
          </View>
          <View style={styles.actions}>
            {transaction.status === 'completed' ? <Button icon="document-text-outline" loading={opening} onPress={() => void receipt()} testID={`transaction-receipt-${transaction.id}`} variant="outline">{t('transactions.receipt')}</Button> : null}
            {transaction.cancellable ? <Button disabled={isOffline} icon="close" loading={cancel.isPending} onPress={() => cancel.mutate()} testID={`transaction-cancel-${transaction.id}`} variant="danger">{t('transactions.cancel')}</Button> : null}
          </View>
          {error || cancel.error ? <BodyText accessibilityRole="alert" style={styles.error}>{error ?? (cancel.error as Error).message}</BodyText> : null}
          {transaction.ledgerEntries.length ? (
            <View style={styles.ledger}>
              <SectionTitle title={language === 'sv' ? 'Bokföringsposter' : 'Ledger entries'} />
              {transaction.ledgerEntries.map((entry) => (
                <View key={entry.id} style={styles.entry}>
                  <KeyValue label={entry.direction === 'debit' ? (language === 'sv' ? 'Debet' : 'Debit') : (language === 'sv' ? 'Kredit' : 'Credit')} value={formatMoney(entry.amountMinor, language)} />
                  <KeyValue label={language === 'sv' ? 'Saldo efter' : 'Balance after'} value={formatMoney(entry.balanceAfterMinor, language)} />
                </View>
              ))}
            </View>
          ) : null}
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  summary: { backgroundColor: colors.yellowSoft, padding: spacing.xl },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, marginTop: spacing.xl },
  ledger: { marginTop: spacing.hero },
  entry: { borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xxl },
  error: { color: colors.danger, marginTop: spacing.lg },
});
