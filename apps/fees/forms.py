from django import forms
from apps.fees.models import ExamFee


class ExamFeeForm(forms.ModelForm):
    class Meta:
        model = ExamFee
        fields = [
            "student",
            "semester",
            "fee_type",
            "amount",
            "paid_amount",
            "due_date",
            "payment_status",
            "transaction_id",
            "remarks",
        ]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "fee_type": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "paid_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "payment_status": forms.Select(attrs={"class": "form-select"}),
            "transaction_id": forms.TextInput(attrs={"class": "form-control", "placeholder": "Reference / Receipt ID"}),
            "remarks": forms.TextInput(attrs={"class": "form-control"}),
        }
