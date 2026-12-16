from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.courses.models import Course
from apps.semesters.models import Semester


class Notification(TimeStampedModel):
    class Category(models.TextChoices):
        EXAM = "EXAM", "Exam"
        FEE = "FEE", "Fee"
        RESULT = "RESULT", "Result"
        ACADEMIC = "ACADEMIC", "Academic"
        HOLIDAY = "HOLIDAY", "Holiday"
        IMPORTANT = "IMPORTANT", "Important"
        GENERAL = "GENERAL", "General"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    title = models.CharField(max_length=220)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.GENERAL, db_index=True)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM, db_index=True)
    published_date = models.DateTimeField(default=timezone.now, db_index=True)
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_notifications",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PUBLISHED, db_index=True)
    is_public = models.BooleanField(default=True)
    target_course = models.ForeignKey(
        Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications"
    )
    target_semester = models.ForeignKey(
        Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications"
    )

    class Meta:
        ordering = ["-published_date", "-created_at"]
        indexes = [
            models.Index(fields=["status", "published_date", "expiry_date"]),
            models.Index(fields=["category", "priority"]),
        ]

    @property
    def is_expired(self) -> bool:
        if not self.expiry_date:
            return False
        return self.expiry_date < timezone.localdate()

    @property
    def is_important(self) -> bool:
        return self.priority in {self.Priority.HIGH, self.Priority.URGENT} or self.category == self.Category.IMPORTANT

    def __str__(self) -> str:
        return self.title


class NotificationRead(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_reads",
    )
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name="reads",
    )
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "notification")
        indexes = [models.Index(fields=["user", "notification"])]

    def __str__(self) -> str:
        return f"{self.user.username} read {self.notification_id}"
