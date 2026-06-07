from pathlib import Path


def service_file_path(service_name: str) -> Path:
    return Path("/etc/systemd/system") / f"{service_name}.service"
