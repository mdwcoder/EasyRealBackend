[Español](README.es.md) | [English](README.en.md)

---

# EasyRealBackend

EasyRealBackend is a Python-first FastAPI backend starter for VPS deployments. It includes authentication, users, roles, groups, permissions, generated CRUD endpoints, secure defaults, optional systemd integration, and safe update scripts.

## Quick start

```bash
chmod +x init.sh scripts/*.sh scripts/hidden/*.sh
./init.sh
./scripts/start.sh
./scripts/test_curl.sh
./scripts/test_security.sh
```

Read the full docs:

- [English guide](docs/README.en.md)
- [Guía en español](docs/README.es.md)
- [Security model](docs/SECURITY_MODEL.md)
- [Deployment guide](docs/DEPLOYMENT_GUIDE.md)
- [VPS Git deployment](docs/VPS_GIT_DEPLOYMENT.md)
- [Developer customization](docs/DEVELOPER_CUSTOMIZATION.md)
- [Update workflow](docs/UPDATE_WORKFLOW.md)
- [System changes](docs/SYSTEM_CHANGES.md)
