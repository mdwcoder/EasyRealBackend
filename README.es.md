[Español](README.es.md) | [English](README.en.md)

---

# EasyRealBackend

EasyRealBackend es una base backend FastAPI pensada para despliegues en VPS. Incluye autenticacion, usuarios, roles, grupos, permisos, endpoints CRUD generados, valores seguros por defecto, integracion opcional con systemd y scripts de actualizacion segura.

## Inicio rapido

```bash
chmod +x init.sh scripts/*.sh scripts/hidden/*.sh
./init.sh
./scripts/start.sh
./scripts/test_curl.sh
./scripts/test_security.sh
```

## Documentacion completa

- [Guia en espanol](docs/README.es.md)
- [English guide](docs/README.en.md)
- [Modelo de seguridad](docs/SECURITY_MODEL.md)
- [Guia de despliegue](docs/DEPLOYMENT_GUIDE.md)
- [Despliegue Git en VPS](docs/VPS_GIT_DEPLOYMENT.md)
- [Personalizacion para desarrolladores](docs/DEVELOPER_CUSTOMIZATION.md)
- [Flujo de actualizacion](docs/UPDATE_WORKFLOW.md)
- [Cambios de sistema](docs/SYSTEM_CHANGES.md)

## Que incluye

- Backend FastAPI preparado para produccion.
- Autenticacion y autorizacion por roles/permisos.
- CRUD generado y extensible.
- Scripts de arranque, pruebas y despliegue.
- Configuracion pensada para VPS y servicios Linux.
