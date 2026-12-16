from datetime import timedelta
from decimal import Decimal
import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import Course
from apps.fees.models import ExamFee
from apps.results.models import Result
from apps.results.services import calculate_semester_summary
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


@pytest.fixture
def academic_records(db):
    course = Course.objects.create(code="CSE", name="B.Tech CSE", department="CSE")
    sem5 = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027", is_current=True)
    sub1 = Subject.objects.create(code="CS501", name="Data Structures", course=course, semester=sem5, credits=Decimal("4.0"))
    sub2 = Subject.objects.create(code="CS502", name="DBMS", course=course, semester=sem5, credits=Decimal("4.0"))
    sub3 = Subject.objects.create(code="CS503", name="OS", course=course, semester=sem5, credits=Decimal("2.0"))

    user = User.objects.create_user(username="s1", email="s1@edu.test", password="Password@123", role=User.Role.STUDENT)
    student = Student.objects.create(
        user=user, student_id="CSE1001", full_name="Rahul Kumar", email="s1@edu.test",
        course=course, department="CSE", year=3, semester=sem5,
    )
    return {"sem5": sem5, "sub1": sub1, "sub2": sub2, "sub3": sub3, "student": student}


@pytest.mark.django_db
def test_result_auto_grading_sgpa_and_draft_isolation(client, academic_records):
    st = academic_records["student"]
    sem = academic_records["sem5"]

    r1 = Result.objects.create(student=st, semester=sem, subject=academic_records["sub1"], marks=Decimal("92.00"), publication_status=Result.PublicationStatus.PUBLISHED)
    r2 = Result.objects.create(student=st, semester=sem, subject=academic_records["sub2"], marks=Decimal("32.00"), publication_status=Result.PublicationStatus.PUBLISHED)
    r3 = Result.objects.create(student=st, semester=sem, subject=academic_records["sub3"], marks=Decimal("85.00"), publication_status=Result.PublicationStatus.DRAFT)

    assert r1.grade == "O"
    assert r1.grade_point == Decimal("10.00")
    assert r2.grade == "F"
    assert r2.result_status == Result.ResultStatus.BACKLOG

    summary = calculate_semester_summary(st, include_draft=False)
    assert len(summary["results"]) == 2
    assert summary["backlogs"] == 1
    # Weighted SGPA: (10*4 + 0*4) / 8 = 5.00
    assert summary["sgpa"] == Decimal("5.00")

    client.force_login(st.user)
    resp = client.get(reverse("results:list"))
    body = resp.content.decode()
    assert "Data Structures" in body
    assert "CS503" not in body  # Draft result must stay hidden


@pytest.mark.django_db
def test_fee_calculation_and_status_transitions(academic_records):
    st = academic_records["student"]
    sem = academic_records["sem5"]
    today = timezone.localdate()

    fee_pending = ExamFee.objects.create(student=st, semester=sem, amount=Decimal("2500.00"), paid_amount=Decimal("0.00"), due_date=today + timedelta(days=5))
    assert fee_pending.payment_status == ExamFee.PaymentStatus.PENDING
    assert fee_pending.pending_amount == Decimal("2500.00")

    fee_pending.paid_amount = Decimal("1000.00")
    fee_pending.save()
    assert fee_pending.payment_status == ExamFee.PaymentStatus.PARTIALLY_PAID
    assert fee_pending.pending_amount == Decimal("1500.00")

    fee_pending.paid_amount = Decimal("2500.00")
    fee_pending.save()
    assert fee_pending.payment_status == ExamFee.PaymentStatus.PAID
    assert fee_pending.pending_amount == Decimal("0.00")

    fee_overdue = ExamFee.objects.create(student=st, semester=sem, fee_type=ExamFee.FeeType.SUPPLEMENTARY, amount=Decimal("750.00"), paid_amount=Decimal("0.00"), due_date=today - timedelta(days=2))
    assert fee_overdue.payment_status == ExamFee.PaymentStatus.OVERDUE
