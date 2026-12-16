from django import forms
from apps.notifications.models import Notification


class NotificationForm(forms.ModelForm):
    class Meta:
        model = Notification
        fields = [
            "title",
            "description",
            "category",
            "priority",
            "expiry_date",
            "status",
            "is_public",
            "target_course",
            "target_semester",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "expiry_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "is_public": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "target_course": forms.Select(attrs={"class": "form-select"}),
            "target_semester": forms.Select(attrs={"class": "form-select"}),
        }
