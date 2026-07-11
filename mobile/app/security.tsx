import * as LocalAuthentication from 'expo-local-authentication';
import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Platform, StyleSheet, Text, View } from 'react-native';

import { useRevokeSession, useSecurityEvents, useSecuritySessions, useStepUp } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { BackBar, PageIntro, Screen } from '@/src/components/Layout';
import { Pill, SectionTitle } from '@/src/components/Rows';
import { ErrorState, LoadingState } from '@/src/components/States';
import { BodyText } from '@/src/components/Typography';
import { useI18n } from '@/src/i18n/I18nProvider';
import { formatTime } from '@/src/lib/format';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

type LockState = 'checking' | 'locked' | 'unlocked' | 'unavailable';

export default function SecurityScreen() {
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { language, t } = useI18n();
  const [lock, setLock] = useState<LockState>('checking');
  const canLoad = lock === 'unlocked' || lock === 'unavailable';
  const sessions = useSecuritySessions(canLoad);
  const events = useSecurityEvents(canLoad);
  const stepUp = useStepUp();
  const revoke = useRevokeSession();
  const [selectedSession, setSelectedSession] = useState<string | null>(null);
  const [pin, setPin] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      if (Platform.OS === 'web') {
        if (active) setLock('unavailable');
        return;
      }
      try {
        const [hardware, enrolled] = await Promise.all([
          LocalAuthentication.hasHardwareAsync(),
          LocalAuthentication.isEnrolledAsync(),
        ]);
        if (active) setLock(hardware && enrolled ? 'locked' : 'unavailable');
      } catch {
        if (active) setLock('unavailable');
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const unlock = async () => {
    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: t('security.unlock'),
      cancelLabel: t('common.cancel'),
      disableDeviceFallback: false,
    });
    if (result.success) setLock('unlocked');
  };

  const confirmRevoke = async () => {
    if (!selectedSession || !/^\d{4}$/.test(pin)) return;
    setError(null);
    try {
      const grant = await stepUp.mutateAsync({
        pin,
        purpose: 'sessionRevocation',
        resourceId: selectedSession,
      });
      await revoke.mutateAsync({ id: selectedSession, stepUpToken: grant.stepUpToken });
      setSelectedSession(null);
      setPin('');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : t('error.body'));
    }
  };

  return (
    <Screen
      background="canvas"
      onRefresh={canLoad ? () => void Promise.all([sessions.refetch(), events.refetch()]) : undefined}
      refreshing={sessions.isRefetching || events.isRefetching}
      testID="security-screen"
    >
      <BackBar onBack={() => router.back()} />
      <PageIntro body={t('security.body')} eyebrow={t('security.eyebrow')} title={t('security.title')} />
      {lock === 'checking' ? <LoadingState /> : lock === 'locked' ? (
        <View style={styles.locked}>
          <View style={styles.lockIcon}><Text style={styles.lockGlyph}>⌁</Text></View>
          <BodyText style={styles.lockBody}>{t('security.unlockBody')}</BodyText>
          <Button icon="finger-print" onPress={() => void unlock()} testID="security-unlock" variant="yellow">{t('security.unlock')}</Button>
        </View>
      ) : (
        <>
          {lock === 'unavailable' ? <View style={styles.localNote}><BodyText style={styles.localNoteText}>{t('security.localUnavailable')}</BodyText></View> : null}
          <View style={styles.section}>
            <SectionTitle title={t('security.sessions')} />
            {sessions.isPending ? <LoadingState /> : sessions.isError ? <ErrorState onRetry={() => void sessions.refetch()} /> : sessions.data.map((session) => (
              <View key={session.id} style={styles.session} testID={`security-session-${session.id}`}>
                <View style={styles.sessionCopy}>
                  <View style={styles.sessionTitleLine}>
                    <Text style={styles.sessionTitle}>{session.deviceName}</Text>
                    {session.current ? <Pill tone="yellow">{t('security.current')}</Pill> : null}
                    {session.revoked ? <Pill>{t('security.revoked')}</Pill> : null}
                  </View>
                  <Text style={styles.sessionMeta}>{session.lastUsedAt ? formatTime(session.lastUsedAt, language) : formatTime(session.createdAt, language)} · {t('security.expires', { date: formatTime(session.expiresAt, language) })}</Text>
                </View>
                {!session.current && !session.revoked ? (
                  <Button disabled={isOffline} onPress={() => setSelectedSession(session.id)} testID={`security-revoke-${session.id}`} variant="outline">{t('security.revoke')}</Button>
                ) : null}
              </View>
            ))}
          </View>

          {selectedSession ? (
            <View style={styles.stepUp}>
              <Text style={styles.stepUpTitle}>{t('security.authorize')}</Text>
              <BodyText style={styles.stepUpBody}>{t('security.pinBody')}</BodyText>
              <Field keyboardType="number-pad" label={t('auth.pin')} maxLength={4} onChangeText={setPin} secureTextEntry testID="security-revoke-pin" value={pin} />
              <View style={styles.actions}>
                <Button disabled={isOffline || !/^\d{4}$/.test(pin)} loading={stepUp.isPending || revoke.isPending} onPress={() => void confirmRevoke()} testID="security-revoke-confirm" variant="danger">{t('security.revoke')}</Button>
                <Button onPress={() => {
                  setSelectedSession(null);
                  setPin('');
                }} variant="quiet">{t('common.cancel')}</Button>
              </View>
              {error ? <BodyText accessibilityRole="alert" style={styles.error}>{error}</BodyText> : null}
            </View>
          ) : null}

          <View style={styles.section}>
            <SectionTitle title={t('security.events')} />
            {events.isPending ? <LoadingState /> : events.isError ? <ErrorState onRetry={() => void events.refetch()} /> : events.data.map((event) => (
              <View key={event.id} style={styles.event}>
                <View style={styles.eventDot} />
                <View style={styles.sessionCopy}>
                  <Text style={styles.sessionTitle}>{event.title}</Text>
                  <BodyText style={styles.eventBody}>{event.description}</BodyText>
                  <Text style={styles.sessionMeta}>{formatTime(event.createdAt, language)}</Text>
                </View>
              </View>
            ))}
          </View>
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  locked: { alignItems: 'center', backgroundColor: colors.paper, borderColor: colors.ink, borderWidth: 1, gap: spacing.lg, padding: spacing.xxxl },
  lockIcon: { alignItems: 'center', backgroundColor: colors.ink, borderRadius: 999, height: 72, justifyContent: 'center', width: 72 },
  lockGlyph: { color: colors.yellow, fontFamily: typography.regular, fontSize: 34 },
  lockBody: { color: colors.muted, maxWidth: 480, textAlign: 'center' },
  localNote: { backgroundColor: colors.yellowSoft, marginBottom: spacing.xl, padding: spacing.lg },
  localNoteText: { fontSize: 12, lineHeight: 18 },
  section: { marginTop: spacing.xxxl },
  session: { alignItems: 'center', backgroundColor: colors.paper, borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', flexWrap: 'wrap', gap: spacing.lg, minHeight: 86, padding: spacing.lg },
  sessionCopy: { flex: 1, gap: 5, minWidth: 220 },
  sessionTitleLine: { alignItems: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  sessionTitle: { color: colors.ink, fontFamily: typography.semibold, fontSize: 14 },
  sessionMeta: { color: colors.muted, fontFamily: typography.regular, fontSize: 11 },
  stepUp: { backgroundColor: colors.paper, borderColor: colors.ink, borderWidth: 1, gap: spacing.lg, marginTop: spacing.xl, padding: spacing.xl },
  stepUpTitle: { color: colors.ink, fontFamily: typography.medium, fontSize: 24, letterSpacing: -0.5 },
  stepUpBody: { color: colors.muted },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.md },
  error: { color: colors.danger },
  event: { alignItems: 'flex-start', borderBottomColor: colors.mist, borderBottomWidth: 1, flexDirection: 'row', gap: spacing.md, paddingVertical: spacing.lg },
  eventDot: { backgroundColor: colors.yellow, borderColor: colors.ink, borderRadius: 99, borderWidth: 1, height: 10, marginTop: 6, width: 10 },
  eventBody: { color: colors.muted, fontSize: 13, lineHeight: 20 },
});
