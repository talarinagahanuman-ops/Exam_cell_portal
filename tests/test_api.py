from datetime import time, timedelta
from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course
from apps.exams.models import Exam
from apps.results.models import Result
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


@pytest.fixture
def api_setup(db):
    course = Course.objects.create(code="CSE", name="B.Tech CSE", department="CSE")
    sem5 = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027")
    sub = Subject.objects.create(code="CS501", name="Data Structures", course=course, semester=sem5)

    u1 = User.objects.create_user(username="cse1001", email="cse1@edu.test", password="Password@123", role=User.Role.STUDENT)
    s1 = Student.objects.create(user=u1, student_id="CSE1001", full_name="Rahul", email="cse1@edu.test", course=course, department="CSE", year=3, semester=sem5)
    u2 = User.objects.create_user(username="cse1002", email="cse2@edu.test", password="Password@123", role=User.Role.STUDENT)
    s2 = Student.objects.create(user=u2, student_id="CSE1002", full_name="Ananya", email="cse2@edu.test", course=course, department="CSE", year=3, semester=sem5)
    staff = User.objects.create_user(username="staff", email="staff@edu.test", password="Password@123", role=User.Role.STAFF)

    Exam.objects.create(
        exam_id="EXM-1", course=course, semester=sem5, subject=sub,
        exam_date=timezone.localdate() + timedelta(days=3), start_time=time(10, 0), end_time=time(13, 0),
        room="204", is_published=True,
    )
    Result.objects.create(student=s1, semester=sem5, subject=sub, marks=Decimal("88.00"), publication_status=Result.PublicationStatus.PUBLISHED)
    Result.objects.create(student=s2, semester=sem5, subject=sub, marks=Decimal("77.00"), publication_status=Result.PublicationStatus.PUBLISHED)
    return {"u1": u1, "s1": s1, "s2": s2, "staff": staff, "course": course, "sem5": sem5, "sub": sub}


@pytest.mark.django_db
def test_jwt_auth_and_student_api_isolation(api_setup):
    client = APIClient()
    # Unauthenticated blocked
    assert client.get("/api/exams/").status_code == 401

    token_resp = client.post("/api/auth/token/", {"username": "cse1001", "password": "Password@123"}, format="json")
    assert token_resp.status_code == 200
    access = token_resp.data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    me = client.get("/api/auth/me/")
    assert me.status_code == 200
    assert me.data["username"] == "cse1001"

    # Student only sees own student record and own results
    students_resp = client.get("/api/students/")
    assert students_resp.status_code == 200
    assert students_resp.data["count"] == 1
    assert students_resp.data["results"][0]["student_id"] == "CSE1001"

    results_resp = client.get("/api/results/")
    assert results_resp.status_code == 200
    assert results_resp.data["count"] == 1

    # Student cannot create courses or exams
    assert client.post("/api/courses/", {"code": "NEW", "name": "New", "department": "CSE"}, format="json").status_code == 403

    # Chatbot endpoint works with JWT
    chat_resp = client.post("/api/chat/ask/", {"message": "When is my next exam?"}, format="json")
    assert chat_resp.status_code == 200
    assert "Data Structures" in chat_resp.data["message"]["content"]


@pytest.mark.django_db
def test_api_schema_available(api_setup):
    client = APIClient()
    client.force_authenticate(user=api_setup["staff"])
    schema = client.get("/api/schema/")
    assert schema.status_code == 200
