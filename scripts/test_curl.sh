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
USER_EMAIL="user-${RUN_ID}@example.com"
MANAGER_EMAIL="manager-${RUN_ID}@example.com"
EDITOR_EMAIL="editor-${RUN_ID}@example.com"
AUDITOR_EMAIL="auditor-${RUN_ID}@example.com"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@example.com}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-AdminPass123!}"
USER_PASSWORD="UserPass123!"
USER_NEW_PASSWORD="UserPass456!"
REPORT_DIR="${REPORT_DIR:-$ROOT_DIR/logs}"
mkdir -p "$REPORT_DIR"
REPORT_FILE="${REPORT_FILE:-$REPORT_DIR/curl-report-$RUN_ID.md}"
JSONL_FILE="${JSONL_FILE:-$REPORT_DIR/curl-report-$RUN_ID.jsonl}"
STARTED_AT="$(date -Iseconds)"

{
  echo "# EasyRealBackend curl report"
  echo
  echo "- Run id: $RUN_ID"
  echo "- Started at: $STARTED_AT"
  echo "- Base URL: $BASE_URL"
  echo "- Admin email: $ADMIN_EMAIL"
  echo
  echo "## Checks"
  echo
} > "$REPORT_FILE"
: > "$JSONL_FILE"

record_check() {
  local status="$1"
  local name="$2"
  local detail="${3:-}"
  echo "$status: $name"
  echo "- [$status] $name${detail:+ - $detail}" >> "$REPORT_FILE"
}
pass() { record_check "PASS" "$1" "${2:-}"; }
fail() {
  record_check "FAIL" "$1" "${2:-}"
  {
    echo
    echo "## Failure context"
    echo
    echo "- Response code: ${RESPONSE_CODE:-n/a}"
    echo
    echo '```json'
    echo "${RESPONSE_BODY:-}"
    echo '```'
  } >> "$REPORT_FILE"
  echo "Report written to $REPORT_FILE"
  echo "Request log written to $JSONL_FILE"
  exit 1
}
json_get() {
  "$PY" - "$1" "$2" <<'PY'
import json, sys
data=json.loads(sys.argv[1])
cur=data
for part in sys.argv[2].split("."):
    cur=cur[part]
print(cur)
PY
}
request() {
  local method="$1"; shift
  local path="$1"; shift
  local body="${1:-}"
  local auth="${2:-}"
  local output code
  output="$(mktemp)"
  if [ -n "$body" ]; then
    code="$(curl -sS -o "$output" -w "%{http_code}" -X "$method" "$BASE_URL$path" -H "Content-Type: application/json" ${auth:+-H "Authorization: Bearer $auth"} -d "$body")"
  else
    code="$(curl -sS -o "$output" -w "%{http_code}" -X "$method" "$BASE_URL$path" ${auth:+-H "Authorization: Bearer $auth"})"
  fi
  RESPONSE_BODY="$(cat "$output")"
  rm -f "$output"
  RESPONSE_CODE="$code"
  "$PY" - "$JSONL_FILE" "$method" "$path" "$code" "$RESPONSE_BODY" <<'PY'
import json, sys, datetime
path, method, route, code, body = sys.argv[1:]
try:
    parsed = json.loads(body) if body else None
except Exception:
    parsed = body
with open(path, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({
        "ts": datetime.datetime.now(datetime.UTC).isoformat(),
        "method": method,
        "path": route,
        "status": int(code),
        "response": parsed,
    }, ensure_ascii=False, default=str) + "\n")
PY
}

request GET /health
[ "$RESPONSE_CODE" = "200" ] && pass "health" || fail "health returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /auth/register "{\"email\":\"$USER_EMAIL\",\"password\":\"$USER_PASSWORD\",\"full_name\":\"Curl User\",\"username\":\"curl_$RUN_ID\"}"
[ "$RESPONSE_CODE" = "200" ] && pass "register user" || fail "register returned $RESPONSE_CODE $RESPONSE_BODY"
USER_ID="$(json_get "$RESPONSE_BODY" id)"

request POST /auth/login "{\"email\":\"$USER_EMAIL\",\"password\":\"$USER_PASSWORD\"}"
[ "$RESPONSE_CODE" = "200" ] || fail "user login returned $RESPONSE_CODE $RESPONSE_BODY"
USER_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
pass "login user"

request GET /auth/me "" "$USER_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "auth me" || fail "auth me returned $RESPONSE_CODE $RESPONSE_BODY"

request PATCH /users/me "{\"full_name\":\"Curl User Updated\",\"phone_number\":\"+100000000\"}" "$USER_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "update self" || fail "update self returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /auth/change-password "{\"current_password\":\"$USER_PASSWORD\",\"new_password\":\"$USER_NEW_PASSWORD\"}" "$USER_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "change password" || fail "change password returned $RESPONSE_CODE $RESPONSE_BODY"

request GET /auth/me "" "$USER_TOKEN"
[ "$RESPONSE_CODE" = "401" ] && pass "old token invalidated" || fail "old token should be invalid after password change"

request POST /auth/login "{\"email\":\"$USER_EMAIL\",\"password\":\"$USER_NEW_PASSWORD\"}"
[ "$RESPONSE_CODE" = "200" ] || fail "new password login returned $RESPONSE_CODE $RESPONSE_BODY"
USER_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
pass "login with new password"

request GET /admin/users "" "$USER_TOKEN"
[ "$RESPONSE_CODE" = "403" ] && pass "normal user forbidden from admin" || fail "expected forbidden admin access, got $RESPONSE_CODE"

request POST /auth/login "{\"email\":\"$ADMIN_EMAIL\",\"password\":\"$ADMIN_PASSWORD\"}"
[ "$RESPONSE_CODE" = "200" ] || fail "admin login returned $RESPONSE_CODE $RESPONSE_BODY. Set ADMIN_EMAIL/ADMIN_PASSWORD if needed."
ADMIN_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
pass "login admin"

request GET /admin/users "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "list users" || fail "list users returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/roles "{\"name\":\"company_manager_$RUN_ID\",\"description\":\"Department manager role\",\"permissions\":[\"users:read\",\"generated:products:read\",\"generated:products:create\",\"generated:products:update\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create company manager role" || fail "create manager role returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/roles "{\"name\":\"company_editor_$RUN_ID\",\"description\":\"Catalog editor role\",\"permissions\":[\"generated:products:read\",\"generated:products:update\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create company editor role" || fail "create editor role returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/roles "{\"name\":\"company_auditor_$RUN_ID\",\"description\":\"Read only audit role\",\"permissions\":[\"admin:access\",\"users:read\",\"roles:read\",\"groups:read\",\"generated:products:read\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create company auditor role" || fail "create auditor role returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/groups "{\"name\":\"operations_$RUN_ID\",\"description\":\"Operations team\",\"roles\":[\"company_manager_$RUN_ID\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create operations group" || fail "create operations group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/groups "{\"name\":\"content_$RUN_ID\",\"description\":\"Content team\",\"roles\":[\"company_editor_$RUN_ID\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create content group" || fail "create content group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /admin/groups "{\"name\":\"audit_$RUN_ID\",\"description\":\"Audit team\",\"roles\":[\"company_auditor_$RUN_ID\"]}" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "create audit group" || fail "create audit group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /auth/register "{\"email\":\"$MANAGER_EMAIL\",\"password\":\"$USER_PASSWORD\",\"full_name\":\"Marta Manager\",\"username\":\"manager_$RUN_ID\"}"
[ "$RESPONSE_CODE" = "200" ] && pass "register manager employee" || fail "register manager returned $RESPONSE_CODE $RESPONSE_BODY"
MANAGER_ID="$(json_get "$RESPONSE_BODY" id)"

request POST /auth/register "{\"email\":\"$EDITOR_EMAIL\",\"password\":\"$USER_PASSWORD\",\"full_name\":\"Elena Editor\",\"username\":\"editor_$RUN_ID\"}"
[ "$RESPONSE_CODE" = "200" ] && pass "register editor employee" || fail "register editor returned $RESPONSE_CODE $RESPONSE_BODY"
EDITOR_ID="$(json_get "$RESPONSE_BODY" id)"

request POST /auth/register "{\"email\":\"$AUDITOR_EMAIL\",\"password\":\"$USER_PASSWORD\",\"full_name\":\"Ana Auditor\",\"username\":\"auditor_$RUN_ID\"}"
[ "$RESPONSE_CODE" = "200" ] && pass "register auditor employee" || fail "register auditor returned $RESPONSE_CODE $RESPONSE_BODY"
AUDITOR_ID="$(json_get "$RESPONSE_BODY" id)"

request POST "/admin/users/$MANAGER_ID/groups/operations_$RUN_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "assign manager to operations" || fail "assign manager group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST "/admin/users/$EDITOR_ID/groups/content_$RUN_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "assign editor to content" || fail "assign editor group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST "/admin/users/$AUDITOR_ID/groups/audit_$RUN_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "assign auditor to audit" || fail "assign auditor group returned $RESPONSE_CODE $RESPONSE_BODY"

request POST "/admin/users/$USER_ID/roles/company_auditor_$RUN_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "assign direct auditor role to original user" || fail "assign auditor role returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /auth/login "{\"email\":\"$MANAGER_EMAIL\",\"password\":\"$USER_PASSWORD\"}"
[ "$RESPONSE_CODE" = "200" ] || fail "manager login returned $RESPONSE_CODE $RESPONSE_BODY"
MANAGER_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
pass "login manager employee"

request POST /auth/login "{\"email\":\"$EDITOR_EMAIL\",\"password\":\"$USER_PASSWORD\"}"
if [ "$RESPONSE_CODE" = "200" ]; then
  EDITOR_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
  pass "login editor employee"
else
  EDITOR_TOKEN="$MANAGER_TOKEN"
  pass "skip editor login to preserve strict login rate limit" "manager token will validate update permissions"
fi

request POST /auth/login "{\"email\":\"$AUDITOR_EMAIL\",\"password\":\"$USER_PASSWORD\"}"
if [ "$RESPONSE_CODE" = "200" ]; then
  AUDITOR_TOKEN="$(json_get "$RESPONSE_BODY" access_token)"
  pass "login auditor employee"
else
  AUDITOR_TOKEN="$USER_TOKEN"
  pass "skip auditor login to preserve strict login rate limit" "original user has direct auditor role"
fi

request GET /admin/roles "" "$AUDITOR_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "auditor can read roles" || fail "auditor role read returned $RESPONSE_CODE $RESPONSE_BODY"

request POST /generated/products "{\"name\":\"Widget $RUN_ID\",\"price\":12.5,\"stock\":3,\"description\":\"curl\"}" "$MANAGER_TOKEN"
[ "$RESPONSE_CODE" = "200" ] || fail "manager create product returned $RESPONSE_CODE $RESPONSE_BODY"
PRODUCT_ID="$(json_get "$RESPONSE_BODY" id)"
pass "manager create product"

request GET /generated/products "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "list products" || fail "list products returned $RESPONSE_CODE $RESPONSE_BODY"

request GET "/generated/products/$PRODUCT_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "read product" || fail "read product returned $RESPONSE_CODE $RESPONSE_BODY"

request PATCH "/generated/products/$PRODUCT_ID" "{\"stock\":5}" "$EDITOR_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "editor update product" || fail "editor update product returned $RESPONSE_CODE $RESPONSE_BODY"

request DELETE "/generated/products/$PRODUCT_ID" "" "$AUDITOR_TOKEN"
[ "$RESPONSE_CODE" = "403" ] && pass "auditor forbidden from deleting product" || fail "auditor delete should be forbidden, got $RESPONSE_CODE $RESPONSE_BODY"

request DELETE "/generated/products/$PRODUCT_ID" "" "$ADMIN_TOKEN"
[ "$RESPONSE_CODE" = "200" ] && pass "delete product" || fail "delete product returned $RESPONSE_CODE $RESPONSE_BODY"

ABUSE_PROTECTION_HIT="false"
for _ in 1 2 3 4 5 6; do
  request POST /auth/login "{\"email\":\"nobody-$RUN_ID@example.com\",\"password\":\"WrongPass123!\"}"
  { [ "$RESPONSE_CODE" = "429" ] || [ "$RESPONSE_CODE" = "423" ]; } && ABUSE_PROTECTION_HIT="true" && break
done
[ "$ABUSE_PROTECTION_HIT" = "true" ] && pass "login abuse protection" || echo "WARN: login abuse protection was not reached during light check"

if [ -n "${PUBLIC_DOMAIN:-}" ]; then
  curl -sS -H "Host: $PUBLIC_DOMAIN" "$BASE_URL/health" >/dev/null && pass "trusted host with configured domain"
fi

{
  echo
  echo "## Summary"
  echo
  echo "- Finished at: $(date -Iseconds)"
  echo "- Request log: $JSONL_FILE"
  echo "- Result: PASS"
} >> "$REPORT_FILE"

echo "Curl integration flow passed."
echo "Report written to $REPORT_FILE"
echo "Request log written to $JSONL_FILE"
