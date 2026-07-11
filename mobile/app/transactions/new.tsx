import * as Crypto from 'expo-crypto';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useCreateTransaction, useProducts, useQuoteTransaction, useStepUp } from '@/src/api/hooks';
import type { Product, Transaction, TransactionKind, TransactionQuote } from '@/src/api/types';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, Pill, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText, Label } from '@/src/components/Typography';
import { openPdfResponse } from '@/src/features/documents/openDocument';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate, formatMoney, formatTime } from '@/src/lib/format';
import { parseSekToMinor } from '@/src/lib/moneyInput';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { transactionService } from '@/src/api/services';
import { colors, spacing, typography } from '@/src/theme/tokens';

type Stage = 'details' | 'review' | 'stepup' | 'confirmation';

export default function NewTransactionScreen() {
  const params = useLocalSearchParams<{ kind?: string; sourceProductId?: string; targetProductId?: string }>();
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const products = useProducts();
  const quoteMutation = useQuoteTransaction();
  const stepUp = useStepUp();
  const create = useCreateTransaction();
  const initialKind: TransactionKind = params.kind === 'mortgageExtraPayment' ? 'mortgageExtraPayment' : 'ownProductTransfer';
  const [kind, setKind] = useState<TransactionKind>(initialKind);
  const [sourceId, setSourceId] = useState(typeof params.sourceProductId === 'string' ? params.sourceProductId : '');
  const [targetId, setTargetId] = useState(typeof params.targetProductId === 'string' ? params.targetProductId : '');
  const [amount, setAmount] = useState('1000');
  const [pin, setPin] = useState('');
  const [stage, setStage] = useState<Stage>('details');
  const [quote, setQuote] = useState<TransactionQuote | null>(null);
  const [transaction, setTransaction] = useState<Transaction | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState(() => Crypto.randomUUID());
  const [error, setError] = useState<string | null>(null);

  const mortgage = products.data?.find((product) => product.type === 'mortgage');
  const sourceProducts = useMemo(() => products.data?.filter((product) => product.type === 'savings') ?? [], [products.data]);
  const effectiveSource = sourceId || sourceProducts[0]?.id || '';
  const targetProducts = useMemo(
    () => kind === 'mortgageExtraPayment'
      ? (mortgage ? [mortgage] : [])
      : products.data?.filter((product) => product.id !== effectiveSource && product.type !== 'mortgage') ?? [],
    [effectiveSource, kind, mortgage, products.data],
  );
  const effectiveTarget = targetId || targetProducts[0]?.id || '';

  const requestQuote = async () => {
    const amountMinor = parseSekToMinor(amount);
    if (!amountMinor || !effectiveSource || !effectiveTarget || effectiveSource === effectiveTarget) {
      setError(t('transactions.detailsError'));
      return;
    }
    setError(null);
    try {
      const next = await quoteMutation.mutateAsync({ kind, sourceProductId: effectiveSource, targetProductId: effectiveTarget, amountMinor });
      setQuote(next);
      setIdempotencyKey(Crypto.randomUUID());
      setStage('review');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('error.body'));
    }
  };

  const confirm = async () => {
    if (!quote || !/^\d{4}$/.test(pin)) return;
    setError(null);
    try {
      const grant = await stepUp.mutateAsync({ pin, purpose: 'transaction', resourceId: quote.id });
      const confirmed = await create.mutateAsync({ quoteId: quote.id, idempotencyKey, stepUpToken: grant.stepUpToken });
      setTransaction(confirmed);
      setStage('confirmation');
      setPin('');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('error.body'));
    }
  };

  const openReceipt = async () => {
    if (!transaction) return;
    setError(null);
    try {
      const response = await transactionService.receipt(transaction.id);
      await openPdfResponse(response, `receipt-${transaction.reference}.pdf`, `transaction-${transaction.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('documents.pdfError'));
    }
  };

  const back = () => {
    if (stage === 'details') router.back();
    else if (stage === 'review') {
      setStage('details');
      quoteMutation.reset();
    } else if (stage === 'stepup') setStage('review');
    else router.replace('/transactions');
  };

  return (
    <Screen testID={`transaction-${stage}-screen`}>
      <BackBar onBack={back} />
      {products.isPending ? <LoadingState /> : products.isError ? <ErrorState onRetry={() => void products.refetch()} /> : (
        <>
          <Progress stage={stage} />
          {stage === 'details' ? (
            <DetailsStage
              amount={amount}
              effectiveSource={effectiveSource}
              effectiveTarget={effectiveTarget}
              kind={kind}
              onAmount={setAmount}
              onKind={(next) => {
                setKind(next);
                setTargetId('');
              }}
              onQuote={() => void requestQuote()}
              onSource={setSourceId}
              onTarget={setTargetId}
              products={products.data}
              sourceProducts={sourceProducts}
              targetProducts={targetProducts}
              loading={quoteMutation.isPending}
              disabled={isOffline}
            />
          ) : stage === 'review' && quote ? (
            <ReviewStage onContinue={() => setStage('stepup')} quote={quote} />
          ) : stage === 'stepup' && quote ? (
            <View style={styles.stage}>
              <PageIntro body={t('transactions.stepUpBody')} eyebrow={t('transactions.eyebrow')} title={t('transactions.stepUp')} />
              <Field keyboardType="number-pad" label={t('auth.pin')} maxLength={4} onChangeText={setPin} secureTextEntry testID="transaction-step-up-pin" value={pin} />
              <Button disabled={isOffline || !/^\d{4}$/.test(pin)} icon="shield-checkmark-outline" loading={stepUp.isPending || create.isPending} onPress={() => void confirm()} testID="transaction-confirm" variant="yellow">
                {stepUp.isPending || create.isPending ? t('transactions.confirming') : t('transactions.confirm')}
              </Button>
            </View>
          ) : stage === 'confirmation' && transaction ? (
            <View accessibilityLiveRegion="polite" style={styles.stage}>
              <View style={styles.successMark}><Text style={styles.successMarkText}>✓</Text></View>
              <PageIntro body={`${t('transactions.reference')} ${transaction.reference}`} eyebrow={t('transactions.eyebrow')} title={t('transactions.complete')} />
              <View style={styles.confirmationBand}>
                <KeyValue label={t('transactions.amount')} value={formatMoney(transaction.amountMinor, language)} large />
                <KeyValue label={t('products.status')} value={t(`transactions.${transaction.status}`)} />
                <KeyValue label={t('common.updated')} value={formatDate(transaction.createdAt, language)} />
              </View>
              <View style={styles.actions}>
                {transaction.status === 'completed' ? (
                  <Button icon="document-text-outline" onPress={() => void openReceipt()} testID="transaction-open-receipt" variant="outline">{t('transactions.receipt')}</Button>
                ) : (
                  <Button icon="time-outline" onPress={() => router.replace({ pathname: '/transactions/[id]', params: { id: transaction.id } })} testID="transaction-view-detail" variant="outline">{t('common.open')}</Button>
                )}
                <Button icon="checkmark" onPress={() => router.replace('/transactions')} testID="transaction-done">{t('common.done')}</Button>
              </View>
            </View>
          ) : null}
          {error ? <BodyText accessibilityRole="alert" style={styles.error}>{error}</BodyText> : null}
        </>
      )}
    </Screen>
  );
}

function Progress({ stage }: { stage: Stage }) {
  const active = stage === 'details' ? 0 : stage === 'review' ? 1 : stage === 'stepup' ? 2 : 3;
  return (
    <View accessibilityLabel={`Step ${active + 1} of 4`} style={styles.progress}>
      {[0, 1, 2, 3].map((step) => <View key={step} style={[styles.progressSegment, step <= active && styles.progressActive]} />)}
    </View>
  );
}

function DetailsStage({ amount, disabled, effectiveSource, effectiveTarget, kind, loading, onAmount, onKind, onQuote, onSource, onTarget, products, sourceProducts, targetProducts }: {
  amount: string;
  disabled: boolean;
  effectiveSource: string;
  effectiveTarget: string;
  kind: TransactionKind;
  loading: boolean;
  onAmount: (value: string) => void;
  onKind: (kind: TransactionKind) => void;
  onQuote: () => void;
  onSource: (id: string) => void;
  onTarget: (id: string) => void;
  products: Product[];
  sourceProducts: Product[];
  targetProducts: Product[];
}) {
  const { language, t } = useI18n();
  return (
    <View style={styles.stage}>
      <PageIntro eyebrow={t('transactions.eyebrow')} title={t('transactions.title')} />
      <View accessibilityRole="radiogroup" style={styles.kindRow}>
        {(['ownProductTransfer', 'mortgageExtraPayment'] as const).map((item) => (
          <Pressable accessibilityRole="radio" accessibilityState={{ checked: kind === item }} key={item} onPress={() => onKind(item)} style={[styles.kind, kind === item && styles.kindActive]} testID={`transaction-kind-${item}`}>
            <Text style={styles.kindText}>{item === 'ownProductTransfer' ? t('transactions.transfer') : t('transactions.extraPayment')}</Text>
          </Pressable>
        ))}
      </View>
      <ProductPicker label={t('transactions.from')} onSelect={onSource} products={sourceProducts} selected={effectiveSource} testPrefix="transaction-source" />
      <ProductPicker label={t('transactions.to')} onSelect={onTarget} products={targetProducts} selected={effectiveTarget} testPrefix="transaction-target" />
      <Field keyboardType="decimal-pad" label={t('transactions.amount')} onChangeText={onAmount} testID="transaction-amount-input" value={amount} />
      {effectiveSource ? <BodyText style={styles.muted}>{products.find((item) => item.id === effectiveSource)?.title} · {formatMoney(products.find((item) => item.id === effectiveSource)?.balanceMinor ?? 0, language)}</BodyText> : null}
      <Button disabled={disabled} icon="arrow-forward" loading={loading} onPress={onQuote} testID="transaction-request-quote" variant="yellow">{loading ? t('transactions.quoting') : t('transactions.quote')}</Button>
    </View>
  );
}

function ProductPicker({ label, onSelect, products, selected, testPrefix }: { label: string; onSelect: (id: string) => void; products: Product[]; selected: string; testPrefix: string }) {
  const { language } = useI18n();
  return (
    <View style={styles.picker}>
      <Label>{label}</Label>
      <View accessibilityRole="radiogroup" style={styles.productOptions}>
        {products.map((product) => (
          <Pressable accessibilityRole="radio" accessibilityState={{ checked: product.id === selected }} key={product.id} onPress={() => onSelect(product.id)} style={[styles.productOption, product.id === selected && styles.productActive]} testID={`${testPrefix}-${product.id}`}>
            <Text style={styles.productTitle}>{product.title}</Text>
            <Text style={styles.productMeta}>{product.accountNumberMasked} · {formatMoney(product.balanceMinor, language)}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

function ReviewStage({ onContinue, quote }: { onContinue: () => void; quote: TransactionQuote }) {
  const { language, t } = useI18n();
  return (
    <View style={styles.stage}>
      <PageIntro body={t('transactions.validUntil', { time: formatTime(quote.expiresAt, language) })} eyebrow={t('transactions.eyebrow')} title={t('transactions.review')} />
      <View style={styles.quoteBand}>
        <KeyValue label={t('transactions.amount')} value={formatMoney(quote.amountMinor, language)} large />
        <KeyValue label={t('transactions.fee')} value={formatMoney(quote.feeMinor, language)} />
        <KeyValue label={t('transactions.totalDebit')} value={formatMoney(quote.totalDebitMinor, language)} />
        <KeyValue label={t('transactions.execution')} value={quote.execution === 'immediate' ? t('transactions.immediate') : t('transactions.pending')} />
        {quote.scheduledFor ? <KeyValue label={t('transactions.scheduled')} value={formatDate(quote.scheduledFor, language)} /> : null}
      </View>
      <SectionTitle title={t('transactions.disclosures')} />
      <View style={styles.disclosures}>
        {quote.disclosures.map((disclosure) => <BodyText key={disclosure}>— {disclosure}</BodyText>)}
      </View>
      <View style={styles.secureNote}><Pill tone="yellow">STEP-UP</Pill><BodyText style={styles.muted}>{t('transactions.stepUpBody')}</BodyText></View>
      <Button icon="shield-checkmark-outline" onPress={onContinue} testID="transaction-review-continue" variant="yellow">{t('common.continue')}</Button>
    </View>
  );
}

const styles = StyleSheet.create({
  progress: { flexDirection: 'row', gap: 5, marginBottom: spacing.xl },
  progressSegment: { backgroundColor: colors.mist, flex: 1, height: 3 },
  progressActive: { backgroundColor: colors.ink },
  stage: { gap: spacing.xl },
  kindRow: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  kind: { borderColor: colors.ink, borderRadius: 999, borderWidth: 1, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  kindActive: { backgroundColor: colors.yellow },
  kindText: { color: colors.ink, fontFamily: typography.medium, fontSize: 12 },
  picker: { gap: spacing.md },
  productOptions: { gap: spacing.sm },
  productOption: { borderColor: colors.mist, borderWidth: 1, gap: 4, padding: spacing.lg },
  productActive: { borderColor: colors.ink, borderLeftColor: colors.yellow, borderLeftWidth: 8 },
  productTitle: { color: colors.ink, fontFamily: typography.semibold, fontSize: 14 },
  productMeta: { color: colors.muted, fontFamily: typography.regular, fontSize: 12 },
  quoteBand: { backgroundColor: colors.yellowSoft, padding: spacing.xl },
  confirmationBand: { borderBottomColor: colors.ink, borderBottomWidth: 1, borderTopColor: colors.ink, borderTopWidth: 1, paddingVertical: spacing.lg },
  disclosures: { gap: spacing.sm },
  secureNote: { alignItems: 'center', flexDirection: 'row', gap: spacing.md },
  successMark: { alignItems: 'center', backgroundColor: colors.yellow, borderRadius: 999, height: 62, justifyContent: 'center', width: 62 },
  successMarkText: { color: colors.ink, fontFamily: typography.medium, fontSize: 28 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md },
  muted: { color: colors.muted, fontSize: 12 },
  error: { color: colors.danger, marginTop: spacing.lg },
});
