from django.db import models
from apps.core.models import TimeStampedModel


class Semester(TimeStampedModel):
    number = models.PositiveSmallIntegerField(choices=[(i, f"Semester {i}") for i in range(1, 9)])
    name = models.CharField(max_length=50)
    academic_year = models.CharField(max_length=20, db_index=True)  # e.g. "2026-2027"
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["number", "-academic_year"]
        unique_together = ("number", "academic_year")

    def __str__(self) -> str:
        return f"{self.name} ({self.academic_year})"
