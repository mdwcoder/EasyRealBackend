# VPS Git Deployment Guide

This guide explains how to install system dependencies, clone the project with Git, initialize it, run it, maintain it, and keep your custom backend updateable.

## 1. Install system dependencies

On Ubuntu/Debian:

```bash
sudo apt update
sudo apt install -y git curl python3 python3-venv python3-pip
```

Optional PostgreSQL on the same VPS:

```bash
sudo apt install -y postgresql postgresql-contrib
sudo systemctl enable --now postgresql
```

Optional firewall:

```bash
sudo apt install -y ufw
```

Optional reverse proxy:

```bash
sudo apt install -y nginx
```

On Fedora/RHEL-like systems, use the equivalent packages:

```bash
sudo dnf install -y git curl python3 python3-pip
```

Install the distro package that provides Python virtual environments if your distribution splits it separately.

## 2. Clone with Git

Clone the starter or your fork:

```bash
git clone <repo-url> easyrealbackend
cd easyrealbackend
```

Use the upstream/develop branch as the starter update source:

```bash
git checkout develop
git pull origin develop
```

Create your local customization branch:

```bash
git checkout -b easyreal-custom
```

This branch is where your backend product lives. It is local by default. You can push it to your own private repository if you want:

```bash
git push -u origin easyreal-custom
```

The benefit is simple: future EasyRealBackend improvements can be merged from `develop` into `easyreal-custom` without overwriting your work.

## 3. Run init

Make scripts executable:

```bash
chmod +x init.sh scripts/*.sh scripts/hidden/*.sh
```

Run the guided initializer:

```bash
./init.sh
```

During init you choose:

- service name
- host and port
- optional domain
- local or VPS mode
- SQLite or PostgreSQL
- whether to generate CRUD from a schema
- whether to create the first admin
- whether to create a systemd service
- whether to open firewall ports

No system-level changes are made silently. If service, firewall, or PostgreSQL role/database creation requires sudo, init shows the exact planned changes and asks for confirmation.

## 4. Database choices

SQLite is easiest for local testing and small internal deployments:

```text
DATABASE_URL=sqlite:///./easyrealbackend.sqlite3
```

PostgreSQL is recommended for real VPS production. Init can write:

```text
DATABASE_URL=postgresql+psycopg://user:password@127.0.0.1:5432/database
```

If you let init create the local PostgreSQL role/database, it may run:

```bash
sudo -u postgres psql
sudo -u postgres createdb
```

only after explicit confirmation.

## 5. Start and stop

Manual mode:

```bash
./scripts/start.sh
./scripts/status.sh
./scripts/logs.sh
./scripts/stop.sh
```

Service mode:

```bash
./scripts/start.sh
./scripts/status.sh
./scripts/logs.sh
./scripts/restart.sh
```

The scripts read `SERVICE_NAME` from `.env`. If a systemd service exists, they use it. Otherwise they fall back to manual process management.

## 6. Verify the deployment

Functional test:

```bash
ADMIN_EMAIL=<admin-email> ADMIN_PASSWORD='<admin-password>' ./scripts/test_curl.sh
```

Security test:

```bash
./scripts/test_security.sh
.venv/bin/python scripts/test_security_toggles.py
```

Reports are written under `logs/` as Markdown and JSONL.

## 7. Domain and reverse proxy

EasyRealBackend does not change DNS. Create an A record at your DNS provider:

```text
api.example.com -> <your-vps-ip>
```

Recommended production pattern:

```text
Internet -> Nginx/Caddy on 80/443 -> EasyRealBackend on 127.0.0.1:8000
```

Keep `API_HOST=127.0.0.1` and expose only the reverse proxy publicly.

If you set `PUBLIC_DOMAIN=api.example.com`, init adds it to trusted hosts. You can test before DNS is ready:

```bash
curl -H "Host: api.example.com" http://127.0.0.1:8000/health
```

## 8. Maintain the VPS

Useful commands:

```bash
./scripts/status.sh
./scripts/logs.sh
./scripts/restart.sh
```

After changing `.env`:

```bash
./scripts/restart.sh
```

After changing Python dependencies:

```bash
.venv/bin/python -m pip install -r requirements.txt
./scripts/restart.sh
```

After adding generated CRUD:

```bash
.venv/bin/python -m app.generator.cli schemas/example.schema.json
./scripts/restart.sh
```

## 9. Update from upstream/develop

Make sure your work is committed first:

```bash
git status
git add .
git commit -m "Describe your backend changes"
```

Run:

```bash
./scripts/update.sh
```

The script:

- refuses to run outside Git
- refuses to continue with uncommitted changes
- fetches from `origin`
- checks out `CUSTOM_BRANCH`
- merges `origin/develop`
- never force-resets
- never discards local work automatically

If conflicts happen, resolve them, test, and commit:

```bash
git status
git add <resolved-files>
git commit
./scripts/test_curl.sh
./scripts/test_security.sh
```

## 10. Backup notes

Back up at least:

- `.env`
- database
- `app/custom/`
- `schemas/`
- reviewed `app/generated/`

Never publish real `.env` secrets in a public repository.
