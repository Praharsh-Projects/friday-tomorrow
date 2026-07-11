import { useEffect, useState } from 'react';
import { AccessibilityInfo, Animated, StyleSheet, Text } from 'react-native';

import { typography } from '@/src/theme/tokens';

export function FlipWord({ words }: { words: string[] }) {
  const [index, setIndex] = useState(0);
  const [reduceMotion, setReduceMotion] = useState(false);
  const [motion] = useState(() => new Animated.Value(1));

  useEffect(() => {
    void AccessibilityInfo.isReduceMotionEnabled().then(setReduceMotion);
    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduceMotion);
    return () => subscription.remove();
  }, []);

  useEffect(() => {
    if (reduceMotion || words.length < 2) return;
    let timeout: ReturnType<typeof setTimeout>;
    const loop = () => {
      timeout = setTimeout(() => {
        Animated.sequence([
          Animated.timing(motion, { toValue: 0, duration: 220, useNativeDriver: true }),
          Animated.timing(motion, { toValue: 1, duration: 320, useNativeDriver: true }),
        ]).start(({ finished }) => {
          if (finished) loop();
        });
        setIndex((current) => (current + 1) % words.length);
      }, 2200);
    };
    loop();
    return () => clearTimeout(timeout);
  }, [motion, reduceMotion, words.length]);

  return (
    <Animated.View
      style={{
        opacity: motion,
        transform: [
          {
            translateY: motion.interpolate({ inputRange: [0, 1], outputRange: [12, 0] }),
          },
        ],
      }}
    >
      <Text accessibilityLiveRegion="polite" style={styles.word}>{words[index]}</Text>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  word: { color: '#F5CB5C', fontFamily: typography.regular, fontSize: 52, letterSpacing: -2.8, lineHeight: 56 },
});
