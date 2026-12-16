from django.db import models
from apps.core.models import TimeStampedModel
from apps.courses.models import Course
from apps.semesters.models import Semester


class Subject(TimeStampedModel):
    class SubjectType(models.TextChoices):
        THEORY = "THEORY", "Theory"
        PRACTICAL = "PRACTICAL", "Practical"
        PROJECT = "PROJECT", "Project"
        ELECTIVE = "ELECTIVE", "Elective"
        LABORATORY = "LABORATORY", "Laboratory"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    code = models.CharField(max_length=25, unique=True, db_index=True)
    name = models.CharField(max_length=160)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="subjects")
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="subjects")
    credits = models.DecimalField(max_digits=4, decimal_places=1, default=4.0)
    subject_type = models.CharField(max_length=20, choices=SubjectType.choices, default=SubjectType.THEORY)
    max_marks = models.PositiveIntegerField(default=100)
    passing_marks = models.PositiveIntegerField(default=40)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ["course__code", "semester__number", "code"]
        indexes = [models.Index(fields=["course", "semester", "status"])]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"
