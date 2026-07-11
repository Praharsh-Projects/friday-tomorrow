import type { components } from './schema.generated';

type ApiSchemas = components['schemas'];

export type Preferences = ApiSchemas['PreferenceResponse'];
export type Language = Preferences['language'];
export type User = ApiSchemas['UserResponse'];
export type AuthResponse = ApiSchemas['AuthResponse'];
export type LoginRequest = ApiSchemas['LoginRequest'];
export type Product = ApiSchemas['ProductResponse'];
export type ProductType = Product['type'];
export type Currency = Product['currency'];
export type DashboardAction = ApiSchemas['NextAction'];
export type Dashboard = ApiSchemas['DashboardResponse'];
export type CustomerDocument = ApiSchemas['DocumentResponse'];
export type Notice = ApiSchemas['NoticeResponse'];
export type SupportCategory = ApiSchemas['CategoryResponse'];
export type CaseMessage = ApiSchemas['CaseMessageResponse'];
export type SupportCase = ApiSchemas['CaseResponse'];
export type CaseStatus = SupportCase['status'];
export type AssistSuggestion = ApiSchemas['AssistResponse'];
export type SimulationValues = ApiSchemas['SimulationProjection'];
export type ProductSimulation = ApiSchemas['ProductSimulationResponse'];
export type SimulationRequest = ApiSchemas['ProductSimulationRequest'];
export type SimulationKind = SimulationRequest['kind'];
export type StepUpResponse = ApiSchemas['StepUpResponse'];
export type StepUpPurpose = StepUpResponse['purpose'];
export type TransactionQuote = ApiSchemas['TransactionQuoteResponse'];
export type TransactionQuoteRequest = ApiSchemas['TransactionQuoteCreateRequest'];
export type Transaction = ApiSchemas['TransactionResponse'];
export type TransactionCreateRequest = ApiSchemas['TransactionCreateRequest'];
export type TransactionKind = Transaction['kind'];
export type LedgerEntry = ApiSchemas['LedgerEntryResponse'];
export type SecuritySession = ApiSchemas['SecuritySessionResponse'];
export type SecurityEvent = ApiSchemas['SecurityEventResponse'];
export type ActionCenterItem = ApiSchemas['ActionCenterItemResponse'];
export type ActionCenter = ApiSchemas['ActionCenterResponse'];
export type DocumentCitation = ApiSchemas['DocumentCitationResponse'];
export type DocumentExplanationRequest = ApiSchemas['DocumentExplanationRequest'];
export type DocumentExplanation = ApiSchemas['DocumentExplanationResponse'];
export type LabOverview = ApiSchemas['LabOverviewResponse'];
export type LabEvent = ApiSchemas['LabEventResponse'];
export type LabEvaluationRequest = ApiSchemas['LabEvaluationRequest'];
export type LabEvaluation = ApiSchemas['LabEvaluationResponse'];

export interface ApiErrorEnvelope {
  code: string;
  message: string;
  fieldErrors?: Record<string, string[]>;
  requestId: string;
}

export interface ListEnvelope<T> {
  items: T[];
}
