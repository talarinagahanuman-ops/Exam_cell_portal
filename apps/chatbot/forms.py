from django import forms
from apps.chatbot.models import KnowledgeFAQ


class KnowledgeFAQForm(forms.ModelForm):
    class Meta:
        model = KnowledgeFAQ
        fields = ["question", "answer", "category", "is_published"]
        widgets = {
            "question": forms.TextInput(attrs={"class": "form-control"}),
            "answer": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "category": forms.TextInput(attrs={"class": "form-control"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
