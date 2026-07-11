import { useLocalSearchParams, useRouter } from 'expo-router';
import { StyleSheet, Text, useWindowDimensions, View } from 'react-native';

import { useDocuments, useProduct } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { KeyValue, SectionTitle } from '@/src/components/Rows';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { DocumentRow } from '@/src/features/documents/DocumentRow';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate, formatDetailLabel, formatDetailValue, formatMoney, formatRate } from '@/src/lib/format';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function ProductDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const id = Array.isArray(params.id) ? params.id[0] ?? '' : params.id ?? '';
  const router = useRouter();
  const { width } = useWindowDimensions();
  const query = useProduct(id);
  const documents = useDocuments();
  const { language, t } = useI18n();
  const product = query.data;
  const related = documents.data?.filter((document) => product?.relatedDocumentIds.includes(document.id)) ?? [];

  return (
    <Screen onRefresh={() => void Promise.all([query.refetch(), documents.refetch()])} refreshing={query.isRefetching || documents.isRefetching} testID="product-detail-screen">
      <BackBar onBack={() => router.back()} title={product?.title} />
      {query.isPending ? <LoadingState /> : query.isError || !product ? (
        <ErrorState onRetry={() => void query.refetch()} />
      ) : (
        <>
          <PageIntro body={product.description} eyebrow={t(`products.${product.type}`)} title={product.title} />
          <View style={[styles.hero, width >= 700 && styles.heroWide]}>
            <View style={styles.heroMain}>
              <Text style={styles.heroLabel}>{t('products.balance')}</Text>
              <Text adjustsFontSizeToFit numberOfLines={1} style={styles.heroValue}>{formatMoney(product.balanceMinor, language, product.currency)}</Text>
              <Text style={styles.heroAccount}>{product.accountNumberMasked}</Text>
            </View>
            {product.availableCreditMinor != null ? (
              <View style={styles.heroAvailable}>
                <Text style={styles.heroLabel}>{t('products.available')}</Text>
                <Text style={styles.heroAvailableValue}>{formatMoney(product.availableCreditMinor, language, product.currency)}</Text>
              </View>
            ) : null}
          </View>
          <View style={[styles.grid, width >= 700 && styles.gridWide]}>
            <KeyValue label={t('products.account')} value={product.accountNumberMasked} />
            <KeyValue label={t('products.interest')} value={formatRate(product.interestRateBps, language)} />
            <KeyValue label={t('products.status')} value={product.status} />
            {product.creditLimitMinor != null ? <KeyValue label={t('products.limit')} value={formatMoney(product.creditLimitMinor, language)} /> : null}
            {product.nextPaymentMinor != null ? <KeyValue label={t('products.nextPayment')} value={`${formatMoney(product.nextPaymentMinor, language)} · ${formatDate(product.nextPaymentDate, language)}`} /> : null}
            {Object.entries(product.details).map(([label, value]) => (
              <KeyValue key={label} label={formatDetailLabel(label)} value={formatDetailValue(label, value, language)} />
            ))}
          </View>
          <View style={styles.productActions}>
            <Button
              icon="analytics-outline"
              onPress={() => router.push({ pathname: '/products/[id]/simulate', params: { id: product.id } })}
              testID={`product-simulate-${product.id}`}
              variant="yellow"
            >
              {t('simulation.open')}
            </Button>
            {product.type === 'mortgage' ? (
              <Button
                icon="home-outline"
                onPress={() => router.push({ pathname: '/transactions/new', params: { kind: 'mortgageExtraPayment', targetProductId: product.id } })}
                testID={`product-extra-payment-${product.id}`}
                variant="outline"
              >
                {t('transactions.extraPayment')}
              </Button>
            ) : product.type === 'savings' ? (
              <Button
                icon="swap-horizontal"
                onPress={() => router.push({ pathname: '/transactions/new', params: { kind: 'ownProductTransfer', sourceProductId: product.id } })}
                testID={`product-transfer-${product.id}`}
                variant="outline"
              >
                {t('transactions.transfer')}
              </Button>
            ) : null}
          </View>
          <View style={styles.documents}>
            <SectionTitle title={t('products.relatedDocs')} />
            {documents.isPending ? <LoadingState /> : documents.isError ? <ErrorState onRetry={() => void documents.refetch()} /> : related.length ? (
              related.map((document) => <DocumentRow document={document} key={document.id} />)
            ) : <EmptyState title={t('products.noRelatedDocs')} />}
          </View>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  hero: { backgroundColor: colors.ink, gap: spacing.xl, padding: spacing.xxl },
  heroWide: { alignItems: 'flex-end', flexDirection: 'row', justifyContent: 'space-between', padding: 44 },
  heroMain: { flex: 1, gap: spacing.sm },
  heroLabel: { color: '#BFBFB9', fontFamily: typography.medium, fontSize: 12 },
  heroValue: { color: colors.paper, fontFamily: typography.regular, fontSize: 44, letterSpacing: -2, lineHeight: 52 },
  heroAccount: { color: colors.yellow, fontFamily: typography.medium, fontSize: 13 },
  heroAvailable: { gap: spacing.sm },
  heroAvailableValue: { color: colors.yellow, fontFamily: typography.medium, fontSize: 22 },
  grid: { paddingTop: spacing.xl },
  gridWide: { columnGap: spacing.xxl, flexDirection: 'row', flexWrap: 'wrap' },
  productActions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, marginTop: spacing.xl },
  documents: { marginTop: spacing.hero },
});
