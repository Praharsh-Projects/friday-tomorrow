import type { ComponentProps } from 'react';
import { StyleSheet, Text, TextInput, View } from 'react-native';

import { colors, radius, typography } from '@/src/theme/tokens';

interface FieldProps extends ComponentProps<typeof TextInput> {
  label: string;
  error?: string | undefined;
}

export function Field({ label, error, style, ...inputProps }: FieldProps) {
  return (
    <View style={styles.group}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        {...inputProps}
        accessibilityLabel={inputProps.accessibilityLabel ?? label}
        placeholderTextColor={colors.muted}
        style={[styles.input, inputProps.multiline && styles.multiline, error && styles.inputError, style]}
      />
      {error ? (
        <Text accessibilityRole="alert" style={styles.error}>
          {error}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  group: { gap: 8 },
  label: { color: colors.ink, fontFamily: typography.semibold, fontSize: 13 },
  input: {
    backgroundColor: colors.paper,
    borderColor: colors.ink,
    borderRadius: radius.sm,
    borderWidth: 1,
    color: colors.ink,
    fontFamily: typography.regular,
    fontSize: 16,
    minHeight: 52,
    paddingHorizontal: 15,
    paddingVertical: 13,
  },
  multiline: { minHeight: 128, textAlignVertical: 'top' },
  inputError: { borderColor: colors.danger },
  error: { color: colors.danger, fontFamily: typography.medium, fontSize: 12, lineHeight: 18 },
});
