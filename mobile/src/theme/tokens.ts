import { Platform } from 'react-native';

export const colors = {
  ink: '#090909',
  paper: '#FFFFFF',
  canvas: '#F4F4F1',
  mist: '#E5E5DF',
  muted: '#686862',
  yellow: '#F5CB5C',
  yellowSoft: '#FFF2BC',
  danger: '#B42318',
  dangerSoft: '#FEE4E2',
  success: '#176B43',
  successSoft: '#DDF3E7',
  info: '#194B7A',
  infoSoft: '#E2EEF9',
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
  xxxl: 48,
  hero: 72,
} as const;

export const radius = {
  sm: 4,
  md: 8,
  pill: 999,
} as const;

export const typography = {
  regular: 'Manrope_400Regular',
  medium: 'Manrope_500Medium',
  semibold: 'Manrope_600SemiBold',
  mono: Platform.select({ ios: 'Menlo', android: 'monospace', web: 'monospace' }),
} as const;

export const layout = {
  maxWidth: 1180,
  contentWidth: 760,
  navHeight: 72,
  hairline: 1,
} as const;
