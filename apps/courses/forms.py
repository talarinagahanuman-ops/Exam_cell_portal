from django import forms
from apps.courses.models import Course


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["name", "code", "department", "duration_years", "total_semesters", "description", "status"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "duration_years": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 6}),
            "total_semesters": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 12}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }
