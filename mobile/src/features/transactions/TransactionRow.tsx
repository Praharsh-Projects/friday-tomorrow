import { useRouter } from 'expo-router';

import type { Transaction } from '@/src/api/types';
import { DataRow, Pill } from '@/src/components/Rows';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate, formatMoney } from '@/src/lib/format';

export function TransactionRow({ transaction }: { transaction: Transaction }) {
  const router = useRouter();
  const { language, t } = useI18n();
  const label = transaction.kind === 'mortgageExtraPayment' ? t('transactions.extraPayment') : t('transactions.transfer');
  const tone = transaction.status === 'completed' ? 'success' : transaction.status === 'pending' ? 'yellow' : 'neutral';
  const status = t(`transactions.${transaction.status}`);
  return (
    <DataRow
      badge={<Pill tone={tone}>{status}</Pill>}
      meta={formatMoney(transaction.amountMinor, language, transaction.currency)}
      onPress={() => router.push({ pathname: '/transactions/[id]', params: { id: transaction.id } })}
      subtitle={`${transaction.reference} · ${formatDate(transaction.createdAt, language)}`}
      testID={`transaction-row-${transaction.id}`}
      title={label}
    />
  );
}
