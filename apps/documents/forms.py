from django import forms
from apps.documents.models import OfficialDocument


class OfficialDocumentForm(forms.ModelForm):
    class Meta:
        model = OfficialDocument
        fields = ["title", "description", "category", "file", "version", "published_status"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".pdf,.txt,.md"}),
            "version": forms.TextInput(attrs={"class": "form-control"}),
            "published_status": forms.Select(attrs={"class": "form-select"}),
        }
