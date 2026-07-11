import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps, ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { isHovered } from '@/src/lib/pressableState';
import { colors, spacing, typography } from '@/src/theme/tokens';

import { BodyText, Label } from './Typography';

export function SectionTitle({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <View style={styles.sectionTitle}>
      <Text style={styles.sectionTitleText}>{title}</Text>
      {action}
    </View>
  );
}

export function DataRow({
  title,
  subtitle,
  meta,
  badge,
  icon = 'arrow-forward',
  onPress,
  testID,
  accessibilityLabel,
}: {
  title: string;
  subtitle?: string;
  meta?: string;
  badge?: ReactNode;
  icon?: ComponentProps<typeof Ionicons>['name'];
  onPress: () => void;
  testID?: string;
  accessibilityLabel?: string;
}) {
  return (
    <Pressable
      accessibilityLabel={accessibilityLabel ?? [title, subtitle, meta].filter(Boolean).join(', ')}
      accessibilityRole="button"
      onPress={onPress}
      testID={testID}
      style={(state) => [styles.row, (state.pressed || isHovered(state)) && styles.rowPressed]}
    >
      <View style={styles.rowCopy}>
        <View style={styles.rowTitleLine}>
          <Label style={styles.rowTitle}>{title}</Label>
          {badge}
        </View>
        {subtitle ? <BodyText style={styles.subtitle}>{subtitle}</BodyText> : null}
      </View>
      {meta ? <Text style={styles.meta}>{meta}</Text> : null}
      <Ionicons color={colors.ink} name={icon} size={18} />
    </Pressable>
  );
}

export function Pill({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'yellow' | 'success' | 'info' }) {
  return (
    <View style={[styles.pill, tone === 'yellow' && styles.yellow, tone === 'success' && styles.success, tone === 'info' && styles.info]}>
      <Text style={styles.pillText}>{children}</Text>
    </View>
  );
}

export function KeyValue({ label, value, large = false }: { label: string; value: string; large?: boolean }) {
  return (
    <View style={styles.keyValue}>
      <Text style={styles.key}>{label}</Text>
      <Text style={[styles.value, large && styles.valueLarge]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  sectionTitle: {
    alignItems: 'center',
    borderBottomColor: colors.ink,
    borderBottomWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingBottom: spacing.md,
  },
  sectionTitleText: { color: colors.ink, fontFamily: typography.medium, fontSize: 22, letterSpacing: -0.5 },
  row: {
    alignItems: 'center',
    borderBottomColor: colors.mist,
    borderBottomWidth: 1,
    flexDirection: 'row',
    gap: spacing.lg,
    minHeight: 84,
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.lg,
  },
  rowPressed: { backgroundColor: colors.canvas, paddingHorizontal: spacing.md },
  rowCopy: { flex: 1, gap: 4 },
  rowTitleLine: { alignItems: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  rowTitle: { fontSize: 15 },
  subtitle: { color: colors.muted, fontSize: 13, lineHeight: 19 },
  meta: { color: colors.ink, fontFamily: typography.medium, fontSize: 14, textAlign: 'right' },
  pill: { alignSelf: 'flex-start', backgroundColor: colors.canvas, borderRadius: 999, paddingHorizontal: 9, paddingVertical: 4 },
  yellow: { backgroundColor: colors.yellowSoft },
  success: { backgroundColor: colors.successSoft },
  info: { backgroundColor: colors.infoSoft },
  pillText: { color: colors.ink, fontFamily: typography.semibold, fontSize: 9, letterSpacing: 0.5, textTransform: 'uppercase' },
  keyValue: { borderTopColor: colors.mist, borderTopWidth: 1, gap: 7, paddingVertical: spacing.lg },
  key: { color: colors.muted, fontFamily: typography.medium, fontSize: 12 },
  value: { color: colors.ink, fontFamily: typography.medium, fontSize: 16 },
  valueLarge: { fontFamily: typography.regular, fontSize: 30, letterSpacing: -1 },
});
