import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.courses.models import Course
from apps.semesters.models import Semester
from apps.students.models import Student


@pytest.fixture
def academic_setup(db):
    course = Course.objects.create(
        code="BTECH-CSE",
        name="B.Tech Computer Science",
        department="Computer Science",
        duration_years=4,
        total_semesters=8,
    )
    sem5 = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027", is_current=True)

    u1 = User.objects.create_user(username="cse1001", email="cse1001@student.edu", password="Password@123", role=User.Role.STUDENT, first_name="Rahul", last_name="Kumar")
    s1 = Student.objects.create(
        user=u1, student_id="CSE1001", full_name="Rahul Kumar", email="cse1001@student.edu",
        phone_number="9876543210", course=course, department="Computer Science", year=3, semester=sem5,
    )

    u2 = User.objects.create_user(username="cse1002", email="cse1002@student.edu", password="Password@123", role=User.Role.STUDENT, first_name="Ananya", last_name="Sharma")
    s2 = Student.objects.create(
        user=u2, student_id="CSE1002", full_name="Ananya Sharma", email="cse1002@student.edu",
        phone_number="9876500000", course=course, department="Computer Science", year=3, semester=sem5,
    )

    staff = User.objects.create_user(username="staff1", email="staff1@inst.edu", password="Password@123", role=User.Role.STAFF)
    admin = User.objects.create_user(username="admin1", email="admin1@inst.edu", password="Password@123", role=User.Role.ADMIN)
    return {"course": course, "sem5": sem5, "s1": s1, "s2": s2, "staff": staff, "admin": admin}


@pytest.mark.django_db
def test_login_with_student_id_and_security_headers(client, academic_setup):
    resp = client.post(reverse("accounts:login"), {"username": "CSE1001", "password": "Password@123"})
    assert resp.status_code == 302
    assert resp.url == reverse("core:dashboard_redirect")

    home = client.get(reverse("core:home"))
    assert home.status_code == 200
    assert "Content-Security-Policy" in home.headers
    assert home.headers["X-Content-Type-Options"] == "nosniff"
    assert "9876543210" not in home.content.decode()


@pytest.mark.django_db
def test_login_brute_force_lockout(client, academic_setup):
    for _ in range(5):
        resp = client.post(reverse("accounts:login"), {"username": "CSE1001", "password": "wrong"})
        assert resp.status_code == 401

    locked_resp = client.post(reverse("accounts:login"), {"username": "CSE1001", "password": "Password@123"})
    assert locked_resp.status_code == 429


@pytest.mark.django_db
def test_student_rbac_and_profile_isolation(client, academic_setup):
    client.force_login(academic_setup["s1"].user)

    # Cannot access admin dashboard, user list, audit logs, or student creation
    assert client.get(reverse("core:admin_dashboard")).status_code == 403
    assert client.get(reverse("accounts:user_list")).status_code == 403
    assert client.get(reverse("audit:list")).status_code == 403
    assert client.get(reverse("students:create")).status_code == 403

    # Can view own profile, cannot view another student's profile
    assert client.get(reverse("students:detail", args=[academic_setup["s1"].pk])).status_code == 200
    assert client.get(reverse("students:detail", args=[academic_setup["s2"].pk])).status_code == 403
