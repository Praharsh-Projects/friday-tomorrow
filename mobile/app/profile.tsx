import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Switch, Text, View } from 'react-native';

import { useLabOverview, useMe, useUpdatePreferences } from '@/src/api/hooks';
import type { Language, Preferences } from '@/src/api/types';
import { useAuth } from '@/src/auth/AuthProvider';
import { Brand } from '@/src/components/Brand';
import { Button } from '@/src/components/Button';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { DataRow, KeyValue, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText, Label } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function ProfileScreen() {
  const router = useRouter();
  const auth = useAuth();
  const me = useMe();
  const update = useUpdatePreferences();
  const lab = useLabOverview();
  const { isOffline } = useConnectivity();
  const { language, setLanguage, t } = useI18n();
  const [savingKey, setSavingKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const user = me.data ?? auth.user;

  const persist = async (patch: Partial<Preferences>, key: string, after?: () => Promise<void>) => {
    setSavingKey(key);
    setError(null);
    try {
      const preferences = await update.mutateAsync(patch);
      auth.setUser({ ...user!, preferences });
      if (after) await after();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('error.body'));
    } finally {
      setSavingKey(null);
    }
  };

  const changeLanguage = (next: Language) =>
    persist({ language: next }, 'language', async () => setLanguage(next));

  return (
    <Screen background="canvas" onRefresh={() => void me.refetch()} refreshing={me.isRefetching} testID="profile-screen">
      <BackBar onBack={() => router.back()} />
      <Brand />
      <View style={styles.introGap}>
        <PageIntro eyebrow={t('profile.eyebrow')} title={t('profile.title')} />
      </View>
      {me.isPending && !user ? <LoadingState /> : me.isError && !user ? <ErrorState onRetry={() => void me.refetch()} /> : user ? (
        <>
          <View style={styles.section}>
            <SectionTitle title={t('profile.customer')} />
            <View style={styles.dataGrid}>
              <KeyValue label={language === 'sv' ? 'Namn' : 'Name'} value={`${user.firstName} ${user.lastName}`} />
              <KeyValue label={t('auth.email')} value={user.email} />
              <KeyValue label={language === 'sv' ? 'Personnummer' : 'Personal identity number'} value={user.personalNumberMasked} />
              <KeyValue label={language === 'sv' ? 'Telefon' : 'Phone'} value={user.phoneMasked} />
            </View>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('profile.language')} />
            <View accessibilityRole="radiogroup" style={styles.languageOptions}>
              <LanguageButton active={language === 'sv'} disabled={isOffline || savingKey === 'language'} label={t('profile.swedish')} onPress={() => void changeLanguage('sv')} testID="settings-language-sv" />
              <LanguageButton active={language === 'en'} disabled={isOffline || savingKey === 'language'} label={t('profile.english')} onPress={() => void changeLanguage('en')} testID="settings-language-en" />
            </View>
          </View>

          <View style={styles.section}>
            <SectionTitle title={t('profile.notifications')} />
            <PreferenceRow
              disabled={isOffline || Boolean(savingKey)}
              label={t('profile.email')}
              onValueChange={(value) => void persist({ emailNotifications: value }, 'email')}
              testID="settings-email-notifications"
              value={user.preferences.emailNotifications}
            />
            <PreferenceRow
              disabled={isOffline || Boolean(savingKey)}
              label={t('profile.push')}
              onValueChange={(value) => void persist({ pushNotifications: value }, 'push')}
              testID="settings-push-notifications"
              value={user.preferences.pushNotifications}
            />
          </View>

          <View style={styles.section}>
            <SectionTitle title={language === 'sv' ? 'Självservice och säkerhet' : 'Self-service & security'} />
            <DataRow onPress={() => router.push('/security')} subtitle={t('profile.securityBody')} testID="profile-security-link" title={t('profile.security')} />
            <DataRow onPress={() => router.push('/transactions')} subtitle={t('profile.transactionsBody')} testID="profile-transactions-link" title={t('profile.transactions')} />
            {lab.data?.entitled ? <DataRow onPress={() => router.push('/lab')} subtitle={t('profile.labBody')} testID="profile-lab-link" title={t('profile.lab')} /> : null}
          </View>

          {error ? <BodyText accessibilityRole="alert" style={styles.error}>{error}</BodyText> : null}
          <View style={styles.logout}>
            <Button icon="log-out-outline" onPress={() => void auth.logout()} testID="logout-button" variant="outline">{t('profile.signOut')}</Button>
          </View>
        </>
      ) : null}
    </Screen>
  );
}

function LanguageButton({ active, disabled, label, onPress, testID }: { active: boolean; disabled: boolean; label: string; onPress: () => void; testID: string }) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityState={{ checked: active, disabled }}
      disabled={disabled}
      onPress={onPress}
      style={[styles.languageButton, active && styles.languageActive, disabled && { opacity: 0.5 }]}
      testID={testID}
    >
      <Text style={styles.languageLabel}>{label}</Text>
      <View style={[styles.radio, active && styles.radioActive]} />
    </Pressable>
  );
}

function PreferenceRow({ disabled, label, onValueChange, testID, value }: { disabled: boolean; label: string; onValueChange: (value: boolean) => void; testID: string; value: boolean }) {
  return (
    <View style={styles.preference}>
      <Label>{label}</Label>
      <Switch
        accessibilityLabel={label}
        disabled={disabled}
        ios_backgroundColor={colors.mist}
        onValueChange={onValueChange}
        testID={testID}
        thumbColor={colors.paper}
        trackColor={{ false: colors.mist, true: colors.ink }}
        value={value}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  introGap: { marginTop: spacing.xxxl },
  section: { marginTop: spacing.xxxl },
  dataGrid: { gap: 0 },
  languageOptions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md, paddingTop: spacing.xl },
  languageButton: { alignItems: 'center', backgroundColor: colors.paper, borderColor: colors.mist, borderWidth: 1, flexDirection: 'row', gap: spacing.xl, justifyContent: 'space-between', minHeight: 62, minWidth: 210, paddingHorizontal: spacing.lg },
  languageActive: { borderColor: colors.ink },
  languageLabel: { color: colors.ink, fontFamily: typography.medium, fontSize: 14 },
  radio: { borderColor: colors.ink, borderRadius: 99, borderWidth: 1, height: 16, width: 16 },
  radioActive: { backgroundColor: colors.yellow, borderWidth: 4 },
  preference: { alignItems: 'center', backgroundColor: colors.paper, borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', justifyContent: 'space-between', minHeight: 68, paddingHorizontal: spacing.md },
  logout: { borderTopColor: colors.ink, borderTopWidth: 1, marginTop: spacing.hero, paddingTop: spacing.xl },
  error: { color: colors.danger, marginTop: spacing.lg },
});
