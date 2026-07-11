# Architecture

Tomorrow is a thin Expo client over a mobile Backend-for-Frontend (BFF). The client owns presentation and local session coordination; the API owns authorization, aggregation, persistence, auditability, sandbox transaction rules, and provider integration.

```mermaid
flowchart LR
    U["Existing customer"] --> M["Expo app: iOS, Android, web"]
    M -->|"HTTPS + short access token"| B["FastAPI mobile BFF"]
    B --> AU["Auth, step-up, sessions, audit"]
    B --> AC["Dashboard + Action Center"]
    B --> AD["Customer, product, content, notice, case adapters"]
    B --> TX["Sandbox quotes, transactions, ledger, receipts"]
    B --> DI["Document chunks + grounded retrieval"]
    AU & AC & AD & TX & DI --> DB[("SQLite demo / PostgreSQL deployment")]
    TX --> OB["Persisted outbox"]
    B --> R["Ordered AI provider router"]
    R --> O["Local Ollama + Gemma"]
    R -->|"approved credential only"| G["Google-hosted Gemma"]
    R -->|"timeout, invalid output, or unavailable"| F["Deterministic fallback"]
    DI --> R
    L["Demo-only Engineering Lab"] --> DB
    L --> OB
```

## Responsibilities

### Expo client

- Expo Router provides native and responsive-web navigation; TanStack Query owns server state, retry coordination, and invalidation.
- SecureStore holds native refresh material. Web uses the backend's Secure/HttpOnly cookie and keeps the access token only in runtime memory.
- OpenAPI generates the TypeScript contract; CI rejects drift.
- The UI renders Action Center, simulation, security, transaction, citation, receipt, and Lab state returned by the API. It does not invent successful state locally.
- Authenticated PDFs use a temporary object URL on web and FileSystem plus the operating-system share sheet on native.

### Mobile BFF

- Verifies customer ownership for every product, document, notice, case, quote, transaction, receipt, and session.
- Aggregates dashboard and Action Center responses so internal service topology does not leak into the app.
- Uses integer minor units for money, UTC timestamps, and one request-correlated error shape: `{ code, message, fieldErrors?, requestId }`.
- Rotates refresh sessions and rejects replaced, revoked, expired, or cross-customer state. Protected actions require a five-minute step-up token bound to the current session, purpose, and exact resource; successful use consumes it.
- Keeps simulations read-only. Fictional transfers require a validated quote, cumulative daily-limit check, and idempotency key; immediate transfers persist equal debit/credit ledger amounts and a receipt, while mortgage extras persist an explicit next-banking-day schedule and cancellable pending state.
- Persists read/acknowledgement/support/security/transaction activity and audit records. Outbox rows make deferred demo work inspectable and retryable rather than hidden in an HTTP request.
- Ranks only chunks from the owned document for explanations. It validates citations and returns `insufficientEvidence` rather than answering beyond those passages.
- Redacts sensitive patterns before configured provider calls, validates every structured result with Pydantic, opens a short circuit after repeated provider failures, and retains deterministic fallback.

### Adapters and future internal systems

The demo adapters implement customer, product, document, notice, and case boundaries against SQLAlchemy. Production replaces them with the client's authenticated APIs. The sandbox transaction engine is not an adapter for a real ledger: it is an isolated demonstration that must be replaced as a unit by approved payment/core-banking orchestration.

## Protected sandbox transaction

```mermaid
sequenceDiagram
    actor Customer
    participant App
    participant BFF
    participant DB

    Customer->>App: Enter fictional amount
    App->>BFF: POST /transactions/quotes
    BFF->>DB: Validate ownership, balance, pair, limits
    BFF-->>App: Quote + schedule + requiresStepUp
    App->>BFF: POST /auth/step-up with PIN, purpose, quoteId
    BFF->>DB: Persist session/resource-bound grant
    BFF-->>App: One-use stepUpToken
    App->>BFF: POST /transactions with idempotency key
    BFF->>DB: Consume grant; persist transaction
    alt Immediate savings-to-credit transfer
        BFF->>DB: Update demo balances; balanced ledger; PDF receipt
    else Mortgage extra payment
        BFF->>DB: Persist pending next-banking-day action and outbox event
    end
    BFF-->>App: Authoritative transaction state
```

The unique customer/idempotency constraint prevents a replay from applying twice. A reused key with different semantics is a conflict. Cancellation is allowed only while a mortgage extra payment is pending.

## Grounded document explanation

```mermaid
sequenceDiagram
    actor Customer
    participant App
    participant BFF
    participant DB
    participant AI as "Ollama, Google, or fallback"

    Customer->>App: Ask about an owned document
    App->>BFF: POST /documents/{id}/explanations
    BFF->>DB: Load only chunks for owned document
    BFF->>BFF: Rank passages and redact question
    BFF->>AI: Question + bounded passages + allowed chunk IDs
    AI-->>BFF: Structured answer + citation IDs
    BFF->>BFF: Validate citation IDs and evidence
    BFF-->>App: Answer, excerpts, safetyState, confidence, mode
```

An unknown citation triggers the extractive fallback. No relevant passage produces `insufficientEvidence` and no citations. Acknowledgement receipt generation separately binds the customer and UTC acknowledgement to the SHA-256 of the exact PDF bytes.

## Engineering Lab

The Lab is authenticated and limited to the fictional demo customer. Overview reads provider configuration plus real outbox/evaluation counts. Events come from audit/outbox records, and evaluation runs persist their suite, actual provider, checks, duration, score, and status. It is an interview observability surface, not a customer-facing production console.

## Deployment shape

- Local rehearsal defaults to SQLite; Docker Compose and CI exercise PostgreSQL 16.
- Render hosts the API and PostgreSQL in Frankfurt; the Expo static site is distributed through Render's CDN.
- Alembic runs before API deployment. Seed data is deterministic and idempotent.
- Liveness proves the process can answer; readiness also verifies the database.
- Standard verification forces offline fallback. Live provider evaluation is an explicit opt-in and is never required for the customer journey.
