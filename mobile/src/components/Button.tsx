import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps, ReactNode } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { isHovered } from '@/src/lib/pressableState';
import { colors, radius, typography } from '@/src/theme/tokens';

type IconName = ComponentProps<typeof Ionicons>['name'];

interface ButtonProps {
  children: ReactNode;
  onPress: () => void;
  variant?: 'primary' | 'yellow' | 'outline' | 'quiet' | 'danger';
  icon?: IconName;
  disabled?: boolean;
  loading?: boolean;
  testID?: string;
  accessibilityLabel?: string;
  fullWidth?: boolean;
}

export function Button({
  children,
  onPress,
  variant = 'primary',
  icon,
  disabled = false,
  loading = false,
  testID,
  accessibilityLabel,
  fullWidth = false,
}: ButtonProps) {
  const isDisabled = disabled || loading;
  const isDark = variant === 'primary' || variant === 'danger';
  const foreground = isDark ? colors.paper : colors.ink;

  return (
    <Pressable
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="button"
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      disabled={isDisabled}
      onPress={onPress}
      testID={testID}
      style={(state) => [
        styles.base,
        styles[variant],
        fullWidth && styles.fullWidth,
        (state.pressed || isHovered(state)) && !isDisabled && styles.pressed,
        isDisabled && styles.disabled,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={foreground} size="small" />
      ) : (
        <View style={styles.content}>
          <Text style={[styles.text, { color: foreground }]}>{children}</Text>
          {icon ? <Ionicons color={foreground} name={icon} size={17} /> : null}
        </View>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    alignItems: 'center',
    alignSelf: 'flex-start',
    borderRadius: radius.pill,
    borderWidth: 1,
    justifyContent: 'center',
    minHeight: 48,
    minWidth: 48,
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  primary: { backgroundColor: colors.ink, borderColor: colors.ink },
  yellow: { backgroundColor: colors.yellow, borderColor: colors.yellow },
  outline: { backgroundColor: 'transparent', borderColor: colors.ink },
  quiet: { backgroundColor: colors.paper, borderColor: colors.mist },
  danger: { backgroundColor: colors.danger, borderColor: colors.danger },
  fullWidth: { alignSelf: 'stretch' },
  pressed: { opacity: 0.72, transform: [{ scale: 0.985 }] },
  disabled: { opacity: 0.42 },
  content: { alignItems: 'center', flexDirection: 'row', gap: 9 },
  text: { fontFamily: typography.semibold, fontSize: 14, lineHeight: 20 },
});
