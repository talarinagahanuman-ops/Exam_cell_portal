from django.db.models import Q
from django.utils import timezone

from apps.notifications.models import Notification, NotificationRead


def get_visible_notifications_for_user(user, include_expired: bool = False):
    """Return notifications scoped to the user's role and student course/semester."""
    qs = Notification.objects.select_related("target_course", "target_semester", "created_by")
    today = timezone.localdate()

    if user is None or not user.is_authenticated:
        qs = qs.filter(status=Notification.Status.PUBLISHED, is_public=True)
    elif user.is_student:
        qs = qs.filter(status=Notification.Status.PUBLISHED)
        student = getattr(user, "student_profile", None)
        if student:
            qs = qs.filter(
                Q(target_course__isnull=True) | Q(target_course=student.course)
            ).filter(
                Q(target_semester__isnull=True) | Q(target_semester=student.semester)
            )
    # Staff/Admin can see all notifications

    if not include_expired and (user is None or not user.is_authenticated or user.is_student):
        qs = qs.filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=today))

    return qs


def get_unread_notification_count(user) -> int:
    if not user or not user.is_authenticated:
        return 0
    visible_ids = get_visible_notifications_for_user(user).values_list("id", flat=True)
    read_ids = NotificationRead.objects.filter(
        user=user, notification_id__in=visible_ids
    ).values_list("notification_id", flat=True)
    return max(0, len(set(visible_ids) - set(read_ids)))


def mark_notification_read(user, notification: Notification) -> None:
    if user and user.is_authenticated:
        NotificationRead.objects.get_or_create(user=user, notification=notification)
