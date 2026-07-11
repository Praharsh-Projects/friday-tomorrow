import { StyleSheet, Text, View } from 'react-native';

import { colors, typography } from '@/src/theme/tokens';

export function Brand({ inverse = false }: { inverse?: boolean }) {
  const textColor = inverse ? colors.paper : colors.ink;
  return (
    <View accessible accessibilityRole="header" accessibilityLabel="friday tomorrow" style={styles.row}>
      <Text style={[styles.friday, { color: textColor }]}>friday</Text>
      <View style={styles.slash} />
      <Text style={[styles.tomorrow, { color: textColor }]}>tomorrow</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  friday: {
    fontFamily: typography.semibold,
    fontSize: 22,
    letterSpacing: -0.8,
  },
  slash: {
    width: 3,
    height: 22,
    backgroundColor: colors.yellow,
    transform: [{ skewX: '-14deg' }],
  },
  tomorrow: {
    fontFamily: typography.regular,
    fontSize: 17,
    letterSpacing: -0.4,
  },
});
