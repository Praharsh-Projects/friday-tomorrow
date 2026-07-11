import { useRouter } from 'expo-router';

import type { Notice } from '@/src/api/types';
import { DataRow, Pill } from '@/src/components/Rows';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate } from '@/src/lib/format';

export function NoticeRow({ notice }: { notice: Notice }) {
  const router = useRouter();
  const { language, t } = useI18n();
  const label = notice.kind === 'action_required' ? t('inbox.action') : notice.kind === 'important' ? t('inbox.important') : !notice.readAt ? t('inbox.unread') : '';
  return (
    <DataRow
      badge={label ? <Pill tone={notice.kind === 'action_required' ? 'yellow' : 'neutral'}>{label}</Pill> : undefined}
      meta={formatDate(notice.publishedAt, language)}
      onPress={() => router.push({ pathname: '/notices/[id]', params: { id: notice.id } })}
      subtitle={notice.body.replace(/\s+/g, ' ').slice(0, 90)}
      testID={`notice-row-${notice.id}`}
      title={notice.title}
    />
  );
}
