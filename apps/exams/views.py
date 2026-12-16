import csv
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.courses.models import Course
from apps.exams.forms import ExamForm
from apps.exams.models import Exam
from apps.semesters.models import Semester
from apps.subjects.models import Subject


def _filter_exams_for_request(request):
    qs = Exam.objects.select_related("course", "semester", "subject")
    student = getattr(request.user, "student_profile", None)

    if request.user.is_student and student:
        qs = qs.filter(is_published=True, course=student.course, semester=student.semester)
    elif request.user.is_student:
        qs = qs.none()

    q = request.GET.get("q", "").strip()
    course_id = request.GET.get("course", "")
    semester_id = request.GET.get("semester", "")
    subject_id = request.GET.get("subject", "")
    exam_date = request.GET.get("date", "")
    exam_type = request.GET.get("exam_type", "")

    if q:
        qs = qs.filter(
            Q(exam_id__icontains=q)
            | Q(subject__name__icontains=q)
            | Q(subject__code__icontains=q)
            | Q(room__icontains=q)
            | Q(building__icontains=q)
        )
    if course_id and not request.user.is_student:
        qs = qs.filter(course_id=course_id)
    if semester_id and not request.user.is_student:
        qs = qs.filter(semester_id=semester_id)
    if subject_id:
        qs = qs.filter(subject_id=subject_id)
    if exam_date:
        qs = qs.filter(exam_date=exam_date)
    if exam_type:
        qs = qs.filter(exam_type=exam_type)

    return qs


class TimetableView(LoginRequiredMixin, View):
    template_name = "exams/timetable.html"

    def get(self, request):
        qs = _filter_exams_for_request(request)
        paginator = Paginator(qs, 20)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "courses": Course.objects.filter(status="ACTIVE"),
                "semesters": Semester.objects.all(),
                "subjects": Subject.objects.filter(status="ACTIVE"),
                "exam_types": Exam.ExamType.choices,
                "filters": {
                    "q": request.GET.get("q", ""),
                    "course": request.GET.get("course", ""),
                    "semester": request.GET.get("semester", ""),
                    "subject": request.GET.get("subject", ""),
                    "date": request.GET.get("date", ""),
                    "exam_type": request.GET.get("exam_type", ""),
                },
            },
        )


class TimetablePrintView(LoginRequiredMixin, View):
    template_name = "exams/timetable_print.html"

    def get(self, request):
        exams = _filter_exams_for_request(request)
        return render(request, self.template_name, {"exams": exams})


class TimetableDownloadCSVView(LoginRequiredMixin, View):
    def get(self, request):
        exams = _filter_exams_for_request(request)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="exam_timetable.csv"'
        writer = csv.writer(response)
        writer.writerow([
            "Exam ID", "Course", "Semester", "Subject Code", "Subject",
            "Exam Type", "Date", "Start Time", "End Time", "Room", "Building", "Session", "Status"
        ])
        for exam in exams:
            writer.writerow([
                exam.exam_id,
                exam.course.code,
                exam.semester.name,
                exam.subject.code,
                exam.subject.name,
                exam.get_exam_type_display(),
                exam.exam_date.isoformat(),
                exam.start_time.strftime("%H:%M"),
                exam.end_time.strftime("%H:%M"),
                exam.room,
                exam.building,
                exam.exam_session,
                exam.get_status_display(),
            ])
        return response


class ExamCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "exams/exam_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": ExamForm(), "title": "Schedule Examination"})

    def post(self, request):
        form = ExamForm(request.POST)
        if form.is_valid():
            exam = form.save()
            log_audit_event(
                request.user,
                "EXAM_CREATED",
                exam,
                new_value={"exam_id": exam.exam_id, "date": exam.exam_date.isoformat(), "room": exam.room},
                request=request,
            )
            messages.success(request, f"Examination {exam.exam_id} scheduled.")
            return redirect("exams:timetable")
        return render(request, self.template_name, {"form": form, "title": "Schedule Examination"})


class ExamUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "exams/exam_form.html"

    def get(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk)
        return render(request, self.template_name, {"form": ExamForm(instance=exam), "title": f"Edit {exam.exam_id}"})

    def post(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk)
        old = {
            "exam_date": exam.exam_date.isoformat(),
            "start_time": exam.start_time.strftime("%H:%M"),
            "room": exam.room,
            "is_published": exam.is_published,
        }
        form = ExamForm(request.POST, instance=exam)
        if form.is_valid():
            exam = form.save()
            log_audit_event(
                request.user,
                "EXAM_UPDATED",
                exam,
                old_value=old,
                new_value={
                    "exam_date": exam.exam_date.isoformat(),
                    "start_time": exam.start_time.strftime("%H:%M"),
                    "room": exam.room,
                    "is_published": exam.is_published,
                },
                request=request,
            )
            messages.success(request, f"Examination {exam.exam_id} updated.")
            return redirect("exams:timetable")
        return render(request, self.template_name, {"form": form, "title": f"Edit {exam.exam_id}"})


class ExamTogglePublishView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")

    def post(self, request, pk):
        exam = get_object_or_404(Exam, pk=pk)
        old_state = exam.is_published
        exam.is_published = not exam.is_published
        exam.save(update_fields=["is_published"])
        log_audit_event(
            request.user,
            "EXAM_PUBLISH_TOGGLED",
            exam,
            old_value={"is_published": old_state},
            new_value={"is_published": exam.is_published},
            request=request,
        )
        state_str = "published" if exam.is_published else "unpublished"
        messages.success(request, f"Examination {exam.exam_id} is now {state_str}.")
        return redirect("exams:timetable")
