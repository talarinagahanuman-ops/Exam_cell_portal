import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.accounts.models import User


@pytest.mark.django_db
def test_all_public_student_and_admin_pages_render_cleanly(client):
    call_command("seed_data")

    # Public routes
    for name in ["core:home", "core:about", "core:faqs", "core:contact", "accounts:login", "notifications:list", "calendar:list"]:
        resp = client.get(reverse(name))
        assert resp.status_code == 200, f"Public route {name} failed with {resp.status_code}"

    # Student routes
    student_user = User.objects.get(username="cse1001")
    client.force_login(student_user)
    for name in [
        "core:student_dashboard",
        "accounts:profile",
        "accounts:password_change",
        "exams:timetable",
        "exams:timetable_print",
        "results:list",
        "fees:list",
        "notifications:list",
        "calendar:list",
        "documents:list",
        "chatbot:chat",
    ]:
        resp = client.get(reverse(name))
        assert resp.status_code == 200, f"Student route {name} failed with {resp.status_code}"

    # Admin routes
    admin_user = User.objects.get(username="admin")
    client.force_login(admin_user)
    for name in [
        "core:admin_dashboard",
        "core:system_settings",
        "accounts:user_list",
        "accounts:user_create",
        "students:list",
        "students:create",
        "courses:list",
        "courses:create",
        "semesters:list",
        "semesters:create",
        "subjects:list",
        "subjects:create",
        "exams:timetable",
        "exams:create",
        "results:list",
        "results:create",
        "fees:list",
        "fees:create",
        "notifications:list",
        "notifications:create",
        "calendar:list",
        "calendar:create",
        "documents:list",
        "documents:upload",
        "chatbot:knowledge",
        "audit:list",
    ]:
        resp = client.get(reverse(name))
        assert resp.status_code == 200, f"Admin route {name} failed with {resp.status_code}"
