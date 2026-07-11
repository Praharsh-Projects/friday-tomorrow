# Production boundary

Tomorrow is a functioning product concept, not production banking software. It proves product judgment, delivery mechanics, integration boundaries, and complete fictional customer journeys without claiming regulatory or operational readiness.

## Safe in this concept

- Local or isolated interview use with deterministic fictional Swedish customer, product, document, and transaction data.
- Short-lived demo authentication, rotated/revocable sessions, database ownership checks, exact CORS origins, and protected PDFs.
- Resource-bound, one-use PIN step-up plus server-enforced pair, balance, outstanding-debt, amount, and cumulative daily checks around a sandbox transaction.
- Balanced demo ledger records, idempotent confirmation, pending cancellation, receipts, audit events, and outbox state that affect no external system.
- Support assistance on redacted customer text and grounded document explanation on bounded stored passages, with validated structured output and deterministic fallback.
- An authenticated Engineering Lab limited to the fictional demo customer.

## Replace or validate before a real launch

| Concept component | Production replacement / validation |
|---|---|
| Email + four-digit PIN | Client identity provider, BankID/strong customer authentication, device binding, recovery, fraud controls, and security review. |
| Demo PIN step-up grants | BankID transaction signing or approved SCA with signed transaction details, anti-replay, risk-based policy, and auditable consent evidence. |
| SQL demo adapters | Authenticated client APIs, service identities, explicit contracts, timeouts/circuit breakers, ownership guarantees, and operational versioning. |
| Sandbox quote/transaction engine | Approved core-banking/payment orchestration with authoritative balances, configurable limits, sanctions/fraud controls, reservation, settlement, reconciliation, reversals, double-entry accounting, and consumer disclosures. |
| Demo ledger and PDF receipts | Authoritative finance ledger, immutable journal/receipt identifiers, corrections policy, retention, reconciliation, accounting ownership, and legal review. |
| In-process outbox workflow | Transactional outbox with durable queue/worker, locking, retry/backoff, idempotent consumers, dead-letter handling, alerting, replay controls, and runbooks. |
| Seeded document chunks and PDFs | Approved content/document system with access policy, malware scanning, legal versioning, retention, signed delivery evidence, and reliable page/chunk provenance. |
| Document acknowledgement receipt | Legally reviewed evidence model, trusted timestamping/signature as required, immutable storage, retention, and dispute process. |
| Demo cases | Client CRM/case platform, staff authorization, SLA routing, notification policy, and immutable operational history. |
| Basic audit/security events | Central tamper-evident security logging, retention, SIEM alerts, privileged-access review, and incident response. |
| Single API instance | Managed secrets and key rotation, WAF/rate controls, telemetry, backups/restore drills, availability targets, dependency scanning, and capacity tests. |
| Local Ollama route | Approved infrastructure capacity, model provenance/license and integrity review, patching, isolation, monitoring, evaluations, and a named operating owner. |
| Optional Google Gemma route | DPIA/legal/vendor approval, processing region and retention controls, key management, DLP, evaluation/abuse monitoring, and customer disclosure. |
| Engineering Lab | Remove from customer builds or protect with server-side employee roles, separate operational authorization, data minimization, and security review. |
| Swedish/English copy | Compliance, legal, accessibility, plain-language, and customer-support review. |

## AI and document guardrails

AI never approves credit, changes a product, confirms a transaction, or submits a support case. Support output remains editable. Sensitive patterns are redacted before provider calls; balances, document bytes, existing messages, identity attributes, credentials, and tokens are not added to support classification.

Document explanations use only ranked chunks belonging to the authenticated customer's requested document. Unknown citation IDs are rejected, and insufficient evidence returns a refusal without citations. These controls reduce hallucination risk but do not replace content-owner review, model evaluation, privacy approval, accessibility testing, or a customer escalation route.

Provider failure degrades to deterministic behavior rather than blocking support or document access. Live provider evaluation is opt-in; standard verification is offline.

## Sandbox transaction boundary

The transaction screens are intentionally more rigorous than static UI: they require server quotes, a one-use resource-bound confirmation, an idempotency key, ownership/balance/debt and cumulative daily checks, and authoritative server state. Nevertheless, they move only fictional database values. There is no BankID transaction signature, payment rail, account reservation, settlement, reconciliation, fraud service, sanctions screening, chargeback, tax/accounting integration, or real receipt obligation.

## Launch gates

Before production, require threat modelling and penetration testing; WCAG 2.2 AA audit; privacy impact assessment; legal, risk, security and compliance approval; store review; signed builds; dependency/container/SBOM scanning; telemetry and alerting; recovery/reconciliation exercises; model and prompt evaluations; and staged rollout with named product and operational owners. These are documented openly rather than falsely implied by an interview prototype.
