from pathlib import Path
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


def validate_official_document_file(file_obj):
    max_mb = getattr(settings, "MAX_UPLOAD_SIZE_MB", 10)
    if file_obj.size > max_mb * 1024 * 1024:
        raise ValidationError(f"Document file size must not exceed {max_mb} MB.")

    ext = Path(file_obj.name).suffix.lower()
    if ext == ".pdf":
        pos = file_obj.tell()
        header = file_obj.read(5)
        file_obj.seek(pos)
        if header != b"%PDF-":
            raise ValidationError("Invalid PDF file signature.")


class OfficialDocument(TimeStampedModel):
    class Category(models.TextChoices):
        REGULATIONS = "REGULATIONS", "Examination Regulations"
        FEE_RULES = "FEE_RULES", "Fee Regulations"
        CALENDAR = "CALENDAR", "Academic Calendar"
        REVALUATION = "REVALUATION", "Revaluation Rules"
        HALL_TICKET = "HALL_TICKET", "Hall Ticket Guidelines"
        INSTRUCTIONS = "INSTRUCTIONS", "Examination Instructions"
        GENERAL = "GENERAL", "General Circular"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.GENERAL, db_index=True)
    file = models.FileField(
        upload_to="official_docs/",
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf", "txt", "md"]),
            validate_official_document_file,
        ],
    )
    version = models.CharField(max_length=20, default="1.0")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="uploaded_documents",
    )
    uploaded_date = models.DateTimeField(default=timezone.now)
    published_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PUBLISHED,
        db_index=True,
    )
    extracted_text = models.TextField(blank=True)

    class Meta:
        ordering = ["-uploaded_date", "title"]
        indexes = [models.Index(fields=["published_status", "category"])]

    @property
    def filename(self) -> str:
        return Path(self.file.name).name if self.file else ""

    def __str__(self) -> str:
        return f"{self.title} (v{self.version})"
