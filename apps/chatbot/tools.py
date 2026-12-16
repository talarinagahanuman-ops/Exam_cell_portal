from django.db.models import Q
from django.utils import timezone

from apps.academic_calendar.models import CalendarEvent
from apps.chatbot.models import KnowledgeFAQ
from apps.chatbot.rag import retrieve_relevant_chunks
from apps.exams.models import Exam
from apps.fees.services import get_student_fee_summary
from apps.notifications.services import get_visible_notifications_for_user
from apps.results.services import calculate_semester_summary


def get_student_profile(user) -> dict | None:
    student = getattr(user, "student_profile", None)
    if not student:
        return None
    return {
        "student_id": student.student_id,
        "name": student.full_name,
        "course": student.course.name,
        "course_code": student.course.code,
        "department": student.department,
        "year": student.year,
        "semester": student.semester.name,
        "academic_year": student.academic_year,
        "section": student.section,
        "status": student.get_status_display(),
    }


def get_upcoming_exams(user, limit: int = 10) -> list[dict]:
    today = timezone.localdate()
    qs = Exam.objects.select_related("subject", "course", "semester").filter(
        is_published=True,
        exam_date__gte=today,
    ).exclude(status=Exam.Status.CANCELLED)

    if user.is_student:
        student = getattr(user, "student_profile", None)
        if not student:
            return []
        qs = qs.filter(course=student.course, semester=student.semester)

    return [
        {
            "exam_id": e.exam_id,
            "subject_code": e.subject.code,
            "subject_name": e.subject.name,
            "course": e.course.code,
            "semester": e.semester.name,
            "exam_type": e.get_exam_type_display(),
            "date": e.exam_date.strftime("%d %B %Y"),
            "iso_date": e.exam_date.isoformat(),
            "start_time": e.start_time.strftime("%I:%M %p").lstrip("0"),
            "end_time": e.end_time.strftime("%I:%M %p").lstrip("0"),
            "room": e.room,
            "building": e.building,
            "status": e.get_status_display(),
        }
        for e in qs.order_by("exam_date", "start_time")[:limit]
    ]


def get_exam_fee_status(user) -> dict | None:
    if not user.is_student:
        return None
    student = getattr(user, "student_profile", None)
    if not student:
        return None
    summary = get_student_fee_summary(student)
    return {
        "student_id": student.student_id,
        "semester": student.semester.name,
        "total_fee": str(summary["total_fee"]),
        "total_paid": str(summary["total_paid"]),
        "total_pending": str(summary["total_pending"]),
        "overall_status": summary["overall_status"],
        "items": [
            {
                "fee_type": f.get_fee_type_display(),
                "semester": f.semester.name,
                "amount": str(f.amount),
                "paid_amount": str(f.paid_amount),
                "pending_amount": str(f.pending_amount),
                "due_date": f.due_date.strftime("%d %B %Y"),
                "status": f.get_payment_status_display(),
            }
            for f in summary["fees"]
        ],
    }


def get_results(user) -> dict | None:
    if not user.is_student:
        return None
    student = getattr(user, "student_profile", None)
    if not student:
        return None
    summary = calculate_semester_summary(student, include_draft=False)
    return {
        "student_id": student.student_id,
        "cgpa": str(summary["cgpa"]),
        "percentage": str(summary["percentage"]),
        "overall_status": summary["overall_status"],
        "total_backlogs": summary["total_backlogs"],
        "subjects": [
            {
                "semester": r.semester.name,
                "subject_code": r.subject.code,
                "subject_name": r.subject.name,
                "marks": str(r.marks),
                "maximum_marks": str(r.maximum_marks),
                "grade": r.grade,
                "grade_point": str(r.grade_point),
                "status": r.get_result_status_display(),
            }
            for r in summary["results"]
        ],
    }


def get_notifications(user, limit: int = 6) -> list[dict]:
    qs = get_visible_notifications_for_user(user)[:limit]
    return [
        {
            "title": n.title,
            "category": n.get_category_display(),
            "priority": n.get_priority_display(),
            "published_date": n.published_date.strftime("%d %B %Y"),
            "expiry_date": n.expiry_date.strftime("%d %B %Y") if n.expiry_date else None,
            "description": n.description[:300],
        }
        for n in qs
    ]


def get_calendar_events(user, limit: int = 8) -> list[dict]:
    today = timezone.localdate()
    qs = CalendarEvent.objects.filter(is_published=True, start_date__gte=today)
    student = getattr(user, "student_profile", None)
    if user.is_student and student:
        qs = qs.filter(Q(course__isnull=True) | Q(course=student.course))
    return [
        {
            "title": ev.title,
            "category": ev.get_category_display(),
            "start_date": ev.start_date.strftime("%d %B %Y"),
            "end_date": ev.end_date.strftime("%d %B %Y") if ev.end_date else None,
            "description": ev.description[:200],
        }
        for ev in qs.order_by("start_date")[:limit]
    ]


def search_official_documents(query: str, top_k: int = 4) -> list[dict]:
    return retrieve_relevant_chunks(query, top_k=top_k)


def search_faqs(query: str, limit: int = 3) -> list[dict]:
    words = [w for w in query.lower().split() if len(w) > 3]
    if not words:
        return []
    q_filter = Q()
    for w in words[:6]:
        q_filter |= Q(question__icontains=w) | Q(answer__icontains=w)
    faqs = KnowledgeFAQ.objects.filter(is_published=True).filter(q_filter)[:limit]
    return [{"question": f.question, "answer": f.answer, "category": f.category} for f in faqs]
