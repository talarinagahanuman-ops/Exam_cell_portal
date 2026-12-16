from django import forms
from apps.semesters.models import Semester


class SemesterForm(forms.ModelForm):
    class Meta:
        model = Semester
        fields = ["number", "name", "academic_year", "start_date", "end_date", "is_current"]
        widgets = {
            "number": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Semester 5"}),
            "academic_year": forms.TextInput(attrs={"class": "form-control", "placeholder": "2026-2027"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_current": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
