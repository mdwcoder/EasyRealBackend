import logging

logger = logging.getLogger("easyrealbackend.audit")


def audit_log(action: str, actor_id: int | None = None, target: str | None = None, detail: str | None = None) -> None:
    safe_detail = detail or ""
    logger.info("audit action=%s actor_id=%s target=%s detail=%s", action, actor_id, target, safe_detail)
