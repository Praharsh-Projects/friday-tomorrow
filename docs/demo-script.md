# Seven-minute interview demo

## Before entering the room

1. Run `make bootstrap`, `make verify`, then `make demo-lite`.
2. Open `http://127.0.0.1:8081` in a clean browser window. Keep FastAPI `/docs` and the hosted web fallback in separate tabs.
3. Confirm `demo@tomorrow.se / 1978` works and use `make demo-reset` if any rehearsal state remains.

## 0:00-0:35 - Frame the decision

Say: “I treated the advert as a product brief. This is a first useful self-service release for existing customers, not an invented full bank. Every state I show is backed by the API and fictional persisted data.”

Point out `friday / tomorrow` and the unofficial-concept notice. The visual language borrows Friday's editorial clarity; the product, copy, and assets are original.

## 0:35-1:15 - Secure access and Action Center

Sign in and show Home. Point to the owned products and Action Center.

Say: “The BFF aggregates balances and ranks real outstanding work—documents, notices, pending sandbox transactions, and cases. Access tokens are short-lived, refresh sessions rotate, and protected actions need a one-use confirmation bound to the exact action.”

## 1:15-2:25 - Understand, then act safely

Open the mortgage and run a fictional extra-payment or rate-change simulation. Show baseline, projection, difference, and assumptions.

Then start an own-product transfer from savings to credit. Review the server quote, confirm with PIN step-up, and open the receipt.

Say: “Simulation is read-only. The separate transaction sandbox demonstrates the engineering controls I would expect around a real integration: ownership and balance checks, an expiring quote, resource-bound step-up, idempotency, equal debit and credit ledger amounts, and a protected receipt. It changes demo balances only—no banking rail is connected.”

If time permits, mention that a mortgage extra payment receives an explicit next-banking-day schedule and can be cancelled while pending.

## 2:25-3:25 - Documents with evidence

Open the mortgage terms and ask: “What is my current interest rate?” Show the answer and expand its page/section citation. Ask an unrelated question if rehearsed; show `insufficientEvidence` rather than a guess.

Open the authenticated PDF, acknowledge it, then open the acknowledgement receipt.

Say: “The model receives only ranked passages from this owned document. Citation IDs are validated; unsupported questions are refused. The receipt records the customer, UTC time, and SHA-256 of the exact protected PDF, so acknowledgement is not a decorative toggle.”

Open the important Inbox notice and acknowledge it to demonstrate the same persisted state pattern.

## 3:25-4:15 - Customer service and responsible AI

In Support enter: “I cannot find the updated interest condition for my savings account.” Choose **Improve draft**, review/edit the suggestion, create the case, and add a reply.

Say: “Support classification sends a redacted customer-written description and category names—never balances, documents, identity attributes, or tokens. It can try local Ollama, an approved Google provider, then deterministic fallback. AI assists a draft; it never submits, moves money, or makes a financial decision.”

## 4:15-5:00 - Security Center and language

Open Security Center. Show signed-in devices and security events; describe removing a fictional second device with a PIN confirmation. Then switch Swedish/English in Profile.

Say: “Step-up grants are bound to the current session, purpose, and target session or quote, expire in five minutes, and are consumed once. Revocation invalidates that session's access and refresh state. Language is a persisted server preference, not a visual-only switch.”

## 5:00-6:10 - Engineering Lab and verification

Open Engineering Lab from Profile. Show configured providers, real outbox counts, the latest persisted evaluation, and audit-backed events. Run the offline evaluation only if it is already rehearsed.

Say: “This demo-only view makes modern-tool experimentation inspectable. The standard evaluation is network-free and checks support categories, grounded citations, unsupported-question refusal, and redaction. OpenAPI generates the mobile contract, and CI rejects drift.”

Briefly show `make verify` output or FastAPI `/docs`: linting, typing, Alembic, auth/session boundaries, simulations, step-up scope and reuse, transaction idempotency and ledger balance, PDF receipts, citation validation, offline AI evaluation, mobile tests, production export, Playwright, PostgreSQL, and container readiness.

## 6:10-7:00 - State the production boundary

Log out.

Say: “For production I would replace email/PIN and demo step-up with the client's identity and BankID transaction signing; replace SQL adapters and the entire sandbox ledger with approved internal orchestration; add limits, fraud controls, reconciliation, privacy/compliance and accessibility review; and operate the outbox, audit, models, monitoring, and recovery under named owners.”

Close with: “My aim was to show how I would work in this role: turn an unclear starting point into focused customer value, make risky actions explicit, test the failure paths, use AI only where evidence supports it, and finish the journey.”

## Recovery if the room's network fails

- The primary rehearsal is local; `make demo-lite` forces deterministic AI fallback and needs no provider.
- If web rendering fails, use Expo Go/simulator against the same local API.
- If state has drifted, stop the servers and run `make demo-reset`, then `make demo-lite`.
- Do not debug a third-party service in the interview. Explain the provider/outbox fallback and continue with the local flow.
