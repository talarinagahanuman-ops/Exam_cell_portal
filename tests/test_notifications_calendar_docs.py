from datetime import timedelta
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.academic_calendar.models import CalendarEvent
from apps.accounts.models import User
from apps.courses.models import Course
from apps.documents.models import OfficialDocument
from apps.notifications.models import Notification
from apps.notifications.services import get_unread_notification_count
from apps.semesters.models import Semester
from apps.students.models import Student


@pytest.fixture
def notif_env(db):
    course = Course.objects.create(code="CSE", name="B.Tech CSE", department="CSE")
    sem = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027")
    user = User.objects.create_user(username="st1", email="st1@edu.test", password="Password@123", role=User.Role.STUDENT)
    Student.objects.create(user=user, student_id="CSE1", full_name="Rahul", email="st1@edu.test", course=course, department="CSE", year=3, semester=sem)
    return {"user": user, "course": course, "sem": sem}


@pytest.mark.django_db
def test_notifications_expiry_and_read_tracking(client, notif_env):
    today = timezone.localdate()
    n_active = Notification.objects.create(title="Active Exam Notice", description="Details", status=Notification.Status.PUBLISHED, expiry_date=today + timedelta(days=3))
    Notification.objects.create(title="Expired Notice", description="Old", status=Notification.Status.PUBLISHED, expiry_date=today - timedelta(days=1))
    Notification.objects.create(title="Draft Notice", description="Hidden", status=Notification.Status.DRAFT)

    user = notif_env["user"]
    assert get_unread_notification_count(user) == 1

    client.force_login(user)
    resp = client.get(reverse("notifications:list"))
    body = resp.content.decode()
    assert "Active Exam Notice" in body
    assert "Expired Notice" not in body
    assert "Draft Notice" not in body

    client.get(reverse("notifications:detail", args=[n_active.pk]))
    assert get_unread_notification_count(user) == 0


@pytest.mark.django_db
def test_calendar_date_validation_and_view(client):
    today = timezone.localdate()
    bad_ev = CalendarEvent(title="Bad Event", category=CalendarEvent.Category.HOLIDAYS, start_date=today, end_date=today - timedelta(days=1))
    with pytest.raises(ValidationError):
        bad_ev.clean()

    CalendarEvent.objects.create(title="Semester Exams", category=CalendarEvent.Category.SEMESTER_EXAMS, start_date=today, is_published=True)
    resp = client.get(reverse("calendar:list"))
    assert resp.status_code == 200
    assert "Semester Exams" in resp.content.decode()


@pytest.mark.django_db
def test_document_upload_validation_and_draft_access_control(client, notif_env, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    spoofed = SimpleUploadedFile("fake.pdf", b"NOT_A_REAL_PDF_FILE", content_type="application/pdf")
    doc_bad = OfficialDocument(title="Bad PDF", file=spoofed)
    with pytest.raises(ValidationError):
        doc_bad.full_clean()

    valid_txt = SimpleUploadedFile("rules.txt", b"Official exam rules content.", content_type="text/plain")
    draft_doc = OfficialDocument.objects.create(title="Internal Draft", file=valid_txt, published_status=OfficialDocument.Status.DRAFT)

    client.force_login(notif_env["user"])
    assert client.get(reverse("documents:download", args=[draft_doc.pk])).status_code == 403
