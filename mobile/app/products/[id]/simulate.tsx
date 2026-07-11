import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useProduct, useProductSimulation } from '@/src/api/hooks';
import type { SimulationKind, SimulationRequest } from '@/src/api/types';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText, Label } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatMoney } from '@/src/lib/format';
import { parseSekToMinor } from '@/src/lib/moneyInput';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

function kindsFor(type: 'mortgage' | 'credit' | 'savings'): SimulationKind[] {
  if (type === 'mortgage') return ['mortgageExtraPayment', 'mortgageRateChange'];
  if (type === 'credit') return ['creditRepayment'];
  return ['savingsGoal'];
}

export default function ProductSimulatorScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const productQuery = useProduct(id);
  const simulation = useProductSimulation(id);
  const product = productQuery.data;
  const allowedKinds = useMemo(() => (product ? kindsFor(product.type) : []), [product]);
  const [kind, setKind] = useState<SimulationKind | null>(null);
  const selectedKind = kind && allowedKinds.includes(kind) ? kind : allowedKinds[0];
  const [amount, setAmount] = useState('10000');
  const [rate, setRate] = useState('50');
  const [target, setTarget] = useState('250000');
  const [horizon, setHorizon] = useState(36);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    if (!selectedKind) return;
    const request: SimulationRequest = { kind: selectedKind, horizonMonths: horizon };
    if (selectedKind === 'mortgageRateChange') {
      const basisPoints = Number(rate);
      if (!Number.isFinite(basisPoints) || basisPoints < -1000 || basisPoints > 1000) {
        setError(t('transactions.detailsError'));
        return;
      }
      request.rateChangeBps = Math.round(basisPoints);
    } else if (selectedKind === 'savingsGoal') {
      const minor = parseSekToMinor(target);
      if (!minor) {
        setError(t('transactions.detailsError'));
        return;
      }
      request.targetAmountMinor = minor;
    } else {
      const minor = parseSekToMinor(amount);
      if (!minor) {
        setError(t('transactions.detailsError'));
        return;
      }
      request.amountMinor = minor;
    }
    setError(null);
    try {
      await simulation.mutateAsync(request);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('error.body'));
    }
  };

  return (
    <Screen testID="product-simulator-screen">
      <BackBar onBack={() => router.back()} title={product?.title} />
      {productQuery.isPending ? <LoadingState /> : productQuery.isError || !product ? (
        <ErrorState onRetry={() => void productQuery.refetch()} />
      ) : (
        <>
          <PageIntro body={t('simulation.body')} eyebrow={t('simulation.eyebrow')} title={t('simulation.title')} />
          <View style={styles.builder}>
            <Label>{language === 'sv' ? 'Scenario' : 'Scenario'}</Label>
            <View accessibilityRole="radiogroup" style={styles.options}>
              {allowedKinds.map((option) => (
                <Pressable
                  accessibilityRole="radio"
                  accessibilityState={{ checked: selectedKind === option }}
                  key={option}
                  onPress={() => {
                    setKind(option);
                    simulation.reset();
                  }}
                  style={[styles.option, selectedKind === option && styles.optionActive]}
                  testID={`simulation-kind-${option}`}
                >
                  <Text style={styles.optionText}>{t(`simulation.${option}`)}</Text>
                </Pressable>
              ))}
            </View>
            {selectedKind === 'mortgageRateChange' ? (
              <Field keyboardType="numbers-and-punctuation" label={t('simulation.rate')} onChangeText={setRate} testID="simulation-rate-input" value={rate} />
            ) : selectedKind === 'savingsGoal' ? (
              <Field keyboardType="decimal-pad" label={t('simulation.target')} onChangeText={setTarget} testID="simulation-target-input" value={target} />
            ) : (
              <Field keyboardType="decimal-pad" label={t('simulation.amount')} onChangeText={setAmount} testID="simulation-amount-input" value={amount} />
            )}
            <Label>{t('simulation.horizon')}</Label>
            <View accessibilityRole="radiogroup" style={styles.options}>
              {[12, 36, 60, 120].map((months) => (
                <Pressable
                  accessibilityRole="radio"
                  accessibilityState={{ checked: horizon === months }}
                  key={months}
                  onPress={() => setHorizon(months)}
                  style={[styles.horizon, horizon === months && styles.optionActive]}
                  testID={`simulation-horizon-${months}`}
                >
                  <Text style={styles.optionText}>{t('simulation.months', { count: months })}</Text>
                </Pressable>
              ))}
            </View>
            <Button disabled={isOffline} icon="calculator-outline" loading={simulation.isPending} onPress={() => void run()} testID="simulation-submit" variant="yellow">
              {simulation.isPending ? t('simulation.running') : t('simulation.run')}
            </Button>
            {error ? <BodyText accessibilityRole="alert" style={styles.error}>{error}</BodyText> : null}
          </View>

          {simulation.data ? (
            <View accessibilityLiveRegion="polite" style={styles.result} testID="simulation-result">
              <SectionTitle title={t('simulation.projected')} />
              <View style={styles.comparison}>
                <View style={styles.column}>
                  <Text style={styles.columnTitle}>{t('simulation.baseline')}</Text>
                  <KeyValue label={t('simulation.balance')} value={formatMoney(simulation.data.baseline.balanceMinor, language)} />
                  <KeyValue label={t('simulation.totalInterest')} value={formatMoney(simulation.data.baseline.totalInterestMinor, language)} />
                  {simulation.data.baseline.monthlyPaymentMinor != null ? <KeyValue label={t('simulation.monthlyPayment')} value={formatMoney(simulation.data.baseline.monthlyPaymentMinor, language)} /> : null}
                </View>
                <View style={[styles.column, styles.projected]}>
                  <Text style={styles.columnTitle}>{t('simulation.projected')}</Text>
                  <KeyValue label={t('simulation.balance')} value={formatMoney(simulation.data.projected.balanceMinor, language)} />
                  <KeyValue label={t('simulation.totalInterest')} value={formatMoney(simulation.data.projected.totalInterestMinor, language)} />
                  {simulation.data.projected.monthlyPaymentMinor != null ? <KeyValue label={t('simulation.monthlyPayment')} value={formatMoney(simulation.data.projected.monthlyPaymentMinor, language)} /> : null}
                </View>
              </View>
              <View style={styles.impact}>
                <KeyValue large label={t('simulation.interestSaved')} value={formatMoney(simulation.data.difference.interestSavedMinor, language)} />
                {simulation.data.difference.monthsSaved != null ? <KeyValue large label={t('simulation.monthsSaved')} value={String(simulation.data.difference.monthsSaved)} /> : null}
              </View>
              <View style={styles.assumptions}>
                <Label>{t('simulation.assumptions')}</Label>
                {simulation.data.assumptions.map((assumption) => <BodyText key={assumption} style={styles.assumption}>— {assumption}</BodyText>)}
              </View>
            </View>
          ) : null}
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  builder: { borderBottomColor: colors.ink, borderBottomWidth: 1, borderTopColor: colors.ink, borderTopWidth: 1, gap: spacing.lg, paddingVertical: spacing.xl },
  options: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  option: { borderColor: colors.ink, borderRadius: 999, borderWidth: 1, minHeight: 44, paddingHorizontal: spacing.lg, paddingVertical: 11 },
  horizon: { borderColor: colors.mist, borderRadius: 999, borderWidth: 1, minHeight: 42, paddingHorizontal: spacing.md, paddingVertical: 10 },
  optionActive: { backgroundColor: colors.yellow, borderColor: colors.ink },
  optionText: { color: colors.ink, fontFamily: typography.medium, fontSize: 12 },
  error: { color: colors.danger },
  result: { marginTop: spacing.hero },
  comparison: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xl, paddingTop: spacing.xl },
  column: { flex: 1, minWidth: 250, padding: spacing.xl },
  projected: { backgroundColor: colors.yellowSoft },
  columnTitle: { color: colors.ink, fontFamily: typography.medium, fontSize: 20, letterSpacing: -0.5, marginBottom: spacing.sm },
  impact: { backgroundColor: colors.yellow, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xxl, padding: spacing.xl },
  assumptions: { gap: spacing.sm, marginTop: spacing.xl },
  assumption: { color: colors.muted, fontSize: 13, lineHeight: 20 },
});
