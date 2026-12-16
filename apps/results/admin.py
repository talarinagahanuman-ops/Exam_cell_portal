from django.contrib import admin
from apps.results.models import Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("student", "semester", "subject", "marks", "maximum_marks", "grade", "grade_point", "result_status", "publication_status")
    list_filter = ("semester", "result_status", "publication_status", "grade")
    search_fields = ("student__student_id", "student__full_name", "subject__code", "subject__name")
