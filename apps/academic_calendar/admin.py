from django.contrib import admin
from apps.academic_calendar.models import CalendarEvent


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "start_date", "end_date", "course", "semester", "is_published")
    list_filter = ("category", "is_published", "start_date")
    search_fields = ("title", "description")
