import { apiFile, apiRequest } from './http';
import type {
  ActionCenter,
  AssistSuggestion,
  AuthResponse,
  CustomerDocument,
  Dashboard,
  DocumentExplanation,
  DocumentExplanationRequest,
  LabEvaluation,
  LabEvent,
  LabOverview,
  Language,
  LoginRequest,
  Notice,
  Preferences,
  Product,
  ProductSimulation,
  SecurityEvent,
  SecuritySession,
  SimulationRequest,
  StepUpPurpose,
  StepUpResponse,
  SupportCase,
  SupportCategory,
  Transaction,
  TransactionQuoteRequest,
  TransactionQuote,
  User,
} from './types';

function listOf<T>(value: T[] | { items: T[] }, legacyKey?: string): T[] {
  if (Array.isArray(value)) return value;
  if (Array.isArray(value.items)) return value.items;
  if (legacyKey) {
    const candidate = (value as unknown as Record<string, unknown>)[legacyKey];
    if (Array.isArray(candidate)) return candidate as T[];
  }
  return [];
}

export const authService = {
  login: (email: string, pin: string) => {
    const body: LoginRequest = { email, pin, deviceName: 'tomorrow app' };
    return apiRequest<AuthResponse>('/v1/auth/login', {
      method: 'POST',
      authenticated: false,
      body,
    });
  },
  refresh: (refreshToken: string | null) =>
    apiRequest<AuthResponse>('/v1/auth/refresh', {
      method: 'POST',
      authenticated: false,
      retryAuth: false,
      body: refreshToken ? { refreshToken } : {},
    }),
  logout: (refreshToken: string | null) =>
    apiRequest<void>('/v1/auth/logout', {
      method: 'POST',
      retryAuth: false,
      body: refreshToken ? { refreshToken } : {},
    }),
  stepUp: (pin: string, purpose: StepUpPurpose, resourceId: string) =>
    apiRequest<StepUpResponse>('/v1/auth/step-up', {
      method: 'POST',
      body: { pin, purpose, resourceId },
    }),
};

export const customerService = {
  me: () => apiRequest<User>('/v1/me'),
  updatePreferences: (preferences: Partial<Preferences> & { language?: Language }) =>
    apiRequest<Preferences>('/v1/me/preferences', { method: 'PATCH', body: preferences }),
  dashboard: () => apiRequest<Dashboard>('/v1/dashboard'),
  actionCenter: () => apiRequest<ActionCenter>('/v1/action-center'),
};

export const productService = {
  list: async () => listOf(await apiRequest<Product[] | { items: Product[] }>('/v1/products'), 'products'),
  detail: (id: string) => apiRequest<Product>(`/v1/products/${encodeURIComponent(id)}`),
  simulate: (id: string, payload: SimulationRequest) =>
    apiRequest<ProductSimulation>(`/v1/products/${encodeURIComponent(id)}/simulations`, {
      method: 'POST',
      body: payload,
    }),
};

export const documentService = {
  list: async () =>
    listOf(
      await apiRequest<CustomerDocument[] | { items: CustomerDocument[] }>('/v1/documents'),
      'documents',
    ),
  file: (id: string) => apiFile(`/v1/documents/${encodeURIComponent(id)}/file`),
  acknowledge: (id: string) =>
    apiRequest<CustomerDocument>(`/v1/documents/${encodeURIComponent(id)}/acknowledge`, {
      method: 'POST',
      body: {},
    }),
  explain: (id: string, payload: DocumentExplanationRequest) =>
    apiRequest<DocumentExplanation>(`/v1/documents/${encodeURIComponent(id)}/explanations`, {
      method: 'POST',
      body: payload,
    }),
  acknowledgementReceipt: (id: string) =>
    apiFile(`/v1/documents/${encodeURIComponent(id)}/acknowledgement-receipt`),
};

export const noticeService = {
  list: async () =>
    listOf(await apiRequest<Notice[] | { items: Notice[] }>('/v1/notices'), 'notices'),
  markRead: (id: string) =>
    apiRequest<Notice>(`/v1/notices/${encodeURIComponent(id)}/read`, {
      method: 'PATCH',
      body: { read: true },
    }),
  acknowledge: (id: string) =>
    apiRequest<Notice>(`/v1/notices/${encodeURIComponent(id)}/acknowledge`, {
      method: 'POST',
      body: {},
    }),
};

export const supportService = {
  categories: async () =>
    listOf(
      await apiRequest<SupportCategory[] | { items: SupportCategory[] }>('/v1/support/categories'),
      'categories',
    ),
  assist: (description: string) =>
    apiRequest<AssistSuggestion>('/v1/support/assist', {
      method: 'POST',
      body: { description },
    }),
  cases: async () =>
    listOf(await apiRequest<SupportCase[] | { items: SupportCase[] }>('/v1/cases'), 'cases'),
  caseDetail: (id: string) => apiRequest<SupportCase>(`/v1/cases/${encodeURIComponent(id)}`),
  createCase: (payload: {
    categoryId: string;
    subject: string;
    description: string;
  }) => apiRequest<SupportCase>('/v1/cases', { method: 'POST', body: payload }),
  addMessage: (id: string, body: string) =>
    apiRequest<SupportCase>(`/v1/cases/${encodeURIComponent(id)}/messages`, {
      method: 'POST',
      body: { body },
    }),
};

export const transactionService = {
  quote: (payload: TransactionQuoteRequest) =>
    apiRequest<TransactionQuote>('/v1/transactions/quotes', { method: 'POST', body: payload }),
  list: async () =>
    listOf(await apiRequest<Transaction[] | { items: Transaction[] }>('/v1/transactions'), 'transactions'),
  detail: (id: string) => apiRequest<Transaction>(`/v1/transactions/${encodeURIComponent(id)}`),
  create: (quoteId: string, idempotencyKey: string, stepUpToken: string) =>
    apiRequest<Transaction>('/v1/transactions', {
      method: 'POST',
      body: { quoteId },
      headers: {
        'Idempotency-Key': idempotencyKey,
        'X-Step-Up-Token': stepUpToken,
      },
    }),
  cancel: (id: string) =>
    apiRequest<Transaction>(`/v1/transactions/${encodeURIComponent(id)}/cancel`, {
      method: 'POST',
      body: {},
    }),
  receipt: (id: string) => apiFile(`/v1/transactions/${encodeURIComponent(id)}/receipt`),
};

export const securityService = {
  sessions: async () =>
    listOf(
      await apiRequest<SecuritySession[] | { items: SecuritySession[] }>('/v1/security/sessions'),
      'sessions',
    ),
  events: async () =>
    listOf(await apiRequest<SecurityEvent[] | { items: SecurityEvent[] }>('/v1/security/events'), 'events'),
  revokeSession: (id: string, stepUpToken: string) =>
    apiRequest<void>(`/v1/security/sessions/${encodeURIComponent(id)}`, {
      method: 'DELETE',
      headers: { 'X-Step-Up-Token': stepUpToken },
    }),
};

export const labService = {
  overview: () => apiRequest<LabOverview>('/v1/lab/overview'),
  events: async () =>
    listOf(await apiRequest<LabEvent[] | { items: LabEvent[] }>('/v1/lab/events'), 'events'),
  evaluations: async () =>
    listOf(
      await apiRequest<LabEvaluation[] | { items: LabEvaluation[] }>('/v1/lab/evals'),
      'evaluations',
    ),
  runEvaluation: (suite: 'offline' | 'provider') =>
    apiRequest<LabEvaluation>('/v1/lab/evals', { method: 'POST', body: { suite } }),
};
