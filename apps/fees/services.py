from decimal import Decimal
from apps.fees.models import ExamFee


def get_student_fee_summary(student) -> dict:
    """Aggregate total, paid, and pending fees for a student."""
    fees = list(
        ExamFee.objects.select_related("semester")
        .filter(student=student)
        .exclude(payment_status=ExamFee.PaymentStatus.CANCELLED)
    )
    total_fee = sum((f.amount for f in fees), Decimal("0.00"))
    total_paid = sum((f.paid_amount for f in fees), Decimal("0.00"))
    total_pending = sum((f.pending_amount for f in fees), Decimal("0.00"))
    next_due = next(
        (f for f in sorted(fees, key=lambda x: x.due_date) if f.pending_amount > 0),
        None,
    )
    return {
        "fees": fees,
        "total_fee": total_fee,
        "total_paid": total_paid,
        "total_pending": total_pending,
        "next_due": next_due,
        "overall_status": "Cleared" if total_pending == 0 and fees else ("Pending" if total_pending > 0 else "No Dues"),
    }
