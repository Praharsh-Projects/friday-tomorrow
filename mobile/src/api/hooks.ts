import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { authService, customerService, documentService, labService, noticeService, productService, securityService, supportService, transactionService } from './services';
import type { Language, Preferences, SimulationRequest, StepUpPurpose, TransactionQuoteRequest } from './types';

export const queryKeys = {
  me: ['me'] as const,
  dashboard: ['dashboard'] as const,
  actionCenter: ['action-center'] as const,
  products: ['products'] as const,
  product: (id: string) => ['products', id] as const,
  documents: ['documents'] as const,
  notices: ['notices'] as const,
  categories: ['support', 'categories'] as const,
  cases: ['cases'] as const,
  supportCase: (id: string) => ['cases', id] as const,
  transactions: ['transactions'] as const,
  transaction: (id: string) => ['transactions', id] as const,
  securitySessions: ['security', 'sessions'] as const,
  securityEvents: ['security', 'events'] as const,
  labOverview: ['lab', 'overview'] as const,
  labEvents: ['lab', 'events'] as const,
  labEvaluations: ['lab', 'evaluations'] as const,
};

export function useDashboard() {
  return useQuery({ queryKey: queryKeys.dashboard, queryFn: customerService.dashboard });
}

export function useActionCenter() {
  return useQuery({ queryKey: queryKeys.actionCenter, queryFn: customerService.actionCenter });
}

export function useMe() {
  return useQuery({ queryKey: queryKeys.me, queryFn: customerService.me });
}

export function useProducts() {
  return useQuery({ queryKey: queryKeys.products, queryFn: productService.list });
}

export function useProduct(id: string) {
  return useQuery({
    queryKey: queryKeys.product(id),
    queryFn: () => productService.detail(id),
    enabled: Boolean(id),
  });
}

export function useProductSimulation(id: string) {
  return useMutation({
    mutationFn: (payload: SimulationRequest) =>
      productService.simulate(id, payload),
  });
}

export function useDocuments() {
  return useQuery({ queryKey: queryKeys.documents, queryFn: documentService.list });
}

export function useDocument(id: string) {
  const documents = useDocuments();
  return { ...documents, data: documents.data?.find((document) => document.id === id) };
}

export function useAcknowledgeDocument() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: documentService.acknowledge,
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.documents });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useExplainDocument(id: string) {
  return useMutation({
    mutationFn: (payload: { question?: string; language?: Language }) =>
      documentService.explain(id, payload),
  });
}

export function useNotices() {
  return useQuery({ queryKey: queryKeys.notices, queryFn: noticeService.list });
}

export function useNotice(id: string) {
  const notices = useNotices();
  return { ...notices, data: notices.data?.find((notice) => notice.id === id) };
}

export function useMarkNoticeRead() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: noticeService.markRead,
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.notices });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useAcknowledgeNotice() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: noticeService.acknowledge,
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.notices });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useCategories() {
  return useQuery({ queryKey: queryKeys.categories, queryFn: supportService.categories });
}

export function useCases() {
  return useQuery({ queryKey: queryKeys.cases, queryFn: supportService.cases });
}

export function useSupportCase(id: string) {
  return useQuery({
    queryKey: queryKeys.supportCase(id),
    queryFn: () => supportService.caseDetail(id),
    enabled: Boolean(id),
  });
}

export function useAssist() {
  return useMutation({ mutationFn: supportService.assist });
}

export function useCreateCase() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: supportService.createCase,
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.cases });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useReplyToCase(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: string) => supportService.addMessage(id, body),
    onSuccess: (supportCase) => {
      client.setQueryData(queryKeys.supportCase(id), supportCase);
      void client.invalidateQueries({ queryKey: queryKeys.cases });
    },
  });
}

export function useUpdatePreferences() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (preferences: Partial<Preferences>) => customerService.updatePreferences(preferences),
    onSuccess: (preferences) => {
      client.setQueryData(queryKeys.me, (current: import('./types').User | undefined) =>
        current ? { ...current, preferences } : current,
      );
    },
  });
}

export function useStepUp() {
  return useMutation({
    mutationFn: (payload: { pin: string; purpose: StepUpPurpose; resourceId: string }) =>
      authService.stepUp(payload.pin, payload.purpose, payload.resourceId),
  });
}

export function useQuoteTransaction() {
  return useMutation({
    mutationFn: (payload: TransactionQuoteRequest) => transactionService.quote(payload),
  });
}

export function useCreateTransaction() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { quoteId: string; idempotencyKey: string; stepUpToken: string }) =>
      transactionService.create(payload.quoteId, payload.idempotencyKey, payload.stepUpToken),
    onSuccess: (transaction) => {
      client.setQueryData(queryKeys.transaction(transaction.id), transaction);
      void client.invalidateQueries({ queryKey: queryKeys.transactions });
      void client.invalidateQueries({ queryKey: queryKeys.products });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
      void client.invalidateQueries({ queryKey: queryKeys.actionCenter });
    },
  });
}

export function useTransactions() {
  return useQuery({ queryKey: queryKeys.transactions, queryFn: transactionService.list });
}

export function useTransaction(id: string) {
  return useQuery({
    queryKey: queryKeys.transaction(id),
    queryFn: () => transactionService.detail(id),
    enabled: Boolean(id),
  });
}

export function useCancelTransaction(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => transactionService.cancel(id),
    onSuccess: (transaction) => {
      client.setQueryData(queryKeys.transaction(id), transaction);
      void client.invalidateQueries({ queryKey: queryKeys.transactions });
      void client.invalidateQueries({ queryKey: queryKeys.products });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useSecuritySessions(enabled = true) {
  return useQuery({ queryKey: queryKeys.securitySessions, queryFn: securityService.sessions, enabled });
}

export function useSecurityEvents(enabled = true) {
  return useQuery({ queryKey: queryKeys.securityEvents, queryFn: securityService.events, enabled });
}

export function useRevokeSession() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { id: string; stepUpToken: string }) =>
      securityService.revokeSession(payload.id, payload.stepUpToken),
    onSuccess: () => void client.invalidateQueries({ queryKey: queryKeys.securitySessions }),
  });
}

export function useLabOverview(enabled = true) {
  return useQuery({
    queryKey: queryKeys.labOverview,
    queryFn: labService.overview,
    enabled,
    retry: false,
  });
}

export function useLabEvents(enabled = true) {
  return useQuery({ queryKey: queryKeys.labEvents, queryFn: labService.events, enabled, retry: false });
}

export function useLabEvaluations(enabled = true) {
  return useQuery({
    queryKey: queryKeys.labEvaluations,
    queryFn: labService.evaluations,
    enabled,
    retry: false,
  });
}

export function useRunLabEvaluation() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: labService.runEvaluation,
    onSuccess: () => void client.invalidateQueries({ queryKey: queryKeys.labEvaluations }),
  });
}
