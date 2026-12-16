from django.contrib import admin
from apps.courses.models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "department", "duration_years", "total_semesters", "status")
    list_filter = ("status", "department")
    search_fields = ("code", "name", "department")
