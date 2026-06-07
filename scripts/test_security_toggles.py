import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))


def load_client(**env: str) -> TestClient:
    for key, value in env.items():
        os.environ[key] = value
    import app.core.config as config

    config.get_settings.cache_clear()
    import app.main as main

    importlib.reload(main)
    return TestClient(main.app)


def assert_equal(actual, expected, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
    print(f"PASS: {label}")


def main() -> None:
    client = load_client(DOCS_ENABLED="false")
    assert_equal(client.get("/docs").status_code, 404, "DOCS_ENABLED=false disables /docs")
    client.close()

    client = load_client(FORCE_HTTPS="true")
    response = client.get("/health")
    assert_equal(response.status_code, 426, "FORCE_HTTPS=true rejects plain HTTP")
    client.close()

    client = load_client(HSTS_ENABLED="true", FORCE_HTTPS="false")
    response = client.get("/health")
    if "strict-transport-security" not in response.headers:
        raise AssertionError("HSTS_ENABLED=true did not add Strict-Transport-Security")
    print("PASS: HSTS_ENABLED=true adds Strict-Transport-Security")
    client.close()

    client = load_client(ADMIN_IP_ALLOWLIST_ENABLED="true", ADMIN_IP_ALLOWLIST="192.0.2.10")
    response = client.get("/admin/users")
    assert_equal(response.status_code, 403, "ADMIN_IP_ALLOWLIST_ENABLED=true blocks non-allowed client")
    client.close()

    print("Security toggle checks passed.")


if __name__ == "__main__":
    main()
