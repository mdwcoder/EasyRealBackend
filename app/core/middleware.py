from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.datastructures import URL
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings


SUSPICIOUS_PATH_PARTS = (
    "..",
    "%2e%2e",
    ".env",
    ".git",
    "wp-admin",
    "wp-login",
    "phpmyadmin",
    "vendor/phpunit",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        response: Response = await call_next(request)
        if "server" in response.headers:
            del response.headers["server"]
        if not settings.security_headers_enabled:
            return response
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Cache-Control", "no-store")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        if settings.content_security_policy_enabled:
            response.headers.setdefault("Content-Security-Policy", settings.content_security_policy)
        if settings.hsts_enabled:
            response.headers.setdefault("Strict-Transport-Security", f"max-age={settings.hsts_max_age_seconds}; includeSubDomains")
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        max_size = get_settings().max_request_size_bytes
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > max_size:
            return JSONResponse(status_code=413, content={"detail": "Request body too large"})
        return await call_next(request)


class RequestHardeningMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        if request.method.upper() not in settings.allowed_method_set:
            return JSONResponse(status_code=405, content={"detail": "HTTP method not allowed"})
        if settings.force_https and request.url.scheme != "https" and request.headers.get("x-forwarded-proto", "http") != "https":
            https_url = URL(str(request.url)).replace(scheme="https")
            return JSONResponse(status_code=426, content={"detail": "HTTPS is required", "url": str(https_url)})
        if settings.block_suspicious_paths:
            lower_path = request.url.path.lower()
            if any(part in lower_path for part in SUSPICIOUS_PATH_PARTS):
                return JSONResponse(status_code=404, content={"detail": "Not found"})
        if settings.admin_ip_allowlist_enabled and request.url.path.startswith("/admin"):
            client_ip = request.client.host if request.client else ""
            if client_ip not in settings.admin_ip_allowlist_set:
                return JSONResponse(status_code=403, content={"detail": "Admin access is not allowed from this IP"})
        return await call_next(request)
