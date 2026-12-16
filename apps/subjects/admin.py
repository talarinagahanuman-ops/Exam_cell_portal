from django.contrib import admin
from apps.subjects.models import Subject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "course", "semester", "credits", "subject_type", "status")
    list_filter = ("course", "semester", "subject_type", "status")
    search_fields = ("code", "name")
