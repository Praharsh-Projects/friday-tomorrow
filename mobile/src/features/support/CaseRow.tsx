import { useRouter } from 'expo-router';

import type { SupportCase } from '@/src/api/types';
import { DataRow, Pill } from '@/src/components/Rows';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatDate } from '@/src/lib/format';

export function CaseRow({ supportCase }: { supportCase: SupportCase }) {
  const router = useRouter();
  const { language, t } = useI18n();
  return (
    <DataRow
      badge={<Pill tone={supportCase.status === 'resolved' ? 'success' : supportCase.status === 'waiting_for_customer' ? 'yellow' : 'info'}>{t(`case.${supportCase.status}`)}</Pill>}
      meta={formatDate(supportCase.updatedAt, language)}
      onPress={() => router.push({ pathname: '/cases/[id]', params: { id: supportCase.id } })}
      subtitle={`${supportCase.caseNumber} · ${supportCase.categoryLabel}`}
      testID={`case-row-${supportCase.id}`}
      title={supportCase.subject}
    />
  );
}
