from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.courses.forms import CourseForm
from apps.courses.models import Course


class CourseListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "courses/course_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        qs = Course.objects.annotate(
            student_count=Count("students", distinct=True),
            subject_count=Count("subjects", distinct=True),
        )
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(department__icontains=q))
        return render(request, self.template_name, {"courses": qs, "q": q})


class CourseCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "courses/course_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": CourseForm(), "title": "Add Course"})

    def post(self, request):
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save()
            log_audit_event(request.user, "COURSE_CREATED", course, new_value={"code": course.code}, request=request)
            messages.success(request, f"Course {course.name} created.")
            return redirect("courses:list")
        return render(request, self.template_name, {"form": form, "title": "Add Course"})


class CourseUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "courses/course_form.html"

    def get(self, request, pk):
        course = get_object_or_404(Course, pk=pk)
        return render(request, self.template_name, {"form": CourseForm(instance=course), "title": f"Edit {course.code}"})

    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk)
        old = {"name": course.name, "status": course.status}
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            course = form.save()
            log_audit_event(
                request.user,
                "COURSE_UPDATED",
                course,
                old_value=old,
                new_value={"name": course.name, "status": course.status},
                request=request,
            )
            messages.success(request, f"Course {course.code} updated.")
            return redirect("courses:list")
        return render(request, self.template_name, {"form": form, "title": f"Edit {course.code}"})
