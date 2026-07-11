#!/usr/bin/env sh
set -eu

OPENAPI_URL="${OPENAPI_URL:-http://127.0.0.1:8000/openapi.json}"
TEMP_FILE="$(mktemp)"
trap 'rm -f "$TEMP_FILE"' EXIT
npx openapi-typescript "$OPENAPI_URL" -o "$TEMP_FILE"
diff -u src/api/schema.generated.ts "$TEMP_FILE"
