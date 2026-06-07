# EasyRealBackend

EasyRealBackend es una base de backend con FastAPI pensada para servidores VPS. Crea una API real en Python con autenticación JWT, usuarios, roles, grupos, permisos, endpoints CRUD generados desde esquemas JSON, valores de seguridad por defecto e integración opcional con servicios Linux.

No es un gestor de DNS, ni un panel cloud, ni un gestor automático de certificados TLS. Los registros DNS, TLS y el proxy inverso siguen siendo decisiones explícitas del despliegue.

## Inicio rápido

```bash
chmod +x init.sh scripts/*.sh scripts/hidden/*.sh
./init.sh
./scripts/start.sh
./scripts/test_curl.sh
./scripts/test_security.sh
```

`init.sh` crea `.venv`, instala dependencias, crea `.env` si falta, pregunta nombre del servicio, host, puerto, dominio, modo local/VPS, configuración de SQLite o PostgreSQL, servicio systemd opcional, firewall opcional, generación desde esquema, inicializa la base de datos, crea roles/grupos/permisos por defecto y permite crear el primer administrador.

## Modo local y modo VPS

El modo local usa `127.0.0.1:8000` por defecto. En VPS se puede enlazar a `0.0.0.0`, aunque para producción se recomienda un proxy inverso. Los puertos 80 y 443 suelen requerir root, capabilities o un proxy. Lo más seguro es mantener la API interna en el puerto 8000.

## Usuarios y permisos

Los usuarios pueden registrarse, iniciar sesión, ver su perfil, actualizar sus datos, cambiar contraseña y desactivar su cuenta. Los administradores pueden gestionar usuarios, roles, grupos y permisos.

Los roles por defecto son `superadmin`, `admin`, `manager`, `editor`, `user` y `readonly`. Los grupos por defecto son `administrators`, `managers`, `editors`, `users` y `guests`.

## Endpoints generados

Durante `init.sh` puedes generar CRUD desde un esquema, o hacerlo después:

```bash
.venv/bin/python -m app.generator.cli schemas/example.schema.json
```

Los archivos generados se escriben en `app/generated/` y se publican bajo `/generated`.

## Scripts

- `scripts/start.sh`: inicia el servicio systemd si existe; si no, inicia uvicorn en modo manual.
- `scripts/stop.sh`: detiene el servicio o el proceso manual.
- `scripts/restart.sh`: reinicia.
- `scripts/status.sh`: muestra el estado.
- `scripts/logs.sh`: muestra logs.
- `scripts/update.sh`: fusiona de forma segura `origin/develop` en la rama de personalización.
- `scripts/test_curl.sh`: prueba el flujo de API sin necesitar `jq`.
- `scripts/test_security.sh`: prueba cabeceras de seguridad, hosts confiables, bloqueo de peticiones grandes, rutas sospechosas, métodos no permitidos y bloqueo de login.

## Crear tu backend desde aquí

Usa una rama de personalización:

```bash
git checkout -b easyreal-custom
```

Esa rama es local salvo que la subas a un remoto. Pon tu código de backend en `app/custom/`, tus esquemas en `schemas/` y el CRUD generado revisado en `app/generated/`. Mantén las actualizaciones del starter entrando desde `develop` y fusiónalas con `scripts/update.sh`.

Los endpoints personalizados deben usar `create_secure_router` y registrarse en `app/custom/routers.py`. Así se aplican automáticamente las protecciones globales configuradas en `.env` y cada endpoint queda protegido por permisos explícitos.

Guías completas:

- [Despliegue VPS con Git](VPS_GIT_DEPLOYMENT.md)
- [Personalización para desarrolladores](DEVELOPER_CUSTOMIZATION.md)
- [Flujo de actualización](UPDATE_WORKFLOW.md)

## Seguridad

Las contraseñas se guardan con Argon2. Los JWT caducan e incluyen `token_version`, por lo que un cambio de contraseña o una desactivación invalidan tokens antiguos. CORS, hosts permitidos, límites de tasa, cabeceras de seguridad, límite de tamaño de petición y logs de auditoría están activos por defecto.

## Dominio y DNS

El dominio introducido en `init.sh` se guarda en `.env` y se añade a los hosts confiables. Debes crear tú el registro A en tu proveedor DNS apuntando a la IP del VPS. EasyRealBackend no cambia DNS.

## Limitaciones conocidas

SQLite es la base por defecto en v1. PostgreSQL se puede configurar desde `init.sh` y, si confirmas explícitamente, también puede crear una base y un rol local. Alembic está preparado, aunque v1 crea tablas con SQLAlchemy `create_all`. El código generado debe revisarse como cualquier otra parte de la aplicación.
