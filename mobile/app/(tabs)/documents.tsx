import { useRouter } from 'expo-router';

import { useDocuments } from '@/src/api/hooks';
import { PageIntro, Screen, TopBar } from '@/src/components/Layout';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { DocumentRow } from '@/src/features/documents/DocumentRow';
import { useI18n } from '@/src/i18n/I18nProvider';

export default function DocumentsScreen() {
  const router = useRouter();
  const query = useDocuments();
  const { t } = useI18n();
  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="documents-screen">
      <TopBar onProfile={() => router.push('/profile')} />
      <PageIntro body={t('documents.body')} eyebrow={t('documents.eyebrow')} title={t('documents.title')} />
      {query.isPending ? <LoadingState /> : query.isError ? <ErrorState onRetry={() => void query.refetch()} /> : !query.data.length ? (
        <EmptyState icon="document-text-outline" title={t('documents.empty')} />
      ) : query.data.map((document) => <DocumentRow document={document} key={document.id} />)}
    </Screen>
  );
}
