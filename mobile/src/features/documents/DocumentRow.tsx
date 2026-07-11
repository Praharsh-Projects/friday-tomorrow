import { useRouter } from 'expo-router';

import type { CustomerDocument } from '@/src/api/types';
import { DataRow, Pill } from '@/src/components/Rows';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate } from '@/src/lib/format';

export function DocumentRow({ document }: { document: CustomerDocument }) {
  const router = useRouter();
  const { language, t } = useI18n();
  const pending = document.requiresAcknowledgement && !document.acknowledgedAt;
  return (
    <DataRow
      badge={pending ? <Pill tone="yellow">{t('documents.review')}</Pill> : !document.viewedAt ? <Pill>{t('documents.new')}</Pill> : undefined}
      meta={formatDate(document.publishedAt, language)}
      onPress={() => router.push({ pathname: '/documents/[id]', params: { id: document.id } })}
      subtitle={document.category}
      testID={`document-row-${document.id}`}
      title={document.title}
    />
  );
}
