from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.semesters.models import Semester
from apps.students.models import Student


class ExamFee(TimeStampedModel):
    class FeeType(models.TextChoices):
        EXAMINATION = "EXAMINATION", "Semester Examination Fee"
        SUPPLEMENTARY = "SUPPLEMENTARY", "Supplementary Exam Fee"
        REVALUATION = "REVALUATION", "Revaluation / Retotaling Fee"
        LATE_FEE = "LATE_FEE", "Late Registration Fee"
        CONVOCATION = "CONVOCATION", "Certificate / Convocation Fee"

    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        PARTIALLY_PAID = "PARTIALLY_PAID", "Partially Paid"
        OVERDUE = "OVERDUE", "Overdue"
        CANCELLED = "CANCELLED", "Cancelled"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fees")
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="fees")
    fee_type = models.CharField(max_length=30, choices=FeeType.choices, default=FeeType.EXAMINATION)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    due_date = models.DateField(db_index=True)
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    transaction_id = models.CharField(max_length=80, blank=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-due_date", "-created_at"]
        indexes = [
            models.Index(fields=["student", "payment_status"]),
            models.Index(fields=["semester", "payment_status"]),
        ]

    @property
    def pending_amount(self) -> Decimal:
        if self.payment_status == self.PaymentStatus.CANCELLED:
            return Decimal("0.00")
        return max(Decimal("0.00"), self.amount - self.paid_amount)

    def clean(self):
        if self.amount < 0 or self.paid_amount < 0:
            raise ValidationError("Amounts cannot be negative.")
        if self.paid_amount > self.amount:
            raise ValidationError("Paid amount cannot exceed total fee amount.")

    def save(self, *args, **kwargs):
        if self.payment_status != self.PaymentStatus.CANCELLED:
            if self.paid_amount >= self.amount and self.amount > 0:
                self.payment_status = self.PaymentStatus.PAID
                if not self.payment_date:
                    self.payment_date = timezone.now()
            elif self.paid_amount > 0:
                self.payment_status = self.PaymentStatus.PARTIALLY_PAID
            elif self.due_date and self.due_date < timezone.localdate():
                self.payment_status = self.PaymentStatus.OVERDUE
            else:
                self.payment_status = self.PaymentStatus.PENDING
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.student.student_id} - {self.get_fee_type_display()} ({self.payment_status})"
