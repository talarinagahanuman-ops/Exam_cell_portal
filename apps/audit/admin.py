from django.contrib import admin
from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "action", "object_type", "object_repr", "ip_address")
    list_filter = ("action", "object_type")
    search_fields = ("user__username", "object_repr", "action")
    readonly_fields = ("timestamp", "user", "action", "object_type", "object_id", "object_repr", "ip_address", "old_value", "new_value")
