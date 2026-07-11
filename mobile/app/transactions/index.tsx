import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { useTransactions } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { SectionTitle } from '@/src/components/Rows';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { TransactionRow } from '@/src/features/transactions/TransactionRow';
import { useI18n } from '@/src/i18n/I18nProvider';
import { spacing } from '@/src/theme/tokens';

export default function TransactionsScreen() {
  const router = useRouter();
  const query = useTransactions();
  const { t } = useI18n();
  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="transactions-screen">
      <BackBar onBack={() => router.back()} />
      <PageIntro body={t('transactions.history')} eyebrow={t('transactions.eyebrow')} title={t('transactions.title')} />
      <View style={styles.actions}>
        <Button icon="swap-horizontal" onPress={() => router.push({ pathname: '/transactions/new', params: { kind: 'ownProductTransfer' } })} testID="transaction-new-transfer" variant="yellow">{t('transactions.transfer')}</Button>
        <Button icon="home-outline" onPress={() => router.push({ pathname: '/transactions/new', params: { kind: 'mortgageExtraPayment' } })} testID="transaction-new-mortgage" variant="outline">{t('transactions.extraPayment')}</Button>
      </View>
      <View style={styles.list}>
        <SectionTitle title={t('transactions.history')} />
        {query.isPending ? <LoadingState /> : query.isError ? <ErrorState onRetry={() => void query.refetch()} /> : !query.data.length ? (
          <EmptyState icon="swap-horizontal-outline" title={t('transactions.empty')} />
        ) : query.data.map((transaction) => <TransactionRow key={transaction.id} transaction={transaction} />)}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md },
  list: { marginTop: spacing.hero },
});
