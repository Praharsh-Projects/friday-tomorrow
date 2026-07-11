import { useRouter } from 'expo-router';

import { useProducts } from '@/src/api/hooks';
import { PageIntro, Screen, TopBar } from '@/src/components/Layout';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { ProductRow } from '@/src/features/products/ProductRow';
import { useI18n } from '@/src/i18n/I18nProvider';

export default function ProductsScreen() {
  const router = useRouter();
  const query = useProducts();
  const { t } = useI18n();
  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="products-screen">
      <TopBar onProfile={() => router.push('/profile')} />
      <PageIntro body={t('products.body')} eyebrow={t('products.eyebrow')} title={t('products.title')} />
      {query.isPending ? <LoadingState /> : query.isError ? <ErrorState onRetry={() => void query.refetch()} /> : !query.data.length ? (
        <EmptyState icon="wallet-outline" title={t('products.empty')} />
      ) : query.data.map((product) => <ProductRow key={product.id} product={product} />)}
    </Screen>
  );
}
