#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ask() {
  local prompt="$1"
  local default="$2"
  local value
  read -r -p "$prompt [$default]: " value
  echo "${value:-$default}"
}

yes_no() {
  local prompt="$1"
  local default="${2:-N}"
  local value
  read -r -p "$prompt [$default]: " value
  value="${value:-$default}"
  [[ "$value" =~ ^[Yy]$ ]]
}

set_env() {
  local key="$1"
  local value="$2"
  "$ROOT_DIR/.venv/bin/python" - "$key" "$value" <<'PY'
import sys
from app.utils.env import set_env_value
set_env_value(".env", sys.argv[1], sys.argv[2])
PY
}

echo "EasyRealBackend initializer"

PYTHON_BIN=""
for candidate in python3.13 python3.12 python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done
if [ -z "$PYTHON_BIN" ]; then
  echo "Python 3.11+ is required."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment in .venv"
  "$PYTHON_BIN" -m venv .venv
else
  echo "Using existing .venv"
fi

# shellcheck source=/dev/null
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  SECRET="$("$ROOT_DIR/.venv/bin/python" - <<'PY'
import secrets
print(secrets.token_urlsafe(48))
PY
)"
  set_env SECRET_KEY "$SECRET"
  echo "Created .env from .env.example with a generated SECRET_KEY"
else
  echo ".env already exists; keeping existing values"
fi

SERVICE_NAME="$(ask "Project/backend service name" "easyrealbackend")"
API_HOST="$(ask "Internal API host" "127.0.0.1")"
API_PORT="$(ask "Internal API port" "8000")"
PUBLIC_DOMAIN="$(ask "Optional public domain, blank for none" "")"
MODE="$(ask "Mode: local or vps" "local")"
BIND_PUBLIC="false"
if [ "$MODE" = "vps" ]; then
  if yes_no "Bind API to public interface 0.0.0.0? Prefer reverse proxy for production" "N"; then
    BIND_PUBLIC="true"
    API_HOST="0.0.0.0"
  fi
fi

if [[ "$API_PORT" =~ ^(80|443)$ ]]; then
  echo "Warning: ports 80/443 usually require root/capabilities or a reverse proxy. Internal port 8000 is safer."
  yes_no "Continue with privileged port $API_PORT?" "N" || API_PORT="8000"
fi

set_env SERVICE_NAME "$SERVICE_NAME"
set_env API_HOST "$API_HOST"
set_env API_PORT "$API_PORT"
set_env PUBLIC_DOMAIN "$PUBLIC_DOMAIN"
set_env APP_ENV "$MODE"
set_env BIND_PUBLIC "$BIND_PUBLIC"
if [ -n "$PUBLIC_DOMAIN" ]; then
  set_env TRUSTED_HOSTS "127.0.0.1,localhost,$PUBLIC_DOMAIN"
fi

if yes_no "Use PostgreSQL instead of the default SQLite database?" "N"; then
  PG_HOST="$(ask "PostgreSQL host" "127.0.0.1")"
  PG_PORT="$(ask "PostgreSQL port" "5432")"
  PG_DB="$(ask "PostgreSQL database name" "${SERVICE_NAME}")"
  PG_USER="$(ask "PostgreSQL application user" "${SERVICE_NAME}")"
  read -r -s -p "PostgreSQL application password: " PG_PASSWORD
  echo
  DATABASE_URL="$("$ROOT_DIR/.venv/bin/python" - "$PG_USER" "$PG_PASSWORD" "$PG_HOST" "$PG_PORT" "$PG_DB" <<'PY'
import sys
from urllib.parse import quote_plus
user, password, host, port, db = sys.argv[1:]
print(f"postgresql+psycopg://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{quote_plus(db)}")
PY
)"

  if yes_no "Create the PostgreSQL role/database automatically on this server?" "N"; then
    "$ROOT_DIR/.venv/bin/python" - "$PG_USER" "$PG_DB" <<'PY'
import re, sys
for value in sys.argv[1:]:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", value):
        raise SystemExit(f"Unsafe PostgreSQL identifier: {value}")
PY
    echo
    echo "The following PostgreSQL-level changes are about to be applied:"
    echo "- create PostgreSQL role if missing: $PG_USER"
    echo "- set password for PostgreSQL role: $PG_USER"
    echo "- create PostgreSQL database if missing: $PG_DB"
    echo "- grant database ownership/privileges to: $PG_USER"
    echo
    echo "This may require sudo to run commands as the local postgres administrator."
    if yes_no "Continue?" "N"; then
      sudo -u postgres psql -v ON_ERROR_STOP=1 -v app_user="$PG_USER" -v app_password="$PG_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'app_user', :'app_password')
WHERE NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = :'app_user') \gexec
SELECT format('ALTER ROLE %I WITH LOGIN PASSWORD %L', :'app_user', :'app_password') \gexec
SQL
      if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname = '$PG_DB'" | grep -q 1; then
        sudo -u postgres createdb -O "$PG_USER" "$PG_DB"
      fi
      sudo -u postgres psql -d "$PG_DB" -c "GRANT ALL PRIVILEGES ON DATABASE \"$PG_DB\" TO \"$PG_USER\";"
    else
      echo "Skipped PostgreSQL role/database creation. The configured database must already exist."
    fi
  fi

  set_env DATABASE_URL "$DATABASE_URL"
  echo "Testing PostgreSQL connection through SQLAlchemy"
  if "$ROOT_DIR/.venv/bin/python" - <<'PY'
from sqlalchemy import create_engine, text
from app.core.config import get_settings
engine = create_engine(get_settings().database_url)
with engine.connect() as conn:
    conn.execute(text("SELECT 1"))
print("PostgreSQL connection OK")
PY
  then
    echo "PostgreSQL is configured."
  else
    echo "PostgreSQL connection failed. Check host, credentials, firewall, and pg_hba.conf before continuing."
    exit 1
  fi
else
  set_env DATABASE_URL "sqlite:///./easyrealbackend.sqlite3"
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  CUSTOM_BRANCH="$(ask "Local customization branch" "easyreal-custom")"
  set_env CUSTOM_BRANCH "$CUSTOM_BRANCH"
  if ! git show-ref --verify --quiet "refs/heads/$CUSTOM_BRANCH"; then
    git branch "$CUSTOM_BRANCH" || true
  fi
else
  set_env CUSTOM_BRANCH "easyreal-custom"
  echo "No Git repository detected; update.sh will stop with guidance until Git is initialized."
fi

echo "Initializing database and access-control defaults"
python -m app.db.init_db --skip-admin

if yes_no "Create the first admin user now? Required for admin APIs" "Y"; then
  if [ "$MODE" = "local" ]; then
    echo "Local mode note: suggested credentials are allowed, but do not reuse them in production."
  fi
  python -m app.db.init_db
fi

if yes_no "Generate custom tables and CRUD endpoints from a schema file now?" "N"; then
  SCHEMA_PATH="$(ask "Schema path" "schemas/example.schema.json")"
  python -m app.generator.cli "$SCHEMA_PATH"
  echo "Generated CRUD files. Restart the API if it is already running."
fi

CREATE_SERVICE="false"
OPEN_FIREWALL="false"
ENABLE_BOOT="false"
SERVICE_USER="${USER:-code}"

if yes_no "Create a Linux systemd service?" "N"; then
  CREATE_SERVICE="true"
  SERVICE_USER="$(ask "Linux user to run the service" "${USER:-code}")"
  yes_no "Enable service at boot?" "N" && ENABLE_BOOT="true"
fi
if yes_no "Open firewall port $API_PORT?" "N"; then
  OPEN_FIREWALL="true"
fi

if [ "$CREATE_SERVICE" = "true" ] || [ "$OPEN_FIREWALL" = "true" ]; then
  echo
  echo "The following system-level changes are about to be applied:"
  [ "$CREATE_SERVICE" = "true" ] && echo "- create systemd service: $SERVICE_NAME"
  [ "$CREATE_SERVICE" = "true" ] && echo "- write service file to: /etc/systemd/system/$SERVICE_NAME.service"
  [ "$CREATE_SERVICE" = "true" ] && echo "- reload systemd daemon"
  [ "$ENABLE_BOOT" = "true" ] && echo "- enable service at boot"
  [ "$OPEN_FIREWALL" = "true" ] && echo "- optionally open port $API_PORT in firewall"
  echo
  echo "This requires sudo."
  if yes_no "Continue?" "N"; then
    if [ "$CREATE_SERVICE" = "true" ]; then
      sed \
        -e "s|{{SERVICE_NAME}}|$SERVICE_NAME|g" \
        -e "s|{{PROJECT_DIR}}|$ROOT_DIR|g" \
        -e "s|{{SERVICE_USER}}|$SERVICE_USER|g" \
        deployment/systemd/easyrealbackend.service.template > "/tmp/$SERVICE_NAME.service"
      sudo cp "/tmp/$SERVICE_NAME.service" "/etc/systemd/system/$SERVICE_NAME.service"
      sudo systemctl daemon-reload
      [ "$ENABLE_BOOT" = "true" ] && sudo systemctl enable "$SERVICE_NAME"
      cp scripts/hidden/*.sh scripts/
      chmod +x scripts/*.sh init.sh
    fi
    if [ "$OPEN_FIREWALL" = "true" ]; then
      if command -v ufw >/dev/null 2>&1; then
        sudo ufw allow "$API_PORT/tcp"
      elif command -v firewall-cmd >/dev/null 2>&1; then
        sudo firewall-cmd --add-port="$API_PORT/tcp" --permanent
        sudo firewall-cmd --reload
      else
        echo "No supported firewall tool found; skipped firewall change."
      fi
    fi
  else
    echo "Skipped system-level changes. Manual mode remains available."
  fi
fi

echo "Running health check if server is already available"
curl -fsS "http://127.0.0.1:$API_PORT/health" >/dev/null 2>&1 && echo "Health check passed" || echo "Server is not running yet. Start it with ./scripts/start.sh"
echo "Initialization complete."
