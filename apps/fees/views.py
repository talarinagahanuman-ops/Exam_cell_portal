from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.fees.forms import ExamFeeForm
from apps.fees.models import ExamFee
from apps.fees.services import get_student_fee_summary
from apps.semesters.models import Semester


class FeeListView(LoginRequiredMixin, View):
    template_name = "fees/fee_list.html"

    def get(self, request):
        if request.user.is_student:
            student = getattr(request.user, "student_profile", None)
            summary = get_student_fee_summary(student) if student else None
            return render(request, self.template_name, {"student": student, "summary": summary})

        q = request.GET.get("q", "").strip()
        status = request.GET.get("status", "")
        semester_id = request.GET.get("semester", "")
        qs = ExamFee.objects.select_related("student", "semester")
        if q:
            qs = qs.filter(
                Q(student__student_id__icontains=q)
                | Q(student__full_name__icontains=q)
                | Q(transaction_id__icontains=q)
            )
        if status:
            qs = qs.filter(payment_status=status)
        if semester_id:
            qs = qs.filter(semester_id=semester_id)

        paginator = Paginator(qs, 20)
        return render(
            request,
            "fees/fee_manage.html",
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "statuses": ExamFee.PaymentStatus.choices,
                "semesters": Semester.objects.all(),
                "q": q,
                "selected_status": status,
                "selected_semester": semester_id,
            },
        )


class FeeCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "fees/fee_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": ExamFeeForm(), "title": "Assign Examination Fee"})

    def post(self, request):
        form = ExamFeeForm(request.POST)
        if form.is_valid():
            fee = form.save()
            log_audit_event(
                request.user,
                "FEE_CREATED",
                fee,
                new_value={"student": fee.student.student_id, "amount": str(fee.amount), "status": fee.payment_status},
                request=request,
            )
            messages.success(request, f"Fee record created for {fee.student.student_id}.")
            return redirect("fees:list")
        return render(request, self.template_name, {"form": form, "title": "Assign Examination Fee"})


class FeeUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "fees/fee_form.html"

    def get(self, request, pk):
        fee = get_object_or_404(ExamFee, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": ExamFeeForm(instance=fee), "title": f"Update Fee: {fee.student.student_id}"},
        )

    def post(self, request, pk):
        fee = get_object_or_404(ExamFee, pk=pk)
        old = {"paid_amount": str(fee.paid_amount), "payment_status": fee.payment_status}
        form = ExamFeeForm(request.POST, instance=fee)
        if form.is_valid():
            fee = form.save()
            log_audit_event(
                request.user,
                "FEE_MODIFIED",
                fee,
                old_value=old,
                new_value={"paid_amount": str(fee.paid_amount), "payment_status": fee.payment_status},
                request=request,
            )
            messages.success(request, "Fee record updated.")
            return redirect("fees:list")
        return render(
            request,
            self.template_name,
            {"form": form, "title": f"Update Fee: {fee.student.student_id}"},
        )
