import { useRouter } from 'expo-router';

import type { Product } from '@/src/api/types';
import { DataRow, Pill } from '@/src/components/Rows';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatMoney } from '@/src/lib/format';

export function ProductRow({ product }: { product: Product }) {
  const router = useRouter();
  const { language, t } = useI18n();
  return (
    <DataRow
      badge={<Pill tone={product.type === 'savings' ? 'success' : product.type === 'credit' ? 'yellow' : 'info'}>{t(`products.${product.type}`)}</Pill>}
      meta={formatMoney(product.balanceMinor, language, product.currency)}
      onPress={() => router.push({ pathname: '/products/[id]', params: { id: product.id } })}
      subtitle={product.accountNumberMasked}
      testID={`product-row-${product.id}`}
      title={product.title}
    />
  );
}
