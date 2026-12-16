from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model supporting role-based access control."""

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        STAFF = "STAFF", "Examination Cell Staff"
        ADMIN = "ADMIN", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["username"]
        indexes = [
            models.Index(fields=["role", "is_active"]),
        ]

    def __str__(self) -> str:
        full_name = self.get_full_name().strip()
        return f"{full_name or self.username} ({self.get_role_display()})"

    @property
    def is_student(self) -> bool:
        return self.role == self.Role.STUDENT and not self.is_superuser

    @property
    def is_exam_staff(self) -> bool:
        return self.role in {self.Role.STAFF, self.Role.ADMIN} or self.is_superuser

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser


class LoginAttempt(models.Model):
    """Tracks failed login attempts for brute-force lockout protection."""

    username = models.CharField(max_length=150, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    failed_count = models.PositiveIntegerField(default=0)
    last_attempt_at = models.DateTimeField(auto_now=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("username", "ip_address")
        indexes = [
            models.Index(fields=["username", "ip_address"]),
        ]

    def __str__(self) -> str:
        return f"{self.username} ({self.ip_address}) - {self.failed_count} attempts"
