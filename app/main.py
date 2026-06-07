import importlib
import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.access.router import router as access_router
from app.core.config import get_settings
from app.core.middleware import RequestHardeningMiddleware, RequestSizeLimitMiddleware, SecurityHeadersMiddleware
from app.core.rate_limit import default_rate_limit
from app.core.responses import configure_error_handlers
from app.custom.routers import custom_routers
from app.users.router import admin_router, auth_router, user_router

settings = get_settings()
logging.basicConfig(level=settings.log_level.upper())

app = FastAPI(
    title="EasyRealBackend",
    version="0.1.0",
    dependencies=[Depends(default_rate_limit)],
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(RequestHardeningMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_methods=["*"], allow_headers=["*"], allow_credentials=True)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list + ["testserver"])
configure_error_handlers(app)


@app.on_event("startup")
def validate_runtime_security():
    if settings.app_env.lower() in {"prod", "production", "vps"} and settings.production_require_strong_secret:
        weak_values = {"change-me-with-init", "changeme", "secret", "dev-secret"}
        if settings.secret_key in weak_values or len(settings.secret_key) < 32:
            raise RuntimeError("SECRET_KEY must be strong in production/VPS mode")


@app.get("/")
def root():
    return {"name": "EasyRealBackend", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": settings.service_name}


app.include_router(auth_router)
app.include_router(user_router)
app.include_router(admin_router)
app.include_router(access_router)
for custom_router in custom_routers:
    app.include_router(custom_router)

try:
    generated_router = importlib.import_module("app.generated.router").router
    app.include_router(generated_router)
except ModuleNotFoundError:
    pass
except AttributeError:
    pass
