from django.contrib import admin
from apps.chatbot.models import ChatConversation, ChatMessage, DocumentChunk, KnowledgeFAQ


@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "updated_at")
    search_fields = ("user__username", "title")


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "role", "intent", "created_at")
    list_filter = ("role", "intent")


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "chunk_index", "created_at")


@admin.register(KnowledgeFAQ)
class KnowledgeFAQAdmin(admin.ModelAdmin):
    list_display = ("question", "category", "is_published")
    list_filter = ("category", "is_published")
