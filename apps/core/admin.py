from django.contrib import admin
from apps.core.models import PortalSetting


@admin.register(PortalSetting)
class PortalSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "is_public", "updated_at")
    search_fields = ("key", "description")
