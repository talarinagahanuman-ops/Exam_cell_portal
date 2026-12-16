from django.contrib import admin
from apps.documents.models import OfficialDocument


@admin.register(OfficialDocument)
class OfficialDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "version", "published_status", "uploaded_by", "uploaded_date")
    list_filter = ("category", "published_status")
    search_fields = ("title", "description")
