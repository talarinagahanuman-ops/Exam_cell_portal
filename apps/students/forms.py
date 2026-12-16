from django import forms
from django.db import transaction

from apps.accounts.models import User
from apps.students.models import Student


class StudentManageForm(forms.ModelForm):
    initial_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Required when creating new student"}),
        help_text="Leave blank when editing an existing student to keep current password.",
    )

    class Meta:
        model = Student
        fields = [
            "student_id",
            "full_name",
            "email",
            "phone_number",
            "course",
            "department",
            "year",
            "semester",
            "section",
            "academic_year",
            "admission_year",
            "status",
            "profile_photo",
        ]
        widgets = {
            "student_id": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. CSE1001"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "course": forms.Select(attrs={"class": "form-select"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "year": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 6}),
            "semester": forms.Select(attrs={"class": "form-select"}),
            "section": forms.TextInput(attrs={"class": "form-control"}),
            "academic_year": forms.TextInput(attrs={"class": "form-control"}),
            "admission_year": forms.NumberInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "profile_photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("initial_password"):
            self.add_error("initial_password", "An initial password is required for a new student account.")
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        student = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        parts = full_name.split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

        if not student.pk:
            username = self.cleaned_data["student_id"].lower()
            user = User.objects.create_user(
                username=username,
                email=self.cleaned_data["email"],
                password=self.cleaned_data["initial_password"],
                first_name=first_name,
                last_name=last_name,
                role=User.Role.STUDENT,
                department=self.cleaned_data["department"],
            )
            student.user = user
        else:
            user = student.user
            user.first_name = first_name
            user.last_name = last_name
            user.email = self.cleaned_data["email"]
            user.department = self.cleaned_data["department"]
            user.save(update_fields=["first_name", "last_name", "email", "department"])

        if commit:
            student.save()
        return student
