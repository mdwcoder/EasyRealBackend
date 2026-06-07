#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
[ -f .env ] && set -a && source .env && set +a

BASE_URL="${API_URL:-http://${API_HOST:-127.0.0.1}:${API_PORT:-8000}}"
PY="${ROOT_DIR}/.venv/bin/python"
RUN_ID="$($PY - <<'PY'
import secrets
print(secrets.token_hex(4))
PY
)"
REPORT_DIR="${REPORT_DIR:-$ROOT_DIR/logs}"
mkdir -p "$REPORT_DIR"
REPORT_FILE="${REPORT_FILE:-$REPORT_DIR/security-report-$RUN_ID.md}"
JSONL_FILE="${JSONL_FILE:-$REPORT_DIR/security-report-$RUN_ID.jsonl}"
LOCK_EMAIL="lock-${RUN_ID}@example.com"
LOCK_PASSWORD="LockPass123!"

{
  echo "# EasyRealBackend security report"
  echo
  echo "- Run id: $RUN_ID"
  echo "- Started at: $(date -Iseconds)"
  echo "- Base URL: $BASE_URL"
  echo
  echo "## Checks"
  echo
} > "$REPORT_FILE"
: > "$JSONL_FILE"

record() {
  local status="$1"
  local name="$2"
  local detail="${3:-}"
  echo "$status: $name"
  echo "- [$status] $name${detail:+ - $detail}" >> "$REPORT_FILE"
}

fail() {
  record "FAIL" "$1" "${2:-}"
  echo "Report written to $REPORT_FILE"
  echo "Request log written to $JSONL_FILE"
  exit 1
}

request() {
  local method="$1"; shift
  local path="$1"; shift
  local body="${1:-}"
  local header="${2:-}"
  local output headers code
  output="$(mktemp)"
  headers="$(mktemp)"
  if [ -n "$body" ]; then
    code="$(curl -sS -D "$headers" -o "$output" -w "%{http_code}" -X "$method" "$BASE_URL$path" -H "Content-Type: application/json" ${header:+-H "$header"} -d "$body")"
  else
    code="$(curl -sS -D "$headers" -o "$output" -w "%{http_code}" -X "$method" "$BASE_URL$path" ${header:+-H "$header"})"
  fi
  RESPONSE_BODY="$(cat "$output")"
  RESPONSE_HEADERS="$(cat "$headers")"
  RESPONSE_CODE="$code"
  rm -f "$output" "$headers"
  "$PY" - "$JSONL_FILE" "$method" "$path" "$code" "$RESPONSE_HEADERS" "$RESPONSE_BODY" <<'PY'
import json, sys, datetime
path, method, route, code, headers, body = sys.argv[1:]
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({
        "ts": datetime.datetime.now(datetime.UTC).isoformat(),
        "method": method,
        "path": route,
        "status": int(code),
        "headers": headers.splitlines(),
        "body": body,
    }, ensure_ascii=False) + "\n")
PY
}

request_file() {
  local method="$1"; shift
  local path="$1"; shift
  local file_path="$1"; shift
  local output headers code
  output="$(mktemp)"
  headers="$(mktemp)"
  code="$(curl -sS -D "$headers" -o "$output" -w "%{http_code}" -X "$method" "$BASE_URL$path" -H "Content-Type: application/json" --data-binary "@$file_path")"
  RESPONSE_BODY="$(cat "$output")"
  RESPONSE_HEADERS="$(cat "$headers")"
  RESPONSE_CODE="$code"
  rm -f "$output" "$headers"
  "$PY" - "$JSONL_FILE" "$method" "$path" "$code" "$RESPONSE_HEADERS" "$RESPONSE_BODY" <<'PY'
import json, sys, datetime
path, method, route, code, headers, body = sys.argv[1:]
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({
        "ts": datetime.datetime.now(datetime.UTC).isoformat(),
        "method": method,
        "path": route,
        "status": int(code),
        "headers": headers.splitlines(),
        "body": body,
    }, ensure_ascii=False) + "\n")
PY
}

has_header() {
  printf '%s\n' "$RESPONSE_HEADERS" | tr -d '\r' | grep -qi "^$1:"
}

request GET /health
[ "$RESPONSE_CODE" = "200" ] || fail "health reachable before security checks" "$RESPONSE_CODE"
has_header "x-content-type-options" && record "PASS" "security header x-content-type-options" || fail "missing x-content-type-options"
has_header "x-frame-options" && record "PASS" "security header x-frame-options" || fail "missing x-frame-options"
has_header "content-security-policy" && record "PASS" "content security policy header" || fail "missing content-security-policy"
has_header "cache-control" && record "PASS" "cache-control no-store header" || fail "missing cache-control"

request GET /health "" "Host: evil.example"
[ "$RESPONSE_CODE" = "400" ] && record "PASS" "trusted host rejects evil host" || fail "trusted host should reject evil host" "$RESPONSE_CODE $RESPONSE_BODY"

request GET "/.env"
[ "$RESPONSE_CODE" = "404" ] && record "PASS" "suspicious .env path blocked" || fail ".env path should be blocked" "$RESPONSE_CODE $RESPONSE_BODY"

BIG_FILE="$(mktemp)"
"$PY" - "$BIG_FILE" <<'PY'
import sys
with open(sys.argv[1], "w", encoding="utf-8") as fh:
    fh.write('{"payload":"' + ('A' * 1200000) + '"}')
PY
request_file POST /auth/login "$BIG_FILE"
rm -f "$BIG_FILE"
[ "$RESPONSE_CODE" = "413" ] && record "PASS" "oversized request blocked" || fail "oversized request should be 413" "$RESPONSE_CODE"

request TRACE /health
[ "$RESPONSE_CODE" = "405" ] && record "PASS" "disallowed TRACE method blocked" || fail "TRACE should be blocked" "$RESPONSE_CODE"

request POST /auth/register "{\"email\":\"$LOCK_EMAIL\",\"password\":\"$LOCK_PASSWORD\",\"full_name\":\"Lock Test\",\"username\":\"lock_$RUN_ID\"}"
[ "$RESPONSE_CODE" = "200" ] && record "PASS" "lockout test user registered" || fail "could not register lockout user" "$RESPONSE_CODE $RESPONSE_BODY"

LOCKED="false"
for _ in 1 2 3 4 5 6; do
  request POST /auth/login "{\"email\":\"$LOCK_EMAIL\",\"password\":\"WrongPass123!\"}"
  if [ "$RESPONSE_CODE" = "423" ]; then
    LOCKED="true"
    break
  fi
done
[ "$LOCKED" = "true" ] && record "PASS" "login lockout after repeated failures" || fail "login lockout did not trigger" "$RESPONSE_CODE $RESPONSE_BODY"

{
  echo
  echo "## Summary"
  echo
  echo "- Finished at: $(date -Iseconds)"
  echo "- Request log: $JSONL_FILE"
  echo "- Result: PASS"
} >> "$REPORT_FILE"

echo "Security checks passed."
echo "Report written to $REPORT_FILE"
echo "Request log written to $JSONL_FILE"
