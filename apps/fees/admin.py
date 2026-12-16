from django.contrib import admin
from apps.fees.models import ExamFee


@admin.register(ExamFee)
class ExamFeeAdmin(admin.ModelAdmin):
    list_display = ("student", "semester", "fee_type", "amount", "paid_amount", "due_date", "payment_status", "transaction_id")
    list_filter = ("payment_status", "fee_type", "semester")
    search_fields = ("student__student_id", "student__full_name", "transaction_id")
