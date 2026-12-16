import json
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from apps.academic_calendar.models import CalendarEvent
from apps.audit.models import AuditLog
from apps.chatbot.models import KnowledgeFAQ
from apps.core.models import PortalSetting
from apps.core.permissions import RoleRequiredMixin
from apps.courses.models import Course
from apps.exams.models import Exam
from apps.fees.models import ExamFee
from apps.fees.services import get_student_fee_summary
from apps.notifications.services import get_unread_notification_count, get_visible_notifications_for_user
from apps.results.models import Result
from apps.results.services import calculate_semester_summary
from apps.students.models import Student


class HomeView(View):
    template_name = "public/home.html"

    def get(self, request):
        today = timezone.localdate()
        public_notifications = get_visible_notifications_for_user(None)[:4]
        upcoming_events = CalendarEvent.objects.filter(
            is_published=True, start_date__gte=today
        ).order_by("start_date")[:5]
        faqs = KnowledgeFAQ.objects.filter(is_published=True)[:4]
        return render(
            request,
            self.template_name,
            {
                "public_notifications": public_notifications,
                "upcoming_events": upcoming_events,
                "faqs": faqs,
            },
        )


class AboutView(View):
    template_name = "public/about.html"

    def get(self, request):
        return render(request, self.template_name)


class FaqView(View):
    template_name = "public/faq.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        faqs = KnowledgeFAQ.objects.filter(is_published=True)
        if q:
            faqs = faqs.filter(Q(question__icontains=q) | Q(answer__icontains=q))
        return render(request, self.template_name, {"faqs": faqs, "q": q})


class ContactView(View):
    template_name = "public/contact.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        name = request.POST.get("name", "").strip()
        if name:
            messages.success(
                request,
                "Your inquiry has been logged for the Examination Cell Help Desk. We will respond via institutional email.",
            )
        return redirect("core:contact")


class DashboardRedirectView(LoginRequiredMixin, View):
    def get(self, request):
        if request.user.is_exam_staff:
            return redirect("core:admin_dashboard")
        return redirect("core:student_dashboard")


class StudentDashboardView(RoleRequiredMixin, View):
    allowed_roles = ("STUDENT", "STAFF", "ADMIN")
    template_name = "dashboard/student_dashboard.html"

    def get(self, request):
        student = getattr(request.user, "student_profile", None)
        if not student:
            if request.user.is_exam_staff:
                return redirect("core:admin_dashboard")
            return render(request, self.template_name, {"student": None})

        today = timezone.localdate()
        upcoming_exams = list(
            Exam.objects.select_related("subject", "semester", "course")
            .filter(
                is_published=True,
                course=student.course,
                semester=student.semester,
                exam_date__gte=today,
            )
            .exclude(status=Exam.Status.CANCELLED)
            .order_by("exam_date", "start_time")[:6]
        )
        next_exam = upcoming_exams[0] if upcoming_exams else None

        fee_summary = get_student_fee_summary(student)
        result_summary = calculate_semester_summary(student, include_draft=False)
        notifications = get_visible_notifications_for_user(request.user)[:5]
        unread_count = get_unread_notification_count(request.user)
        calendar_events = CalendarEvent.objects.filter(
            is_published=True, start_date__gte=today
        ).filter(
            Q(course__isnull=True) | Q(course=student.course)
        ).order_by("start_date")[:5]

        return render(
            request,
            self.template_name,
            {
                "student": student,
                "next_exam": next_exam,
                "upcoming_exams": upcoming_exams,
                "fee_summary": fee_summary,
                "result_summary": result_summary,
                "notifications": notifications,
                "unread_count": unread_count,
                "calendar_events": calendar_events,
            },
        )


class AdminDashboardView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "dashboard/admin_dashboard.html"

    def get(self, request):
        today = timezone.localdate()
        total_students = Student.objects.filter(status=Student.Status.ACTIVE).count()
        total_courses = Course.objects.filter(status=Course.Status.ACTIVE).count()
        upcoming_exams = Exam.objects.filter(exam_date__gte=today).exclude(status=Exam.Status.CANCELLED).count()
        published_results = Result.objects.filter(publication_status=Result.PublicationStatus.PUBLISHED).count()
        pending_fees_count = ExamFee.objects.filter(
            payment_status__in=[
                ExamFee.PaymentStatus.PENDING,
                ExamFee.PaymentStatus.PARTIALLY_PAID,
                ExamFee.PaymentStatus.OVERDUE,
            ]
        ).count()
        unread_notifications = get_unread_notification_count(request.user)

        # Chart 1: Students by Course
        course_stats = list(
            Course.objects.annotate(count=Count("students")).values("code", "count").order_by("-count")
        )

        # Chart 2: Exam Statistics by Type
        exam_stats = list(
            Exam.objects.values("exam_type").annotate(count=Count("id")).order_by("exam_type")
        )

        # Chart 3: Result Pass/Fail Statistics
        result_stats = list(
            Result.objects.filter(publication_status=Result.PublicationStatus.PUBLISHED)
            .values("result_status")
            .annotate(count=Count("id"))
        )

        # Chart 4: Fee Collection
        fee_agg = ExamFee.objects.exclude(payment_status=ExamFee.PaymentStatus.CANCELLED).aggregate(
            total_billed=Sum("amount"),
            total_collected=Sum("paid_amount"),
        )
        billed = float(fee_agg["total_billed"] or 0)
        collected = float(fee_agg["total_collected"] or 0)
        pending_amt = max(0.0, billed - collected)

        recent_audits = AuditLog.objects.select_related("user")[:8]

        charts_data = {
            "students_by_course": {
                "labels": [c["code"] for c in course_stats],
                "data": [c["count"] for c in course_stats],
            },
            "exams_by_type": {
                "labels": [e["exam_type"].title() for e in exam_stats],
                "data": [e["count"] for e in exam_stats],
            },
            "results_breakdown": {
                "labels": [r["result_status"].title() for r in result_stats],
                "data": [r["count"] for r in result_stats],
            },
            "fee_collection": {
                "labels": ["Collected (INR)", "Pending (INR)"],
                "data": [collected, pending_amt],
            },
        }

        return render(
            request,
            self.template_name,
            {
                "stats": {
                    "total_students": total_students,
                    "total_courses": total_courses,
                    "upcoming_exams": upcoming_exams,
                    "published_results": published_results,
                    "pending_fees_count": pending_fees_count,
                    "unread_notifications": unread_notifications,
                },
                "charts_json": json.dumps(charts_data),
                "recent_audits": recent_audits,
            },
        )


class SystemSettingsView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "core/settings.html"

    def get(self, request):
        settings_list = PortalSetting.objects.all()
        return render(request, self.template_name, {"settings_list": settings_list})

    def post(self, request):
        key = request.POST.get("key", "").strip()
        value = request.POST.get("value", "").strip()
        description = request.POST.get("description", "").strip()
        if key:
            PortalSetting.objects.update_or_create(
                key=key,
                defaults={"value": value, "description": description},
            )
            messages.success(request, f"Setting '{key}' saved.")
        return redirect("core:system_settings")


def health_check(request):
    return JsonResponse({"status": "ok", "service": "exam-cell-portal"})


def error_400(request, exception=None):
    return render(request, "errors/400.html", status=400)


def error_401(request, exception=None):
    return render(request, "errors/401.html", status=401)


def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)


def error_500(request):
    return render(request, "errors/500.html", status=500)
