# Requirements traceability

This matrix connects the job advertisement to a demonstrable behavior and an objective verification. “Done” means the behavior is backed by an API or platform capability, not a static screen.

| Advertised need | Implemented customer value | Verification |
|---|---|---|
| First mobile app | One Expo Router codebase runs on iOS, Android, and responsive web. | Expo production export, native Maestro flow, Playwright viewport checks. |
| Secure login and authentication | Argon2-hashed PIN, short access token, rotated refresh session, logout, rate limiting, request IDs. | Backend auth/rotation/rate-limit tests; E2E login and logout. |
| Customer overview and dashboard | Aggregated greeting and owned-product summary plus an Action Center derived from required documents, notices, pending sandbox transactions, and active cases. | Dashboard/Action Center ordering and ownership tests; Playwright home assertion. |
| Loans, credits, savings | Product details expose balance, rate, availability, payment, conditions, linked documents, and read-only what-if simulations. | Product serialization/authorization/simulation tests; E2E runs a seeded mortgage scenario. |
| Documents, notices, conditions | Authenticated PDF retrieval, persisted read/acknowledgement state, grounded explanations with exact page/section citations, and a hash-bound acknowledgement receipt. | PDF ownership, citation-grounding/refusal, acknowledgement idempotency, and receipt parsing tests. |
| Announcements and important notices | Inbox, unread state, important-notice detail, and explicit acknowledgement. | Notice state/idempotency tests; E2E marks/acknowledges a seeded notice. |
| Customer service and simple cases | Category discovery, editable draft, case creation, timeline, status, and customer reply. | Case ownership/status/message tests; E2E creates and replies to a case. |
| Existing systems and APIs | BFF routes delegate to customer/product/document/notice/case adapter boundaries; generated client prevents drift. | Adapter tests and `npm run api:check` against live OpenAPI. |
| Test, improve, further develop | Unit/integration tests, production export, health checks, CI artifacts, resettable data. | `make verify` and the path-scoped GitHub Actions workflow. |
| AI and modern tools | Ordered local Ollama/optional Google Gemma assistance with bounded timeouts and deterministic fallback; a demo Engineering Lab makes provider, outbox, event, and evaluation state inspectable. | Provider-routing, invalid-output/citation, timeout, missing-credential, persisted-eval, and offline-gate tests; E2E forces fallback. |
| User-friendliness | Editorial Friday-inspired design, clear next action, Swedish/English, loading/error/empty/offline states. | Component tests, locale persistence tests, Playwright overflow/keyboard checks. |
| Secure information handling | Resource ownership checks, restricted CORS, protected document bytes, session-bound one-use step-up, session revocation, audit events, and redacted AI input. | Cross-customer, step-up scope/reuse, revoked-session, AI payload, and deployment tests. |
| Explore and improve safely | Read-only product simulations and fictional sandbox transaction journeys expose assumptions, confirmation, cancellation, cumulative daily limits, a balanced demo ledger, and receipts without connecting to banking rails. | Simulation non-mutation, quote/daily-limit validation, idempotency, ledger-balance, cancellation, outbox, and PDF-receipt tests. |
| Finished-product initiative | One-command seed/rehearsal, deployment Blueprint, architecture, boundaries, and interview script. | Clean-clone runbook and seven-minute acceptance rehearsal. |

## Explicitly outside the first release

- Real money movement, payments, withdrawals, settlement, loan applications, credit decisions, and account opening. The visible transaction flow changes fictional sandbox balances only.
- BankID, core-banking writes, production transaction signing, limits/fraud/KYC/AML, reconciliation, real customer records, push notifications, and staff case management.
- Autonomous AI decisions or unreviewed submission of AI-generated content.

These exclusions keep the concept aligned with the advert's request for clear customer value and secure basic self-service, rather than an invented full banking platform.
