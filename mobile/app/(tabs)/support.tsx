import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'expo-router';
import { Controller, useForm, useWatch } from 'react-hook-form';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { ApiError } from '@/src/api/http';
import { useAssist, useCases, useCategories, useCreateCase } from '@/src/api/hooks';
import { Button } from '@/src/components/Button';
import { Field } from '@/src/components/Field';
import { PageIntro, Screen, TopBar } from '@/src/components/Layout';
import { SectionTitle } from '@/src/components/Rows';
import { EmptyState, ErrorState, LoadingState } from '@/src/components/States';
import { BodyText, Label } from '@/src/components/Typography';
import { CaseRow } from '@/src/features/support/CaseRow';
import { caseSchema, type CaseForm } from '@/src/features/support/validation';
import { useI18n } from '@/src/i18n/I18nProvider';
import { useConnectivity } from '@/src/providers/ConnectivityProvider';
import { colors, spacing, typography } from '@/src/theme/tokens';

export default function SupportScreen() {
  const router = useRouter();
  const { isOffline } = useConnectivity();
  const { t } = useI18n();
  const categories = useCategories();
  const cases = useCases();
  const assist = useAssist();
  const createCase = useCreateCase();
  const {
    control,
    getValues,
    handleSubmit,
    reset,
    setError,
    setValue,
    trigger,
    formState: { errors },
  } = useForm<CaseForm>({
    resolver: zodResolver(caseSchema),
    defaultValues: { description: '', subject: '', categoryId: '' },
  });
  const selectedCategory = useWatch({ control, name: 'categoryId' });

  const getSuggestion = async () => {
    const valid = await trigger('description');
    if (!valid) return;
    try {
      const suggestion = await assist.mutateAsync(getValues('description'));
      setValue('categoryId', suggestion.categoryId, { shouldValidate: true });
      setValue('subject', suggestion.summary, { shouldValidate: true });
    } catch (error) {
      setError('root', { message: error instanceof ApiError ? error.message : t('error.body') });
    }
  };

  const submit = handleSubmit(async (values) => {
    try {
      const created = await createCase.mutateAsync(values);
      reset();
      assist.reset();
      router.push({ pathname: '/cases/[id]', params: { id: created.id } });
    } catch (error) {
      setError('root', { message: error instanceof ApiError ? error.message : t('error.body') });
    }
  });

  return (
    <Screen
      background="canvas"
      onRefresh={() => void Promise.all([categories.refetch(), cases.refetch()])}
      refreshing={categories.isRefetching || cases.isRefetching}
      testID="support-screen"
    >
      <TopBar onProfile={() => router.push('/profile')} />
      <PageIntro body={t('support.body')} eyebrow={t('support.eyebrow')} title={t('support.title')} />

      <View style={styles.formShell}>
        <SectionTitle title={t('support.newCase')} />
        <View style={styles.form}>
          <Controller
            control={control}
            name="description"
            render={({ field: { onBlur, onChange, value } }) => (
              <Field
                error={errors.description ? t('support.noDescription') : undefined}
                label={t('support.description')}
                maxLength={2000}
                multiline
                onBlur={onBlur}
                onChangeText={onChange}
                placeholder={t('support.descriptionPlaceholder')}
                testID="support-description-input"
                value={value}
              />
            )}
          />
          <View style={styles.assistLine}>
            <Button
              disabled={isOffline}
              icon="sparkles-outline"
              loading={assist.isPending}
              onPress={() => void getSuggestion()}
              testID="support-assist-button"
              variant="yellow"
            >
              {assist.isPending ? t('support.assisting') : t('support.assist')}
            </Button>
            <BodyText style={styles.aiNote}>{t('support.aiNote')}</BodyText>
          </View>
          {assist.data ? (
            <View accessibilityLiveRegion="polite" style={styles.aiResult}>
              <Text style={styles.aiResultTitle}>✦ {t('support.aiMode', { mode: assist.data.mode === 'ollama' ? 'local AI' : assist.data.mode === 'google' ? 'Google AI' : 'local fallback' })}</Text>
              <Text style={styles.confidence}>{Math.round(assist.data.confidence * 100)}%</Text>
            </View>
          ) : null}

          <View style={styles.review}>
            <Label>{t('support.category')}</Label>
            {categories.isPending ? <LoadingState /> : categories.isError ? (
              <ErrorState onRetry={() => void categories.refetch()} />
            ) : (
              <View accessibilityRole="radiogroup" style={styles.categories}>
                {categories.data.map((category) => (
                  <Pressable
                    accessibilityLabel={category.label}
                    accessibilityRole="radio"
                    accessibilityState={{ checked: selectedCategory === category.id }}
                    key={category.id}
                    onPress={() => setValue('categoryId', category.id, { shouldValidate: true })}
                    style={[styles.category, selectedCategory === category.id && styles.categorySelected]}
                    testID={`support-category-${category.id}`}
                  >
                    <Text style={styles.categoryLabel}>{category.label}</Text>
                  </Pressable>
                ))}
              </View>
            )}
            {errors.categoryId ? <Text accessibilityRole="alert" style={styles.error}>{t('support.selectCategory')}</Text> : null}
            <Controller
              control={control}
              name="subject"
              render={({ field: { onBlur, onChange, value } }) => (
                <Field
                  error={errors.subject ? t('support.noSubject') : undefined}
                  label={t('support.summary')}
                  maxLength={120}
                  onBlur={onBlur}
                  onChangeText={onChange}
                  testID="support-summary-input"
                  value={value}
                />
              )}
            />
          </View>
          {errors.root?.message ? <Text accessibilityRole="alert" style={styles.error}>{errors.root.message}</Text> : null}
          <Button
            disabled={isOffline}
            fullWidth
            icon="arrow-forward"
            loading={createCase.isPending}
            onPress={() => void submit()}
            testID="support-create-case-button"
          >
            {createCase.isPending ? t('support.creating') : t('support.create')}
          </Button>
        </View>
      </View>

      <View style={styles.cases}>
        <SectionTitle title={t('support.yourCases')} />
        {cases.isPending ? <LoadingState /> : cases.isError ? <ErrorState onRetry={() => void cases.refetch()} /> : !cases.data.length ? (
          <EmptyState icon="chatbubble-outline" title={t('support.empty')} />
        ) : cases.data.map((supportCase) => <CaseRow key={supportCase.id} supportCase={supportCase} />)}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  formShell: { backgroundColor: colors.paper, borderColor: colors.ink, borderWidth: 1, padding: spacing.xl },
  form: { gap: spacing.xl, paddingTop: spacing.xl },
  assistLine: { alignItems: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: spacing.lg },
  aiNote: { color: colors.muted, flex: 1, fontSize: 12, lineHeight: 18, minWidth: 220 },
  aiResult: { alignItems: 'center', backgroundColor: colors.yellowSoft, flexDirection: 'row', gap: spacing.md, justifyContent: 'space-between', padding: spacing.lg },
  aiResultTitle: { color: colors.ink, flex: 1, fontFamily: typography.semibold, fontSize: 13 },
  confidence: { color: colors.ink, fontFamily: typography.medium, fontSize: 12 },
  review: { gap: spacing.md },
  categories: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  category: { borderColor: colors.ink, borderRadius: 999, borderWidth: 1, minHeight: 42, paddingHorizontal: 16, paddingVertical: 10 },
  categorySelected: { backgroundColor: colors.yellow },
  categoryLabel: { color: colors.ink, fontFamily: typography.medium, fontSize: 12 },
  error: { color: colors.danger, fontFamily: typography.medium, fontSize: 12, lineHeight: 18 },
  cases: { marginTop: spacing.hero },
});
