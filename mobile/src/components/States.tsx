import { Ionicons } from '@expo/vector-icons';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { useI18n } from '@/src/i18n/I18nProvider';
import { colors, spacing } from '@/src/theme/tokens';

import { Button } from './Button';
import { BodyText, Heading } from './Typography';

export function LoadingState({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <View accessibilityLabel={label ?? t('common.loading')} accessibilityRole="progressbar" style={styles.center}>
      <ActivityIndicator color={colors.ink} size="small" />
      <BodyText style={styles.muted}>{label ?? t('common.loading')}…</BodyText>
    </View>
  );
}

export function ErrorState({ onRetry, title, body }: { onRetry: () => void; title?: string; body?: string }) {
  const { t } = useI18n();
  return (
    <View accessibilityRole="alert" style={styles.center}>
      <Ionicons color={colors.ink} name="alert-circle-outline" size={28} />
      <Heading>{title ?? t('error.title')}</Heading>
      <BodyText style={[styles.muted, styles.copy]}>{body ?? t('error.body')}</BodyText>
      <Button onPress={onRetry} variant="outline">{t('common.retry')}</Button>
    </View>
  );
}

export function EmptyState({ title, body, icon = 'checkmark-circle-outline' }: { title: string; body?: string; icon?: React.ComponentProps<typeof Ionicons>['name'] }) {
  return (
    <View style={styles.empty}>
      <Ionicons color={colors.muted} name={icon} size={25} />
      <Heading style={{ fontSize: 19 }}>{title}</Heading>
      {body ? <BodyText style={styles.muted}>{body}</BodyText> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  center: { alignItems: 'center', gap: spacing.md, justifyContent: 'center', minHeight: 260, padding: spacing.xl },
  muted: { color: colors.muted },
  copy: { maxWidth: 420, textAlign: 'center' },
  empty: { alignItems: 'flex-start', gap: spacing.sm, paddingVertical: spacing.xxxl },
});
