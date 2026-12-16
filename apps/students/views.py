from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.courses.models import Course
from apps.semesters.models import Semester
from apps.students.forms import StudentManageForm
from apps.students.models import Student


class StudentListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "students/student_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        course_id = request.GET.get("course", "")
        semester_id = request.GET.get("semester", "")
        status = request.GET.get("status", "")

        qs = Student.objects.select_related("course", "semester", "user")
        if q:
            qs = qs.filter(
                Q(student_id__icontains=q)
                | Q(full_name__icontains=q)
                | Q(department__icontains=q)
                | Q(email__icontains=q)
            )
        if course_id:
            qs = qs.filter(course_id=course_id)
        if semester_id:
            qs = qs.filter(semester_id=semester_id)
        if status:
            qs = qs.filter(status=status)

        paginator = Paginator(qs, 20)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "courses": Course.objects.filter(status="ACTIVE"),
                "semesters": Semester.objects.all(),
                "statuses": Student.Status.choices,
                "q": q,
                "selected_course": course_id,
                "selected_semester": semester_id,
                "selected_status": status,
            },
        )


class StudentDetailView(RoleRequiredMixin, View):
    allowed_roles = ("STUDENT", "STAFF", "ADMIN")
    template_name = "students/student_detail.html"

    def get(self, request, pk):
        student = get_object_or_404(Student.objects.select_related("course", "semester", "user"), pk=pk)
        if request.user.is_student and student.user_id != request.user.id:
            raise PermissionDenied("You are only authorized to view your own student profile.")
        return render(request, self.template_name, {"student": student})


class StudentCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "students/student_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": StudentManageForm(), "title": "Add Student"})

    def post(self, request):
        form = StudentManageForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            log_audit_event(
                request.user,
                "STUDENT_CREATED",
                student,
                new_value={"student_id": student.student_id, "course": student.course.code},
                request=request,
            )
            messages.success(request, f"Student {student.student_id} ({student.full_name}) added.")
            return redirect("students:list")
        return render(request, self.template_name, {"form": form, "title": "Add Student"})


class StudentUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "students/student_form.html"

    def get(self, request, pk):
        student = get_object_or_404(Student, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": StudentManageForm(instance=student), "title": f"Edit {student.student_id}", "student": student},
        )

    def post(self, request, pk):
        student = get_object_or_404(Student, pk=pk)
        old = {"semester": str(student.semester), "status": student.status}
        form = StudentManageForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            student = form.save()
            log_audit_event(
                request.user,
                "STUDENT_UPDATED",
                student,
                old_value=old,
                new_value={"semester": str(student.semester), "status": student.status},
                request=request,
            )
            messages.success(request, f"Student {student.student_id} updated.")
            return redirect("students:detail", pk=student.pk)
        return render(
            request,
            self.template_name,
            {"form": form, "title": f"Edit {student.student_id}", "student": student},
        )
