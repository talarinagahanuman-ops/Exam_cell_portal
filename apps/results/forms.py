from django import forms
from apps.results.models import Result


class ResultForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = [
            "student",
            "semester",
            "subject",
            "marks",
            "maximum_marks",
            "result_status",
            "publication_status",
        ]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "marks": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "maximum_marks": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "result_status": forms.Select(attrs={"class": "form-select"}),
            "publication_status": forms.Select(attrs={"class": "form-select"}),
        }
