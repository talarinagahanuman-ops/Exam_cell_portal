from datetime import time, timedelta
from decimal import Decimal
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.chatbot.models import ChatConversation
from apps.chatbot.rag import index_document, retrieve_relevant_chunks
from apps.chatbot.services import process_chat_message
from apps.courses.models import Course
from apps.documents.models import OfficialDocument
from apps.exams.models import Exam
from apps.fees.models import ExamFee
from apps.results.models import Result
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


@pytest.fixture
def chatbot_env(db, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    course = Course.objects.create(code="BTECH-CSE", name="B.Tech Computer Science", department="CSE")
    sem5 = Semester.objects.create(number=5, name="Semester 5", academic_year="2026-2027", is_current=True)
    sub = Subject.objects.create(code="CS501", name="Data Structures", course=course, semester=sem5)
    user = User.objects.create_user(username="cse1001", email="rahul@edu.test", password="Password@123", role=User.Role.STUDENT, first_name="Rahul", last_name="Kumar")
    student = Student.objects.create(user=user, student_id="CSE1001", full_name="Rahul Kumar", email="rahul@edu.test", course=course, department="CSE", year=3, semester=sem5)

    today = timezone.localdate()
    Exam.objects.create(
        exam_id="EXM-DS", course=course, semester=sem5, subject=sub,
        exam_date=today + timedelta(days=2), start_time=time(10, 0), end_time=time(13, 0),
        room="204", building="Main Block", is_published=True,
    )
    ExamFee.objects.create(
        student=student, semester=sem5, amount=Decimal("2500.00"), paid_amount=Decimal("0.00"),
        due_date=today + timedelta(days=7),
    )
    Result.objects.create(
        student=student, semester=sem5, subject=sub, marks=Decimal("95.00"),
        publication_status=Result.PublicationStatus.DRAFT,
    )

    rules_file = SimpleUploadedFile(
        "revaluation_rules.txt",
        b"Revaluation Procedure: Students can apply for revaluation within 10 working days of result publication by paying INR 600 per subject.",
        content_type="text/plain",
    )
    doc = OfficialDocument.objects.create(
        title="Revaluation Rules",
        category=OfficialDocument.Category.REVALUATION,
        file=rules_file,
        version="2026.1",
        published_status=OfficialDocument.Status.PUBLISHED,
        extracted_text="Revaluation Procedure: Students can apply for revaluation within 10 working days of result publication by paying INR 600 per subject.",
    )
    index_document(doc)
    return {"user": user, "student": student}


@pytest.mark.django_db
def test_chatbot_uses_authoritative_db_and_hides_draft_results(chatbot_env):
    user = chatbot_env["user"]
    conv = ChatConversation.objects.create(user=user)

    exam_reply = process_chat_message(user, conv, "When is my next exam?")
    assert "Data Structures" in exam_reply.content
    assert "204" in exam_reply.content

    fee_reply = process_chat_message(user, conv, "How much exam fee do I have to pay?")
    assert "2500.00" in fee_reply.content
    assert "Pending" in fee_reply.content

    # Draft results must NOT be leaked by chatbot
    res_reply = process_chat_message(user, conv, "What is my result?")
    assert "95" not in res_reply.content
    assert "No published results" in res_reply.content


@pytest.mark.django_db
def test_chatbot_rag_retrieval_and_anti_hallucination_fallback(chatbot_env):
    user = chatbot_env["user"]
    conv = ChatConversation.objects.create(user=user)

    chunks = retrieve_relevant_chunks("What is the revaluation procedure?")
    assert len(chunks) >= 1
    assert "Revaluation Rules" in chunks[0]["title"]

    rag_reply = process_chat_message(user, conv, "What is the revaluation procedure?")
    assert "10 working days" in rag_reply.content
    assert any("Revaluation Rules" in s["label"] for s in rag_reply.sources)

    unknown_reply = process_chat_message(user, conv, "What is the canteen pizza price?")
    assert "could not confirm" in unknown_reply.content.lower()


@pytest.mark.django_db
def test_chat_history_management_views(client, chatbot_env):
    client.force_login(chatbot_env["user"])
    client.post(reverse("chatbot:new"))
    assert ChatConversation.objects.filter(user=chatbot_env["user"]).count() == 1

    conv = ChatConversation.objects.filter(user=chatbot_env["user"]).first()
    client.post(reverse("chatbot:delete", args=[conv.pk]))
    assert ChatConversation.objects.filter(user=chatbot_env["user"]).count() == 0
