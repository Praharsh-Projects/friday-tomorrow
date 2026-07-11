from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)
from pydantic.alias_generators import to_camel


class APIModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


class ErrorEnvelope(APIModel):
    code: str
    message: str
    field_errors: dict[str, list[str]] | None = None
    request_id: str


class PreferenceResponse(APIModel):
    language: Literal["sv", "en"]
    email_notifications: bool
    push_notifications: bool


class PreferenceUpdate(APIModel):
    language: Literal["sv", "en"] | None = None
    email_notifications: bool | None = None
    push_notifications: bool | None = None

    @model_validator(mode="after")
    def require_a_change(self) -> PreferenceUpdate:
        if all(
            value is None
            for value in (self.language, self.email_notifications, self.push_notifications)
        ):
            raise ValueError("At least one preference must be supplied")
        return self


class UserResponse(APIModel):
    id: str
    email: EmailStr
    first_name: str
    last_name: str
    personal_number_masked: str
    phone_masked: str
    preferences: PreferenceResponse


class LoginRequest(APIModel):
    email: EmailStr
    pin: str = Field(min_length=4, max_length=12, pattern=r"^\d+$")
    device_name: str = Field(default="Tomorrow app", min_length=1, max_length=120)


class RefreshRequest(APIModel):
    refresh_token: str | None = Field(default=None, min_length=32, max_length=512)


class AuthResponse(APIModel):
    access_token: str
    refresh_token: str | None
    expires_in: int
    token_type: Literal["Bearer"] = "Bearer"
    user: UserResponse


ProductType = Literal["mortgage", "credit", "savings"]


class ProductResponse(APIModel):
    id: str
    type: ProductType
    title: str
    account_number_masked: str
    balance_minor: int
    currency: str
    interest_rate_bps: int
    status: str
    available_credit_minor: int | None
    credit_limit_minor: int | None
    next_payment_minor: int | None
    next_payment_date: date | None
    description: str
    details: dict[str, Any]
    related_document_ids: list[str]


class ProductListResponse(APIModel):
    items: list[ProductResponse]


class DocumentResponse(APIModel):
    id: str
    product_id: str | None
    title: str
    category: str
    published_at: datetime
    file_name: str
    mime_type: str
    requires_acknowledgement: bool
    acknowledged_at: datetime | None
    viewed_at: datetime | None


class DocumentListResponse(APIModel):
    items: list[DocumentResponse]
    pending_acknowledgements: int


class NoticeResponse(APIModel):
    id: str
    title: str
    body: str
    kind: Literal["info", "important", "action_required"]
    published_at: datetime
    read_at: datetime | None
    acknowledgement_required: bool
    acknowledged_at: datetime | None
    action_path: str | None


class NoticeListResponse(APIModel):
    items: list[NoticeResponse]
    unread_count: int


class NoticeReadUpdate(APIModel):
    read: bool = True


class CategoryResponse(APIModel):
    id: str
    label: str
    description: str


class CategoryListResponse(APIModel):
    items: list[CategoryResponse]


CaseStatus = Literal["open", "in_progress", "waiting_for_customer", "resolved"]


class CaseMessageResponse(APIModel):
    id: str
    sender: Literal["customer", "support"]
    body: str
    created_at: datetime


class CaseTimelineEvent(APIModel):
    status: CaseStatus
    label: str
    at: datetime | None
    completed: bool


class CaseResponse(APIModel):
    id: str
    case_number: str
    category_id: str
    category_label: str
    subject: str
    description: str
    status: CaseStatus
    created_at: datetime
    updated_at: datetime
    messages: list[CaseMessageResponse]
    timeline: list[CaseTimelineEvent]


class CaseListResponse(APIModel):
    items: list[CaseResponse]
    open_count: int


class CaseCreateRequest(APIModel):
    category_id: str = Field(min_length=1, max_length=36)
    subject: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=4000)


class CaseMessageCreateRequest(APIModel):
    body: str = Field(min_length=2, max_length=4000)


class AssistRequest(APIModel):
    description: str = Field(min_length=10, max_length=2000)


class AIStructuredSuggestion(APIModel):
    category_id: str
    summary: str = Field(min_length=3, max_length=180)
    confidence: float = Field(ge=0, le=1)


class AssistResponse(AIStructuredSuggestion):
    mode: Literal["ollama", "google", "fallback"]


class NextAction(APIModel):
    id: str
    title: str
    description: str
    kind: Literal["document", "notice", "case"]
    path: str


class DashboardResponse(APIModel):
    greeting: str
    total_assets_minor: int
    total_debt_minor: int
    currency: str
    products: list[ProductResponse]
    unread_notices: int
    pending_documents: int
    open_cases: int
    next_actions: list[NextAction]


class ActionCenterItemResponse(APIModel):
    id: str
    type: Literal["document", "notice", "transaction", "case"]
    priority: Literal["high", "medium", "low"]
    title: str
    description: str
    action_path: str
    due_at: datetime | None


class ActionCenterResponse(APIModel):
    items: list[ActionCenterItemResponse]
    total: int
    high_priority_count: int


class DocumentExplanationRequest(APIModel):
    question: str | None = Field(default=None, max_length=1200)
    language: Literal["sv", "en"] | None = None


class DocumentCitationResponse(APIModel):
    chunk_id: str
    page: int
    section: str
    excerpt: str


class DocumentExplanationResponse(APIModel):
    document_id: str
    answer: str
    citations: list[DocumentCitationResponse]
    safety_state: Literal["grounded", "insufficientEvidence", "blocked"]
    confidence: float
    mode: Literal["ollama", "google", "fallback"]
    request_id: str


class LabProviderResponse(APIModel):
    id: str
    enabled: bool
    configured: bool
    model: str


class LabOutboxResponse(APIModel):
    pending: int
    processed: int
    failed: int


class LabEvaluationSummary(APIModel):
    total: int
    pass_rate: float
    latest_at: datetime | None


class LabOverviewResponse(APIModel):
    entitled: bool
    providers: list[LabProviderResponse]
    outbox: LabOutboxResponse
    evaluations: LabEvaluationSummary
    capabilities: list[str]


class LabEventResponse(APIModel):
    id: str
    type: str
    source: str
    status: str
    created_at: datetime
    detail: str


class LabEventListResponse(APIModel):
    items: list[LabEventResponse]


class LabEvaluationResponse(APIModel):
    id: str
    suite: Literal["offline", "provider"]
    provider: str
    status: Literal["passed", "failed"]
    score: float
    duration_ms: int
    results: dict[str, Any]
    created_at: datetime


class LabEvaluationListResponse(APIModel):
    items: list[LabEvaluationResponse]


class LabEvaluationRequest(APIModel):
    suite: Literal["offline", "provider"] = "offline"


StepUpPurpose = Literal["transaction", "sessionRevocation"]


class StepUpRequest(APIModel):
    pin: str = Field(min_length=4, max_length=12, pattern=r"^\d+$")
    purpose: StepUpPurpose
    resource_id: str = Field(min_length=1, max_length=80)


class StepUpResponse(APIModel):
    step_up_token: str
    purpose: StepUpPurpose
    resource_id: str
    expires_at: datetime
    expires_in: int


class SecuritySessionResponse(APIModel):
    id: str
    device_name: str
    created_at: datetime
    last_used_at: datetime | None
    expires_at: datetime
    current: bool
    revoked: bool


class SecuritySessionListResponse(APIModel):
    items: list[SecuritySessionResponse]


class SecurityEventResponse(APIModel):
    id: str
    event_type: str
    title: str
    description: str
    created_at: datetime


class SecurityEventListResponse(APIModel):
    items: list[SecurityEventResponse]


TransactionKind = Literal["ownProductTransfer", "mortgageExtraPayment"]
TransactionStatus = Literal["pending", "completed", "cancelled", "failed"]


class TransactionQuoteCreateRequest(APIModel):
    kind: TransactionKind
    source_product_id: str = Field(min_length=1, max_length=36)
    target_product_id: str = Field(min_length=1, max_length=36)
    amount_minor: int = Field(gt=0, le=100_000_000)


class TransactionQuoteResponse(APIModel):
    id: str
    kind: TransactionKind
    source_product_id: str
    target_product_id: str
    amount_minor: int
    fee_minor: int
    total_debit_minor: int
    currency: str
    execution: Literal["immediate", "pending"]
    requires_step_up: bool
    scheduled_for: datetime | None
    expires_at: datetime
    disclosures: list[str]


class TransactionCreateRequest(APIModel):
    quote_id: str = Field(min_length=1, max_length=36)


class LedgerEntryResponse(APIModel):
    id: str
    product_id: str
    account_code: str
    direction: Literal["debit", "credit"]
    amount_minor: int
    balance_after_minor: int
    created_at: datetime


class TransactionResponse(APIModel):
    id: str
    reference: str
    quote_id: str
    kind: TransactionKind
    source_product_id: str
    target_product_id: str
    amount_minor: int
    fee_minor: int
    currency: str
    status: TransactionStatus
    cancellable: bool
    scheduled_for: datetime | None
    created_at: datetime
    completed_at: datetime | None
    cancelled_at: datetime | None
    failure_reason: str | None
    ledger_entries: list[LedgerEntryResponse]


class TransactionListResponse(APIModel):
    items: list[TransactionResponse]


SimulationKind = Literal[
    "mortgageRateChange", "mortgageExtraPayment", "creditRepayment", "savingsGoal"
]


class ProductSimulationRequest(APIModel):
    kind: SimulationKind
    amount_minor: int | None = Field(default=None, gt=0, le=100_000_000)
    rate_change_bps: int | None = Field(default=None, ge=-1000, le=1000)
    horizon_months: int = Field(default=12, ge=1, le=360)
    target_amount_minor: int | None = Field(default=None, gt=0, le=1_000_000_000)

    @model_validator(mode="after")
    def validate_scenario_inputs(self) -> ProductSimulationRequest:
        required = {
            "mortgageRateChange": (self.rate_change_bps, "rateChangeBps"),
            "mortgageExtraPayment": (self.amount_minor, "amountMinor"),
            "creditRepayment": (self.amount_minor, "amountMinor"),
            "savingsGoal": (self.target_amount_minor, "targetAmountMinor"),
        }
        value, field_name = required[self.kind]
        if value is None:
            raise ValueError(f"{field_name} is required for {self.kind}")
        return self


class SimulationProjection(APIModel):
    balance_minor: int
    total_interest_minor: int
    monthly_payment_minor: int | None


class SimulationDifference(APIModel):
    balance_minor: int
    interest_saved_minor: int
    months_saved: int | None


class ProductSimulationResponse(APIModel):
    product_id: str
    product_type: ProductType
    kind: SimulationKind
    horizon_months: int
    inputs: dict[str, int]
    baseline: SimulationProjection
    projected: SimulationProjection
    difference: SimulationDifference
    assumptions: list[str]
