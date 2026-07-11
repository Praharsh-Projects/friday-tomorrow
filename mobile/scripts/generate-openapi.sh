#!/usr/bin/env sh
set -eu

OPENAPI_URL="${OPENAPI_URL:-http://127.0.0.1:8000/openapi.json}"
npx openapi-typescript "$OPENAPI_URL" -o src/api/schema.generated.ts
