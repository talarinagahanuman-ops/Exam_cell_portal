from datetime import date, time, timedelta
import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.courses.models import Course
from apps.exams.forms import ExamForm
from apps.exams.models import Exam
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


@pytest.fixture
def exam_env(db):
    cse = Course.objects.create(code="CSE", name="B.Tech CSE", department="CSE")
    ece = Course.objects.create(code="ECE", name="B.Tech ECE", department="ECE")
    sem5 = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027", is_current=True)
    sub_cse = Subject.objects.create(code="CS501", name="Data Structures", course=cse, semester=sem5)
    sub_ece = Subject.objects.create(code="EC501", name="DSP", course=ece, semester=sem5)

    u_cse = User.objects.create_user(username="cse1", email="cse1@edu.test", password="Password@123", role=User.Role.STUDENT)
    st_cse = Student.objects.create(
        user=u_cse, student_id="CSE1", full_name="Rahul", email="cse1@edu.test",
        course=cse, department="CSE", year=3, semester=sem5,
    )
    staff = User.objects.create_user(username="staff", email="staff@edu.test", password="Password@123", role=User.Role.STAFF)
    return {"cse": cse, "ece": ece, "sem5": sem5, "sub_cse": sub_cse, "sub_ece": sub_ece, "st_cse": st_cse, "staff": staff}


@pytest.mark.django_db
def test_exam_form_validates_end_time_after_start_time(exam_env):
    form = ExamForm(data={
        "exam_id": "EXM-1",
        "course": exam_env["cse"].pk,
        "semester": exam_env["sem5"].pk,
        "subject": exam_env["sub_cse"].pk,
        "exam_type": Exam.ExamType.REGULAR,
        "exam_date": (timezone.localdate() + timedelta(days=5)).isoformat(),
        "start_time": "14:00",
        "end_time": "10:00",
        "room": "204",
        "building": "Main Block",
        "exam_session": "Morning",
        "status": Exam.Status.SCHEDULED,
        "is_published": True,
    })
    assert not form.is_valid()
    assert "end_time" in form.errors


@pytest.mark.django_db
def test_student_sees_only_own_published_exams_and_csv(client, exam_env):
    today = timezone.localdate()
    e_pub = Exam.objects.create(
        exam_id="EXM-PUB", course=exam_env["cse"], semester=exam_env["sem5"], subject=exam_env["sub_cse"],
        exam_date=today + timedelta(days=2), start_time=time(10, 0), end_time=time(13, 0), room="204", is_published=True,
    )
    Exam.objects.create(
        exam_id="EXM-DRAFT", course=exam_env["cse"], semester=exam_env["sem5"], subject=exam_env["sub_cse"],
        exam_date=today + timedelta(days=4), start_time=time(10, 0), end_time=time(13, 0), room="205", is_published=False,
    )
    Exam.objects.create(
        exam_id="EXM-OTHER", course=exam_env["ece"], semester=exam_env["sem5"], subject=exam_env["sub_ece"],
        exam_date=today + timedelta(days=3), start_time=time(10, 0), end_time=time(13, 0), room="401", is_published=True,
    )

    client.force_login(exam_env["st_cse"].user)
    resp = client.get(reverse("exams:timetable"))
    body = resp.content.decode()
    assert "EXM-PUB" in body
    assert "EXM-DRAFT" not in body
    assert "EXM-OTHER" not in body

    csv_resp = client.get(reverse("exams:timetable_csv"))
    assert csv_resp.status_code == 200
    assert "EXM-PUB" in csv_resp.content.decode()
    assert "EXM-DRAFT" not in csv_resp.content.decode()

    # Staff can toggle publish and create audit entry
    client.force_login(exam_env["staff"])
    toggle = client.post(reverse("exams:toggle_publish", args=[e_pub.pk]))
    assert toggle.status_code == 302
    e_pub.refresh_from_db()
    assert not e_pub.is_published
    assert AuditLog.objects.filter(action="EXAM_PUBLISH_TOGGLED", object_id=str(e_pub.pk)).exists()
