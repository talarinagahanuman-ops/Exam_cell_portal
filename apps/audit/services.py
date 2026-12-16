from apps.audit.middleware import get_current_request
from apps.audit.models import AuditLog


def _extract_ip(request) -> str | None:
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    user,
    action: str,
    obj=None,
    old_value: dict | None = None,
    new_value: dict | None = None,
    request=None,
) -> AuditLog:
    req = request or get_current_request()
    actor = user if (user is not None and getattr(user, "is_authenticated", False)) else None
    object_type = obj.__class__.__name__ if obj is not None else "System"
    object_id = str(getattr(obj, "pk", "") or "")
    object_repr = str(obj)[:255] if obj is not None else ""

    return AuditLog.objects.create(
        user=actor,
        action=action,
        object_type=object_type,
        object_id=object_id,
        object_repr=object_repr,
        ip_address=_extract_ip(req),
        old_value=old_value,
        new_value=new_value,
    )
