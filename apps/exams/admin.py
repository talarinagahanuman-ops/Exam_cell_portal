from django.contrib import admin
from apps.exams.models import Exam


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("exam_id", "subject", "course", "semester", "exam_type", "exam_date", "start_time", "room", "status", "is_published")
    list_filter = ("course", "semester", "exam_type", "status", "is_published", "exam_date")
    search_fields = ("exam_id", "subject__name", "subject__code", "room")
