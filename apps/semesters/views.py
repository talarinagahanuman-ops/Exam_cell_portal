from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.semesters.forms import SemesterForm
from apps.semesters.models import Semester


class SemesterListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "semesters/semester_list.html"

    def get(self, request):
        semesters = Semester.objects.all()
        return render(request, self.template_name, {"semesters": semesters})


class SemesterCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "semesters/semester_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": SemesterForm(), "title": "Add Semester"})

    def post(self, request):
        form = SemesterForm(request.POST)
        if form.is_valid():
            sem = form.save()
            log_audit_event(request.user, "SEMESTER_CREATED", sem, new_value={"name": str(sem)}, request=request)
            messages.success(request, f"{sem} created.")
            return redirect("semesters:list")
        return render(request, self.template_name, {"form": form, "title": "Add Semester"})


class SemesterUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "semesters/semester_form.html"

    def get(self, request, pk):
        sem = get_object_or_404(Semester, pk=pk)
        return render(request, self.template_name, {"form": SemesterForm(instance=sem), "title": f"Edit {sem}"})

    def post(self, request, pk):
        sem = get_object_or_404(Semester, pk=pk)
        form = SemesterForm(request.POST, instance=sem)
        if form.is_valid():
            sem = form.save()
            log_audit_event(request.user, "SEMESTER_UPDATED", sem, new_value={"name": str(sem)}, request=request)
            messages.success(request, f"{sem} updated.")
            return redirect("semesters:list")
        return render(request, self.template_name, {"form": form, "title": f"Edit {sem}"})
