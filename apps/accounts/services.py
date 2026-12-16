from datetime import timedelta
from django.conf import settings
from django.utils import timezone

from apps.accounts.models import LoginAttempt


def get_client_ip(request) -> str:
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


def is_login_locked(username: str, ip_address: str) -> tuple[bool, int]:
    """Return (is_locked, remaining_minutes)."""
    attempt = LoginAttempt.objects.filter(
        username=username.lower(), ip_address=ip_address
    ).first()
    if not attempt or not attempt.locked_until:
        return False, 0
    now = timezone.now()
    if attempt.locked_until > now:
        remaining = max(1, int((attempt.locked_until - now).total_seconds() // 60) + 1)
        return True, remaining
    # Lockout expired
    attempt.failed_count = 0
    attempt.locked_until = None
    attempt.save(update_fields=["failed_count", "locked_until"])
    return False, 0


def record_login_failure(username: str, ip_address: str) -> None:
    max_attempts = getattr(settings, "LOGIN_MAX_ATTEMPTS", 5)
    lockout_minutes = getattr(settings, "LOGIN_LOCKOUT_MINUTES", 15)
    attempt, _ = LoginAttempt.objects.get_or_create(
        username=username.lower(),
        ip_address=ip_address,
        defaults={"failed_count": 0},
    )
    attempt.failed_count += 1
    if attempt.failed_count >= max_attempts:
        attempt.locked_until = timezone.now() + timedelta(minutes=lockout_minutes)
    attempt.save()


def clear_login_failures(username: str, ip_address: str) -> None:
    LoginAttempt.objects.filter(
        username=username.lower(), ip_address=ip_address
    ).delete()
