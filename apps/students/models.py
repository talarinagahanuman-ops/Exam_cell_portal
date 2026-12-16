from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

from apps.core.models import TimeStampedModel
from apps.courses.models import Course
from apps.semesters.models import Semester


def validate_image_size(file_obj):
    max_bytes = 2 * 1024 * 1024  # 2 MB
    if file_obj.size > max_bytes:
        raise ValidationError("Profile photo must not exceed 2 MB.")


class Student(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        GRADUATED = "GRADUATED", "Graduated"
        SUSPENDED = "SUSPENDED", "Suspended"
        INACTIVE = "INACTIVE", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_id = models.CharField(max_length=30, unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="students")
    department = models.CharField(max_length=120, db_index=True)
    year = models.PositiveSmallIntegerField(default=1)
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="students")
    section = models.CharField(max_length=10, default="A")
    academic_year = models.CharField(max_length=20, default="2026-2027")
    admission_year = models.PositiveSmallIntegerField(default=2024)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    profile_photo = models.ImageField(
        upload_to="student_photos/",
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"]),
            validate_image_size,
        ],
    )

    class Meta:
        ordering = ["student_id"]
        indexes = [
            models.Index(fields=["course", "semester", "status"]),
            models.Index(fields=["department", "year"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_id} - {self.full_name}"

    @property
    def masked_phone(self) -> str:
        if not self.phone_number or len(self.phone_number) < 4:
            return "Not provided"
        return f"{'*' * max(0, len(self.phone_number) - 4)}{self.phone_number[-4:]}"
