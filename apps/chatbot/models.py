from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.documents.models import OfficialDocument


class ChatConversation(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_conversations",
    )
    title = models.CharField(max_length=200, default="New Examination Inquiry")

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["user", "-updated_at"])]

    def __str__(self) -> str:
        return f"{self.user.username}: {self.title}"


class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = "USER", "User"
        ASSISTANT = "ASSISTANT", "Assistant"

    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField()
    intent = models.CharField(max_length=80, blank=True)
    sources = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"{self.role} ({self.conversation_id}): {self.content[:50]}"


class DocumentChunk(TimeStampedModel):
    document = models.ForeignKey(
        OfficialDocument,
        on_delete=models.CASCADE,
        related_name="chunks",
    )
    chunk_index = models.PositiveIntegerField()
    content = models.TextField()
    embedding = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["document", "chunk_index"]
        unique_together = ("document", "chunk_index")

    def __str__(self) -> str:
        return f"{self.document.title} [Chunk {self.chunk_index}]"


class KnowledgeFAQ(TimeStampedModel):
    question = models.CharField(max_length=300)
    answer = models.TextField()
    category = models.CharField(max_length=60, default="General")
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["category", "question"]

    def __str__(self) -> str:
        return self.question
