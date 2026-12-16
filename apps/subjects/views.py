from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.courses.models import Course
from apps.semesters.models import Semester
from apps.subjects.forms import SubjectForm
from apps.subjects.models import Subject


class SubjectListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "subjects/subject_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        course_id = request.GET.get("course", "")
        semester_id = request.GET.get("semester", "")
        qs = Subject.objects.select_related("course", "semester")
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q))
        if course_id:
            qs = qs.filter(course_id=course_id)
        if semester_id:
            qs = qs.filter(semester_id=semester_id)

        paginator = Paginator(qs, 25)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "courses": Course.objects.filter(status="ACTIVE"),
                "semesters": Semester.objects.all(),
                "q": q,
                "selected_course": course_id,
                "selected_semester": semester_id,
            },
        )


class SubjectCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "subjects/subject_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": SubjectForm(), "title": "Add Subject"})

    def post(self, request):
        form = SubjectForm(request.POST)
        if form.is_valid():
            subj = form.save()
            log_audit_event(request.user, "SUBJECT_CREATED", subj, new_value={"code": subj.code}, request=request)
            messages.success(request, f"Subject {subj.code} created.")
            return redirect("subjects:list")
        return render(request, self.template_name, {"form": form, "title": "Add Subject"})


class SubjectUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "subjects/subject_form.html"

    def get(self, request, pk):
        subj = get_object_or_404(Subject, pk=pk)
        return render(request, self.template_name, {"form": SubjectForm(instance=subj), "title": f"Edit {subj.code}"})

    def post(self, request, pk):
        subj = get_object_or_404(Subject, pk=pk)
        form = SubjectForm(request.POST, instance=subj)
        if form.is_valid():
            subj = form.save()
            log_audit_event(request.user, "SUBJECT_UPDATED", subj, new_value={"code": subj.code}, request=request)
            messages.success(request, f"Subject {subj.code} updated.")
            return redirect("subjects:list")
        return render(request, self.template_name, {"form": form, "title": f"Edit {subj.code}"})
