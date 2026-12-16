from django.contrib import admin
from apps.students.models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "full_name", "course", "semester", "section", "status")
    list_filter = ("course", "semester", "status", "academic_year")
    search_fields = ("student_id", "full_name", "email")
