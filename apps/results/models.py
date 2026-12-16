from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


def compute_grade_and_point(marks: Decimal, max_marks: Decimal, passing_marks: Decimal) -> tuple[str, Decimal, str]:
    """Compute letter grade, 10-point grade point, and pass/fail status."""
    if max_marks <= 0:
        return "F", Decimal("0.00"), "FAIL"
    pct = (marks / max_marks) * Decimal("100")
    if marks < passing_marks:
        return "F", Decimal("0.00"), "BACKLOG"
    if pct >= 90:
        return "O", Decimal("10.00"), "PASS"
    if pct >= 80:
        return "A+", Decimal("9.00"), "PASS"
    if pct >= 70:
        return "A", Decimal("8.00"), "PASS"
    if pct >= 60:
        return "B+", Decimal("7.00"), "PASS"
    if pct >= 50:
        return "B", Decimal("6.00"), "PASS"
    return "C", Decimal("5.00"), "PASS"


class Result(TimeStampedModel):
    class ResultStatus(models.TextChoices):
        PASS = "PASS", "Pass"
        FAIL = "FAIL", "Fail"
        BACKLOG = "BACKLOG", "Backlog"
        ABSENT = "ABSENT", "Absent"

    class PublicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="results")
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="results")
    marks = models.DecimalField(max_digits=6, decimal_places=2)
    maximum_marks = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("100.00"))
    grade = models.CharField(max_length=5, blank=True)
    grade_point = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("0.00"))
    result_status = models.CharField(max_length=20, choices=ResultStatus.choices, default=ResultStatus.PASS)
    publication_status = models.CharField(
        max_length=20,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
        db_index=True,
    )
    published_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-semester__number", "subject__code"]
        unique_together = ("student", "semester", "subject")
        indexes = [
            models.Index(fields=["student", "publication_status"]),
            models.Index(fields=["semester", "publication_status"]),
        ]

    def clean(self):
        if self.marks < 0 or self.marks > self.maximum_marks:
            raise ValidationError("Marks must be between 0 and maximum marks.")

    def save(self, *args, **kwargs):
        passing = Decimal(str(self.subject.passing_marks)) if self.subject_id else Decimal("40")
        if self.result_status == self.ResultStatus.ABSENT:
            self.grade = "AB"
            self.grade_point = Decimal("0.00")
        else:
            grade, gp, status = compute_grade_and_point(
                Decimal(str(self.marks)),
                Decimal(str(self.maximum_marks)),
                passing,
            )
            self.grade = grade
            self.grade_point = gp
            self.result_status = status

        if self.publication_status == self.PublicationStatus.PUBLISHED and not self.published_date:
            self.published_date = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.student.student_id} - {self.subject.code}: {self.grade}"
