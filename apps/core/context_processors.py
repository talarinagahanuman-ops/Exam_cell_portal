from apps.notifications.services import get_unread_notification_count
from apps.semesters.models import Semester


def portal_context(request):
    """Global template context for navigation badges and portal branding."""
    unread_count = 0
    if hasattr(request, "user") and request.user.is_authenticated:
        try:
            unread_count = get_unread_notification_count(request.user)
        except Exception:
            unread_count = 0

    try:
        current_semester = Semester.objects.filter(is_current=True).first()
    except Exception:
        current_semester = None

    return {
        "portal_name": "Student Examination Cell Portal",
        "institution_name": "National Institute of Technology & Sciences",
        "unread_notifications_count": unread_count,
        "current_semester": current_semester,
    }
