from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.results.forms import ResultForm
from apps.results.models import Result
from apps.results.services import calculate_semester_summary
from apps.semesters.models import Semester
from apps.students.models import Student


class ResultListView(LoginRequiredMixin, View):
    template_name = "results/result_list.html"

    def get(self, request):
        user = request.user
        semester_id = request.GET.get("semester", "")
        q = request.GET.get("q", "").strip()
        pub_status = request.GET.get("status", "")

        if user.is_student:
            student = getattr(user, "student_profile", None)
            if not student:
                return render(request, self.template_name, {"summary": None, "semesters": Semester.objects.all()})

            selected_sem = Semester.objects.filter(pk=semester_id).first() if semester_id else None
            summary = calculate_semester_summary(student, semester=selected_sem, include_draft=False)
            return render(
                request,
                self.template_name,
                {
                    "student": student,
                    "summary": summary,
                    "semesters": Semester.objects.all(),
                    "selected_semester": semester_id,
                },
            )

        # Staff / Admin management view
        qs = Result.objects.select_related("student", "semester", "subject")
        if q:
            qs = qs.filter(
                Q(student__student_id__icontains=q)
                | Q(student__full_name__icontains=q)
                | Q(subject__code__icontains=q)
                | Q(subject__name__icontains=q)
            )
        if semester_id:
            qs = qs.filter(semester_id=semester_id)
        if pub_status:
            qs = qs.filter(publication_status=pub_status)

        paginator = Paginator(qs, 25)
        return render(
            request,
            "results/result_manage.html",
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "semesters": Semester.objects.all(),
                "pub_statuses": Result.PublicationStatus.choices,
                "q": q,
                "selected_semester": semester_id,
                "selected_status": pub_status,
            },
        )


class StudentTranscriptView(LoginRequiredMixin, View):
    template_name = "results/result_list.html"

    def get(self, request, student_id):
        student = get_object_or_404(Student, pk=student_id)
        if request.user.is_student and student.user_id != request.user.id:
            raise PermissionDenied("You cannot view another student's results.")
        summary = calculate_semester_summary(student, include_draft=not request.user.is_student)
        return render(
            request,
            self.template_name,
            {
                "student": student,
                "summary": summary,
                "semesters": Semester.objects.all(),
                "selected_semester": "",
            },
        )


class ResultCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "results/result_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": ResultForm(), "title": "Add Examination Result"})

    def post(self, request):
        form = ResultForm(request.POST)
        if form.is_valid():
            result = form.save()
            log_audit_event(
                request.user,
                "RESULT_CREATED",
                result,
                new_value={
                    "student": result.student.student_id,
                    "subject": result.subject.code,
                    "marks": str(result.marks),
                    "publication_status": result.publication_status,
                },
                request=request,
            )
            messages.success(request, f"Result saved for {result.student.student_id} - {result.subject.code}.")
            return redirect("results:list")
        return render(request, self.template_name, {"form": form, "title": "Add Examination Result"})


class ResultUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "results/result_form.html"

    def get(self, request, pk):
        result = get_object_or_404(Result, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": ResultForm(instance=result), "title": f"Edit Result: {result.student.student_id}"},
        )

    def post(self, request, pk):
        result = get_object_or_404(Result, pk=pk)
        old = {"marks": str(result.marks), "publication_status": result.publication_status}
        form = ResultForm(request.POST, instance=result)
        if form.is_valid():
            result = form.save()
            log_audit_event(
                request.user,
                "RESULT_UPDATED",
                result,
                old_value=old,
                new_value={"marks": str(result.marks), "publication_status": result.publication_status},
                request=request,
            )
            messages.success(request, "Result updated.")
            return redirect("results:list")
        return render(
            request,
            self.template_name,
            {"form": form, "title": f"Edit Result: {result.student.student_id}"},
        )


class ResultPublishView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")

    def post(self, request, pk):
        result = get_object_or_404(Result, pk=pk)
        old_status = result.publication_status
        result.publication_status = Result.PublicationStatus.PUBLISHED
        result.published_date = timezone.now()
        result.save()
        log_audit_event(
            request.user,
            "RESULT_PUBLISHED",
            result,
            old_value={"publication_status": old_status},
            new_value={"publication_status": result.publication_status},
            request=request,
        )
        messages.success(request, f"Published result for {result.student.student_id} ({result.subject.code}).")
        return redirect("results:list")
