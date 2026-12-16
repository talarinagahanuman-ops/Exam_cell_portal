from django import forms
from apps.subjects.models import Subject


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = [
            "code",
            "name",
            "course",
            "semester",
            "credits",
            "subject_type",
            "max_marks",
            "passing_marks",
            "status",
        ]
        widgets = {
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "course": forms.Select(attrs={"class": "form-select"}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "credits": forms.NumberInput(attrs={"class": "form-control", "step": "0.5"}),
            "subject_type": forms.Select(attrs={"class": "form-select"}),
            "max_marks": forms.NumberInput(attrs={"class": "form-control"}),
            "passing_marks": forms.NumberInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }
