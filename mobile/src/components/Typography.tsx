import type { ComponentProps } from 'react';
import { StyleSheet, Text } from 'react-native';

import { colors, typography } from '@/src/theme/tokens';

type TextProps = ComponentProps<typeof Text>;

export function BodyText({ style, ...props }: TextProps) {
  return <Text {...props} style={[styles.body, style]} />;
}

export function Eyebrow({ style, ...props }: TextProps) {
  return <Text {...props} style={[styles.eyebrow, style]} />;
}

export function Display({ style, ...props }: TextProps) {
  return <Text {...props} style={[styles.display, style]} />;
}

export function Heading({ style, ...props }: TextProps) {
  return <Text {...props} style={[styles.heading, style]} />;
}

export function Label({ style, ...props }: TextProps) {
  return <Text {...props} style={[styles.label, style]} />;
}

const styles = StyleSheet.create({
  body: {
    color: colors.ink,
    fontFamily: typography.regular,
    fontSize: 16,
    lineHeight: 25,
  },
  eyebrow: {
    color: colors.muted,
    fontFamily: typography.semibold,
    fontSize: 11,
    letterSpacing: 1.5,
    lineHeight: 16,
    textTransform: 'uppercase',
  },
  display: {
    color: colors.ink,
    fontFamily: typography.regular,
    fontSize: 46,
    letterSpacing: -2.2,
    lineHeight: 50,
  },
  heading: {
    color: colors.ink,
    fontFamily: typography.medium,
    fontSize: 24,
    letterSpacing: -0.7,
    lineHeight: 31,
  },
  label: {
    color: colors.ink,
    fontFamily: typography.semibold,
    fontSize: 13,
    lineHeight: 18,
  },
});
