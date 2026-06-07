# Deployment Guide

## Requirements

- Python 3.11+
- `python3-venv`
- `curl`
- Optional: `git`, `systemd`, `ufw` or `firewalld`, reverse proxy such as Caddy or Nginx

## Init behavior

`./init.sh` creates `.venv`, installs requirements, creates `.env` if missing, configures SQLite or PostgreSQL, initializes database tables, creates default access data, optionally creates the first admin, optionally generates CRUD files, and optionally performs confirmed system changes.

## PostgreSQL guided setup

During init you can choose PostgreSQL instead of SQLite. The script asks for host, port, database name, application user, and password, then writes `DATABASE_URL` in `.env` using the `postgresql+psycopg://` SQLAlchemy driver.

If PostgreSQL is local and you choose automatic role/database creation, init shows a confirmation summary before running any privileged command. It may use:

```bash
sudo -u postgres psql
sudo -u postgres createdb
```

If you decline, create the role/database yourself and rerun init or edit `.env`.

## Firewall and ports

The default internal port is 8000. Ports 80 and 443 require root privileges, capabilities, or a reverse proxy. For production, expose 80/443 through a reverse proxy and keep the API on `127.0.0.1:8000`.

## Domain and DNS

Enter a domain during init to add it to trusted hosts. Create an A record manually at your DNS provider pointing to the VPS IP. Test before DNS propagation with:

```bash
curl -H "Host: api.example.com" http://127.0.0.1:8000/health
```

## Service creation

If selected, init writes `/etc/systemd/system/<service-name>.service`, reloads systemd, and optionally enables boot startup. It asks for the Linux user that should run the service.

## Troubleshooting

Use `scripts/status.sh` and `scripts/logs.sh`. If the API does not start, verify `.env`, dependency installation, database path permissions, and whether the configured port is already in use.

## Security verification

Run the functional flow:

```bash
./scripts/test_curl.sh
```

Run the focused security checks:

```bash
./scripts/test_security.sh
.venv/bin/python scripts/test_security_toggles.py
```

Both scripts write Markdown reports and JSONL request logs under `logs/`.
