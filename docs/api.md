# API integration notes

FastAPI's live `/openapi.json` is the source of truth. The mobile project generates `src/api/schema.generated.ts` from it; `make verify-contract` fails when the committed client contract drifts.

## Resource groups

| Area | Routes |
|---|---|
| Session | `POST /v1/auth/login`, `/refresh`, `/logout`, `/step-up` |
| Customer | `GET /v1/me`, `PATCH /v1/me/preferences`, `GET /v1/dashboard`, `GET /v1/action-center` |
| Products | `GET /v1/products`, `GET /v1/products/{id}`, `POST /v1/products/{id}/simulations` |
| Documents | `GET /v1/documents`, `GET /v1/documents/{id}`, `GET /v1/documents/{id}/file`, `POST /v1/documents/{id}/acknowledge`, `POST /v1/documents/{id}/explanations`, `GET /v1/documents/{id}/acknowledgement-receipt` |
| Notices | `GET /v1/notices`, `PATCH /v1/notices/{id}/read`, `POST /v1/notices/{id}/acknowledge` |
| Support | `GET /v1/support/categories`, `POST /v1/support/assist` |
| Cases | `GET/POST /v1/cases`, `GET /v1/cases/{id}`, `POST /v1/cases/{id}/messages` |
| Transactions | `POST /v1/transactions/quotes`, `GET/POST /v1/transactions`, `GET /v1/transactions/{id}`, `POST /v1/transactions/{id}/cancel`, `GET /v1/transactions/{id}/receipt` |
| Security | `GET /v1/security/sessions`, `DELETE /v1/security/sessions/{id}`, `GET /v1/security/events` |
| Engineering Lab | `GET /v1/lab/overview`, `/events`, `/evals`, `POST /v1/lab/evals` |
| Operations | `GET /health/live`, `GET /health/ready`, `GET /openapi.json` |

JSON field names are camelCase. Monetary values are integer minor units plus an ISO currency code; timestamps are UTC ISO 8601 strings. The server controls case status (`open`, `in_progress`, `waiting_for_customer`, `resolved`).

## Session behavior

1. Login returns the short-lived access token and establishes refresh state.
2. Native securely stores the refresh token; web receives an HttpOnly cookie and cannot read it from JavaScript.
3. A `401` causes one coordinated refresh attempt. Concurrent failed requests wait for that attempt instead of each rotating the session.
4. Successful rotation invalidates the prior refresh session. Failed refresh clears local session state and returns to login.
5. Access tokens carry their refresh-session identifier. Revoking that session invalidates both access and refresh use immediately.
6. Protected writes use `POST /v1/auth/step-up` with `{ pin, purpose, resourceId }`. The returned token is bound to the current session and exact quote/session, expires after five minutes, and succeeds only once.

All customer resources require bearer authentication. A resource owned by another customer is not disclosed; authorization tests cover that boundary.

## Action Center and simulations

`GET /v1/action-center` derives its ordered items from unacknowledged documents and notices, pending sandbox transactions, and active support cases. The API returns an action path and high/medium/low priority; the client does not maintain a second static task list.

Product simulation requests are discriminated by `kind`: `mortgageRateChange`, `mortgageExtraPayment`, `creditRepayment`, or `savingsGoal`. The backend validates the kind against the owned product and returns baseline, projected, difference, inputs, and assumptions. Simulations are deterministic read-only calculations and never mutate a product.

## Sandbox transaction contract

The transaction API operates only on fictional seeded products:

1. `POST /v1/transactions/quotes` validates ownership, product pairing, amount, available balance, outstanding debt, and the server-enforced cumulative daily sandbox limit. Completed and pending customer transfers count toward that limit; excess returns `daily_limit_exceeded`.
2. The customer obtains a transaction-purpose step-up token bound to that quote.
3. `POST /v1/transactions` requires both `Idempotency-Key` and `X-Step-Up-Token`.
4. `ownProductTransfer` completes immediately from savings to credit, updates both demo balances, writes equal debit/credit ledger entries, and creates an authenticated PDF receipt.
5. `mortgageExtraPayment` is scheduled for the next banking day, remains pending without changing balances, and can be cancelled until processing.

Repeating the same idempotency key and quote returns the original transaction without another balance change. Reusing a key with a different quote returns `409 idempotency_conflict`; reusing or mis-scoping a step-up token is rejected. Pending work and evaluation activity are represented in the persisted outbox rather than inferred by the UI.

## Error contract

Every handled failure uses:

```json
{
  "code": "validation_error",
  "message": "Check the highlighted fields.",
  "fieldErrors": {
    "description": ["Describe the issue in at least a few words."]
  },
  "requestId": "request-correlation-id"
}
```

`fieldErrors` is omitted when there is no field-level action. Clients display safe `message` text and retain `requestId` for support; server exceptions and secrets never cross the boundary.

## AI assistance contract

`POST /v1/support/assist` accepts the case description and returns:

```json
{
  "categoryId": "category-id",
  "summary": "Editable summary",
  "confidence": 0.86,
  "mode": "fallback"
}
```

`mode` identifies the successful provider (`ollama`, `google`, or `fallback`). Provider output is accepted only after schema validation within the configured deadline; unavailable providers, missing credentials, timeout, rate limiting, transport failure, or invalid output advance the ordered chain. Deterministic fallback is always last. The caller must still review and submit the separate `POST /v1/cases` request.

Ollama is local-first and requires no cloud credential. Google Gemma is skipped unless `GOOGLE_GEMMA_API_KEY` (or its `GEMINI_API_KEY` alias) is configured. Repeated provider failures open an in-process circuit temporarily so a degraded provider does not slow every customer request.

### AI evaluation contract

`make ai-eval` runs the offline suite with forced fallback and no provider calls. It checks five support categories, a grounded document answer with a citation, refusal when the document has insufficient evidence, and PII redaction. The command prints one JSON report and returns success only when every required check passes. `AI_EVAL_SUITE=provider` is an explicit live opt-in and is never used by standard verification or CI.

### Grounded document explanations

`POST /v1/documents/{id}/explanations` ranks only chunks owned by the requested document. Its response contains `answer`, `safetyState`, `confidence`, `mode`, `requestId`, and citations with chunk ID, page, section, and an exact excerpt. Provider output cannot cite an unknown chunk: invalid citations fall back to the tested extractive path. If the stored passages do not support the question, the API returns `insufficientEvidence` with no citation instead of inventing an answer.

`GET /v1/documents/{id}/acknowledgement-receipt` is available only after acknowledgement. The generated PDF records a deterministic receipt ID, UTC time, customer, document title, and SHA-256 of the exact protected PDF bytes.

## Engineering Lab contract

The authenticated, demo-only Lab reads real state rather than fabricated metrics. Overview reports provider readiness, persisted outbox counts, evaluation totals/pass rate, and capabilities. Events are derived from audit/outbox records. Evaluation runs are persisted with suite, actual provider, status, score, duration, checks/results, and timestamp. Standard verification always uses the offline suite; provider evaluation is an explicit action.

## Idempotency and auditability

Read and acknowledgement endpoints are safe to repeat and converge on the same state. Case creation/message writes use the backend's idempotency protection where supplied by the client, while transaction creation requires it. Security- and customer-significant changes append an audit event with actor, action, target, UTC time, and request ID. Ledger, receipt, outbox, and evaluation rows provide inspectable demo evidence; they are not presented as a production accounting or compliance record.
