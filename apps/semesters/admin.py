from django.contrib import admin
from apps.semesters.models import Semester


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("number", "name", "academic_year", "start_date", "end_date", "is_current")
    list_filter = ("is_current", "academic_year", "number")
