import { useRouter } from 'expo-router';

import { useNotices } from '@/src/api/hooks';
import { PageIntro, Screen, TopBar } from '@/src/components/Layout';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { NoticeRow } from '@/src/features/notices/NoticeRow';
import { useI18n } from '@/src/i18n/I18nProvider';

export default function InboxScreen() {
  const router = useRouter();
  const query = useNotices();
  const { t } = useI18n();
  return (
    <Screen onRefresh={() => void query.refetch()} refreshing={query.isRefetching} testID="inbox-screen">
      <TopBar onProfile={() => router.push('/profile')} />
      <PageIntro body={t('inbox.body')} eyebrow={t('inbox.eyebrow')} title={t('inbox.title')} />
      {query.isPending ? <LoadingState /> : query.isError ? <ErrorState onRetry={() => void query.refetch()} /> : !query.data.length ? (
        <EmptyState icon="mail-open-outline" title={t('inbox.empty')} />
      ) : query.data.map((notice) => <NoticeRow key={notice.id} notice={notice} />)}
    </Screen>
  );
}
