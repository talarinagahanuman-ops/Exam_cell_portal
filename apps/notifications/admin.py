from django.contrib import admin
from apps.notifications.models import Notification, NotificationRead


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "priority", "status", "published_date", "expiry_date", "is_public")
    list_filter = ("category", "priority", "status", "is_public")
    search_fields = ("title", "description")


@admin.register(NotificationRead)
class NotificationReadAdmin(admin.ModelAdmin):
    list_display = ("user", "notification", "read_at")
