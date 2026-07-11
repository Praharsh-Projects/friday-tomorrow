import { zodResolver } from '@hookform/resolvers/zod';
import { StatusBar } from 'expo-status-bar';
import { Controller, useForm } from 'react-hook-form';
import { useState } from 'react';
import { Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useAuth } from '@/src/auth/AuthProvider';
import { ApiError } from '@/src/api/http';
import { Brand } from '@/src/components/Brand';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { FlipWord } from '@/src/components/FlipWord';
import { BodyText, Eyebrow } from '@/src/components/Typography';
import { loginSchema, type LoginForm } from '@/src/features/auth/validation';
import { useI18n } from '@/src/i18n/I18nProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function LoginScreen() {
  const { width } = useWindowDimensions();
  const wide = width >= 860;
  const { login } = useAuth();
  const { language, setLanguage, t } = useI18n();
  const [heroFailed, setHeroFailed] = useState(false);
  const {
    control,
    handleSubmit,
    setError,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', pin: '' },
  });

  const submit = handleSubmit(async ({ email, pin }) => {
    try {
      await login(email, pin);
    } catch (error) {
      const message = error instanceof ApiError ? error.message : t('auth.failed');
      setError('root', { message });
    }
  });

  const fillDemo = () => {
    setValue('email', 'demo@tomorrow.se', { shouldValidate: true });
    setValue('pin', '1978', { shouldValidate: true });
  };

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar style="light" />
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.flex}>
        <ScrollView contentContainerStyle={[styles.page, wide && styles.pageWide]} keyboardShouldPersistTaps="handled">
          <View style={[styles.story, !wide && styles.storyCompact]}>
            <View style={styles.heroFallback}>
              <View style={styles.fallbackOrbit} />
              <View style={styles.fallbackLine} />
              <Text style={styles.fallbackWord}>TMRW</Text>
            </View>
            {!heroFailed ? (
              <Image
                accessibilityIgnoresInvertColors
                accessible
                accessibilityLabel="A monochrome portrait representing a human-centered digital future"
                onError={() => setHeroFailed(true)}
                resizeMode="cover"
                source={require('../../assets/images/tomorrow-hero.png')}
                style={StyleSheet.absoluteFill}
              />
            ) : null}
            <View style={styles.storyShade} />
            <View style={styles.storyHeader}>
              <Brand inverse />
            </View>
            <View style={styles.storyCopy}>
              <Eyebrow style={styles.storyEyebrow}>{t('auth.eyebrow')}</Eyebrow>
              <Text style={[styles.storyTitle, !wide && styles.storyTitleCompact]}>{t('auth.title')}</Text>
              <FlipWord words={[t('auth.flip.clarity'), t('auth.flip.control'), t('auth.flip.tomorrow')]} />
            </View>
          </View>

          <View style={[styles.formPanel, wide && styles.formPanelWide]}>
            <View style={styles.languageRow}>
              {(['sv', 'en'] as const).map((code) => (
                <Pressable
                  accessibilityRole="button"
                  accessibilityState={{ selected: language === code }}
                  key={code}
                  onPress={() => void setLanguage(code)}
                  style={[styles.languageButton, language === code && styles.languageActive]}
                  testID={`login-language-${code}`}
                >
                  <Text style={styles.languageText}>{code.toUpperCase()}</Text>
                </Pressable>
              ))}
            </View>
            <View style={styles.formHeader}>
              <Text style={styles.formTitle}>{language === 'sv' ? 'Välkommen.' : 'Welcome.'}</Text>
              <BodyText style={styles.muted}>{t('auth.body')}</BodyText>
            </View>
            <View style={styles.fields}>
              <Controller
                control={control}
                name="email"
                render={({ field: { onBlur, onChange, value } }) => (
                  <Field
                    autoCapitalize="none"
                    autoComplete="email"
                    error={errors.email ? t('auth.emailError') : undefined}
                    keyboardType="email-address"
                    label={t('auth.email')}
                    onBlur={onBlur}
                    onChangeText={onChange}
                    placeholder={t('auth.emailPlaceholder')}
                    returnKeyType="next"
                    testID="auth-email-input"
                    value={value}
                  />
                )}
              />
              <Controller
                control={control}
                name="pin"
                render={({ field: { onBlur, onChange, value } }) => (
                  <Field
                    error={errors.pin ? t('auth.pinError') : undefined}
                    keyboardType="number-pad"
                    label={t('auth.pin')}
                    maxLength={4}
                    onBlur={onBlur}
                    onChangeText={onChange}
                    placeholder={t('auth.pinPlaceholder')}
                    returnKeyType="done"
                    secureTextEntry
                    testID="auth-pin-input"
                    value={value}
                  />
                )}
              />
              {errors.root?.message ? <Text accessibilityRole="alert" style={styles.formError}>{errors.root.message}</Text> : null}
            </View>
            <Button
              accessibilityLabel={t('auth.logIn')}
              fullWidth
              icon="arrow-forward"
              loading={isSubmitting}
              onPress={() => void submit()}
              testID="auth-submit"
              variant="yellow"
            >
              {isSubmitting ? t('auth.loggingIn') : t('auth.logIn')}
            </Button>
            <Pressable accessibilityRole="button" onPress={fillDemo} style={styles.demo} testID="auth-fill-demo">
              <View>
                <Text style={styles.demoTitle}>{t('auth.demo')}</Text>
                <Text style={styles.demoDetails}>{t('auth.demoDetails')}</Text>
              </View>
              <Text style={styles.demoArrow}>↗</Text>
            </Pressable>
            <BodyText style={styles.security}>⌁  {t('auth.security')}</BodyText>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safe: { backgroundColor: colors.ink, flex: 1 },
  page: { backgroundColor: colors.paper, flexGrow: 1 },
  pageWide: { flexDirection: 'row', minHeight: 720 },
  story: { backgroundColor: colors.ink, minHeight: 720, overflow: 'hidden', padding: 42, width: '55%' },
  storyCompact: { minHeight: 470, padding: 24, width: '100%' },
  storyShade: { bottom: 0, left: 0, position: 'absolute', right: 0, top: 0, backgroundColor: 'rgba(0,0,0,0.25)' },
  heroFallback: { bottom: 0, left: 0, position: 'absolute', right: 0, top: 0, backgroundColor: colors.ink, overflow: 'hidden' },
  fallbackOrbit: { borderColor: '#3D3D3A', borderRadius: 999, borderWidth: 1, height: 440, position: 'absolute', right: -130, top: 80, width: 440 },
  fallbackLine: { backgroundColor: colors.yellow, height: 2, position: 'absolute', right: 30, top: '44%', transform: [{ rotate: '-17deg' }], width: 300 },
  fallbackWord: { bottom: 30, color: '#262624', fontFamily: typography.semibold, fontSize: 90, letterSpacing: -8, position: 'absolute', right: -12 },
  storyHeader: { alignItems: 'flex-start', gap: spacing.lg, zIndex: 1 },
  storyCopy: { marginTop: 'auto', zIndex: 1 },
  storyEyebrow: { color: '#CFCFC9', marginBottom: spacing.md },
  storyTitle: { color: colors.paper, fontFamily: typography.regular, fontSize: 52, letterSpacing: -2.8, lineHeight: 56 },
  storyTitleCompact: { fontSize: 44, lineHeight: 48 },
  formPanel: { backgroundColor: colors.paper, gap: spacing.xl, padding: 24 },
  formPanelWide: { justifyContent: 'center', paddingHorizontal: 64, paddingVertical: 48, width: '45%' },
  languageRow: { alignSelf: 'flex-end', borderColor: colors.ink, borderRadius: 999, borderWidth: 1, flexDirection: 'row', padding: 2 },
  languageButton: { borderRadius: 999, paddingHorizontal: 11, paddingVertical: 6 },
  languageActive: { backgroundColor: colors.yellow },
  languageText: { color: colors.ink, fontFamily: typography.semibold, fontSize: 10, letterSpacing: 0.8 },
  formHeader: { gap: spacing.sm },
  formTitle: { color: colors.ink, fontFamily: typography.regular, fontSize: 38, letterSpacing: -1.6, lineHeight: 44 },
  muted: { color: colors.muted },
  fields: { gap: spacing.lg },
  formError: { color: colors.danger, fontFamily: typography.medium, fontSize: 13, lineHeight: 19 },
  demo: { alignItems: 'center', borderBottomColor: colors.mist, borderBottomWidth: 1, borderTopColor: colors.mist, borderTopWidth: 1, flexDirection: 'row', justifyContent: 'space-between', paddingVertical: spacing.lg },
  demoTitle: { color: colors.ink, fontFamily: typography.semibold, fontSize: 13 },
  demoDetails: { color: colors.muted, fontFamily: typography.regular, fontSize: 12, marginTop: 3 },
  demoArrow: { color: colors.ink, fontFamily: typography.regular, fontSize: 22 },
  security: { color: colors.muted, fontSize: 11, lineHeight: 17, textAlign: 'center' },
});
