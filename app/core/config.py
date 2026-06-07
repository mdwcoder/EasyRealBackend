from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "easyrealbackend"
    custom_branch: str = "easyreal-custom"
    app_env: str = "local"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    public_domain: str = ""
    bind_public: bool = False
    database_url: str = "sqlite:///./easyrealbackend.sqlite3"
    secret_key: str = Field(default="change-me-with-init", min_length=16)
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost,http://127.0.0.1"
    trusted_hosts: str = "127.0.0.1,localhost"
    rate_limit_general: str = "120/minute"
    rate_limit_login: str = "5/minute"
    rate_limit_register: str = "5/minute"
    rate_limit_admin: str = "60/minute"
    max_request_size_bytes: int = 1_048_576
    allow_registration: bool = True
    log_level: str = "info"
    security_headers_enabled: bool = True
    hsts_enabled: bool = False
    hsts_max_age_seconds: int = 31_536_000
    content_security_policy_enabled: bool = True
    content_security_policy: str = "default-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    force_https: bool = False
    block_suspicious_paths: bool = True
    allowed_http_methods: str = "GET,POST,PATCH,DELETE,OPTIONS,HEAD"
    admin_ip_allowlist_enabled: bool = False
    admin_ip_allowlist: str = "127.0.0.1,::1"
    docs_enabled: bool = True
    login_lockout_enabled: bool = True
    login_lockout_max_attempts: int = 5
    login_lockout_window_seconds: int = 300
    login_lockout_duration_seconds: int = 900
    password_min_length: int = 12
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_number: bool = True
    password_require_symbol: bool = True
    production_require_strong_secret: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        hosts = {item.strip() for item in self.trusted_hosts.split(",") if item.strip()}
        if self.public_domain:
            hosts.add(self.public_domain)
        return sorted(hosts)

    @property
    def allowed_method_set(self) -> set[str]:
        return {item.strip().upper() for item in self.allowed_http_methods.split(",") if item.strip()}

    @property
    def admin_ip_allowlist_set(self) -> set[str]:
        return {item.strip() for item in self.admin_ip_allowlist.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
