from django.db import models
from apps.core.models import TimeStampedModel
from apps.courses.models import Course
from apps.semesters.models import Semester
from apps.subjects.models import Subject


class Exam(TimeStampedModel):
    class ExamType(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        SUPPLEMENTARY = "SUPPLEMENTARY", "Supplementary"
        BACKLOG = "BACKLOG", "Backlog"
        INTERNAL = "INTERNAL", "Internal"
        SEMESTER = "SEMESTER", "Semester"
        PRACTICAL = "PRACTICAL", "Practical"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        POSTPONED = "POSTPONED", "Postponed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    exam_id = models.CharField(max_length=40, unique=True, db_index=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="exams")
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="exams")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    exam_type = models.CharField(max_length=20, choices=ExamType.choices, default=ExamType.REGULAR, db_index=True)
    exam_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=50)
    building = models.CharField(max_length=100, default="Main Examination Block")
    exam_session = models.CharField(max_length=60, default="Morning Session")
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["exam_date", "start_time"]
        indexes = [
            models.Index(fields=["course", "semester", "exam_date"]),
            models.Index(fields=["is_published", "status", "exam_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.exam_id}: {self.subject.name} ({self.exam_date})"
