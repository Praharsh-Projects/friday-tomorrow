# friday / tomorrow

An unofficial interview concept for the first useful release of a Swedish fintech self-service app. It demonstrates a focused customer journey—secure access, product overview, documents, important notices, and support cases—without pretending to be a complete bank.

> **Concept status:** fictional data, not affiliated with Friday or its client, and not intended for real financial information.

## What is real in the demo

- Login sessions are issued and rotated by FastAPI; the demo PIN is Argon2-hashed at rest.
- Action Center ranks required documents, notices, pending transactions, and customer cases from live persisted state.
- Products, acknowledgements, notice read state, preferences, cases, replies, sandbox transactions, ledger entries, receipts, and audit events persist in the database.
- PDFs are fetched through an authenticated endpoint and opened with the platform-native web/download path.
- Document explanations are grounded in stored document chunks, return exact citations, and refuse unsupported questions; acknowledgement receipts bind the customer, timestamp, and document hash in a real PDF.
- Both fictional transaction types require a short-lived, resource-bound, single-use PIN step-up grant. Immediate transfers write balanced ledger entries; scheduled mortgage extras remain cancellable while pending.
- Security Center exposes signed-in sessions and significant account events. Revoking a session invalidates its access and refresh state.
- Support assistance follows an explicit provider chain: local Ollama Gemma, optional Google-hosted Gemma, then deterministic fallback. The suggestion always remains editable before case creation.
- The demo-only Engineering Lab reports provider configuration, outbox state, audit-backed events, and persisted AI evaluation results.
- The TypeScript API schema is generated from FastAPI OpenAPI and checked in CI.
- Swedish and English use the same product flows and persisted preference.

See [architecture](docs/architecture.md), [requirements traceability](docs/requirements-traceability.md), and [production boundaries](docs/production-boundaries.md) for the design rationale.

## Public interview demo

- Web app: [friday-tomorrow-web.onrender.com](https://friday-tomorrow-web.onrender.com)
- API readiness: [friday-tomorrow-api.onrender.com/health/ready](https://friday-tomorrow-api.onrender.com/health/ready)
- EAS project: [@praharsh11/friday-tomorrow](https://expo.dev/accounts/praharsh11/projects/friday-tomorrow)

Render's free API instance can take roughly a minute to wake after inactivity. The web app remains available while the API wakes and will recover when retried.

## Run the complete demo

Prerequisites: Python 3.12+, Node.js 22+, npm, and (only for the container gate) Docker Compose.

```bash
make bootstrap
make demo
```

Open [http://127.0.0.1:8081](http://127.0.0.1:8081) and sign in with:

```text
Email: demo@tomorrow.se
PIN:   1978
```

`make demo` migrates and resets the local SQLite data before starting the API and Expo web process. Stop both with `Ctrl+C`. Use `make demo-reset` between rehearsals when the servers are stopped.

Useful alternatives:

```bash
make demo-api       # FastAPI only; docs at http://127.0.0.1:8000/docs
make demo-web       # Expo web only
make demo-lite      # Production web export + forced offline fallback; no AI provider required
make compose-demo   # PostgreSQL + API + Expo web in containers
```

For a native rehearsal, leave `make demo-api` running, then use `npm run ios` or `npm run android` from `mobile/`. A physical device needs `EXPO_PUBLIC_API_URL` set to the computer's LAN address rather than `127.0.0.1`.

Hosted native previews use the API URL from `mobile/eas.json`:

```bash
cd mobile
npx eas-cli build --profile preview --platform android  # installable Android APK
npx eas-cli build --profile preview --platform ios      # physical iOS; Apple signing required
npx eas-cli build --profile preview-simulator --platform ios
```

The simulator profile is credential-free and is intended for the included iOS simulator smoke test. Physical iOS internal distribution still requires an Apple Developer team and registered device.

## Verify before the interview

```bash
make verify
```

This runs Python linting, typing, migrations and tests; the deterministic offline AI evaluation; mobile linting, type checking, tests, Expo Doctor and production web export; OpenAPI client drift detection; the seeded Playwright journey; and the API container readiness gate. The backend suite covers resource-bound step-up, session revocation, transaction idempotency, balanced ledgers, cancellation, receipt PDFs, grounded citations, acknowledgement receipts, Action Center ordering, and persisted Lab state. CI also migrates and exercises the HTTP journey against PostgreSQL. The container check reports a clear skip on machines without Docker, while CI always provides Docker and enforces it.

The native smoke flow is in `maestro/tomorrow-smoke.yaml`:

```bash
maestro test maestro/tomorrow-smoke.yaml
```

## Configuration

`make bootstrap` creates `.env` from `.env.example` if needed. The defaults are disposable local-demo values. Important variables:

| Variable | Purpose |
|---|---|
| `EXPO_PUBLIC_API_URL` | API origin embedded into the Expo web/native bundle. |
| `DATABASE_URL` | SQLite locally or PostgreSQL in deployment. |
| `CORS_ORIGINS` | Exact comma-separated browser origins allowed by FastAPI. |
| `JWT_SECRET` | Session signing secret; generated by Render in deployment. |
| `COOKIE_SECURE` | Must be `true` behind production HTTPS. |
| `COOKIE_SAMESITE` | `lax` locally; `none` with secure cookies for the separate Render origins. |
| `AI_PROVIDER_ORDER` | Ordered providers; local default is `ollama,google,fallback`. |
| `AI_TIMEOUT_SECONDS` | Per-provider deadline before the chain continues. |
| `OLLAMA_BASE_URL` | Local Ollama API, defaulting to `http://127.0.0.1:11434`. |
| `OLLAMA_MODEL` / `OLLAMA_EMBED_MODEL` | Local Gemma generation and embedding model tags. |
| `GOOGLE_GEMMA_API_KEY` | Optional Google provider credential; `GEMINI_API_KEY` is accepted as an alias. |
| `GOOGLE_GEMMA_MODEL` | Hosted Gemma model identifier. |

Never place production secrets in an `EXPO_PUBLIC_` variable: Expo embeds those values in client bundles.

### Optional local AI

The app is complete without an AI provider: every assist request can use the tested deterministic fallback. To exercise local Gemma, install and start [Ollama](https://ollama.com/download), then run:

```bash
make ai-bootstrap  # health-check Ollama and pull both configured models
make ai-eval       # deterministic offline quality gate; JSON result, no provider calls
```

The default evaluation is deliberately offline and deterministic. It emits JSON with the suite, provider, score, status, duration, and individual checks, and exits nonzero on a failed gate. `make ai-eval AI_EVAL_SUITE=provider` explicitly exercises the configured provider chain and reports the provider used; run it only after local models are ready and any external provider use is approved.

## Deployment

`render.yaml` defines three resources:

1. a globally cached Expo static site built from `mobile/dist`;
2. a Frankfurt FastAPI service that runs Alembic before deployment and exposes `/health/ready`;
3. a private-network-only Frankfurt PostgreSQL database.

The Blueprint assumes this `friday-tomorrow` directory is the repository root. Render service names determine the two `onrender.com` origins currently recorded in `render.yaml`; if Render assigns different names, update both `EXPO_PUBLIC_API_URL` and `CORS_ORIGINS` before the first public rehearsal. Hosted deployment defaults to `google,fallback` because the Blueprint does not operate an Ollama service. Add `GOOGLE_GEMMA_API_KEY` in the Render dashboard only after provider/privacy approval; without it the deployed app uses deterministic fallback.

The static output and Blueprint layout follow the [Expo web export guidance](https://docs.expo.dev/deploy/web/) and [Render Blueprint reference](https://render.com/docs/blueprint-spec).

## Interview material

- [Seven-minute demo script](docs/demo-script.md)
- [Requirements traceability](docs/requirements-traceability.md)
- [Architecture and data flow](docs/architecture.md)
- [API integration notes](docs/api.md)
- [Production boundary and next steps](docs/production-boundaries.md)
