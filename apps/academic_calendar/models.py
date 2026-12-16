from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel
from apps.courses.models import Course
from apps.semesters.models import Semester


class CalendarEvent(TimeStampedModel):
    class Category(models.TextChoices):
        SEMESTER_START = "SEMESTER_START", "Semester Start"
        SEMESTER_END = "SEMESTER_END", "Semester End"
        INTERNAL_EXAMS = "INTERNAL_EXAMS", "Internal Exams"
        ASSIGNMENTS = "ASSIGNMENTS", "Assignments"
        PRACTICAL_EXAMS = "PRACTICAL_EXAMS", "Practical Exams"
        SEMESTER_EXAMS = "SEMESTER_EXAMS", "Semester Exams"
        EXAM_FEE_DEADLINE = "EXAM_FEE_DEADLINE", "Exam Fee Deadline"
        RESULTS = "RESULTS", "Results"
        HOLIDAYS = "HOLIDAYS", "Holidays"
        SEMESTER_BREAK = "SEMESTER_BREAK", "Semester Break"
        REVALUATION = "REVALUATION", "Revaluation"
        SUPPLEMENTARY_EXAMS = "SUPPLEMENTARY_EXAMS", "Supplementary Exams"

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=Category.choices, db_index=True)
    start_date = models.DateField(db_index=True)
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    course = models.ForeignKey(
        Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="calendar_events"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="calendar_events"
    )
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["start_date", "title"]
        indexes = [models.Index(fields=["is_published", "category", "start_date"])]

    def clean(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValidationError("End date cannot be earlier than start date.")

    def __str__(self) -> str:
        return f"{self.title} ({self.start_date})"
