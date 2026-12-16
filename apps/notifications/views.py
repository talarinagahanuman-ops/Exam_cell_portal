from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin
from apps.notifications.forms import NotificationForm
from apps.notifications.models import Notification, NotificationRead
from apps.notifications.services import get_visible_notifications_for_user, mark_notification_read


class NotificationListView(View):
    """Public or authenticated notification board with filters and read tracking."""

    template_name = "notifications/notification_list.html"

    def get(self, request):
        include_expired = request.user.is_authenticated and request.user.is_exam_staff
        qs = get_visible_notifications_for_user(request.user, include_expired=include_expired)

        q = request.GET.get("q", "").strip()
        category = request.GET.get("category", "")
        priority = request.GET.get("priority", "")
        filter_mode = request.GET.get("filter", "")

        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category=category)
        if priority:
            qs = qs.filter(priority=priority)

        today = timezone.localdate()
        if filter_mode == "important":
            qs = qs.filter(
                Q(priority__in=[Notification.Priority.HIGH, Notification.Priority.URGENT])
                | Q(category=Notification.Category.IMPORTANT)
            )
        elif filter_mode == "expiring":
            qs = qs.filter(expiry_date__gte=today, expiry_date__lte=today + timedelta(days=7))

        read_ids = set()
        if request.user.is_authenticated:
            read_ids = set(
                NotificationRead.objects.filter(user=request.user).values_list("notification_id", flat=True)
            )
            if filter_mode == "unread":
                qs = qs.exclude(id__in=read_ids)

        paginator = Paginator(qs, 15)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "read_ids": read_ids,
                "categories": Notification.Category.choices,
                "priorities": Notification.Priority.choices,
                "q": q,
                "selected_category": category,
                "selected_priority": priority,
                "selected_filter": filter_mode,
            },
        )


class NotificationDetailView(View):
    template_name = "notifications/notification_detail.html"

    def get(self, request, pk):
        include_expired = request.user.is_authenticated and request.user.is_exam_staff
        qs = get_visible_notifications_for_user(request.user, include_expired=include_expired)
        notif = get_object_or_404(qs, pk=pk)
        if request.user.is_authenticated:
            mark_notification_read(request.user, notif)
        return render(request, self.template_name, {"notification": notif})


class NotificationMarkAllReadView(LoginRequiredMixin, View):
    def post(self, request):
        qs = get_visible_notifications_for_user(request.user)
        existing = set(NotificationRead.objects.filter(user=request.user).values_list("notification_id", flat=True))
        to_create = [
            NotificationRead(user=request.user, notification_id=nid)
            for nid in qs.values_list("id", flat=True)
            if nid not in existing
        ]
        NotificationRead.objects.bulk_create(to_create, ignore_conflicts=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("notifications:list")


class NotificationCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "notifications/notification_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": NotificationForm(), "title": "Publish Notification"})

    def post(self, request):
        form = NotificationForm(request.POST)
        if form.is_valid():
            notif = form.save(commit=False)
            notif.created_by = request.user
            notif.save()
            log_audit_event(
                request.user,
                "NOTIFICATION_PUBLISHED",
                notif,
                new_value={"title": notif.title, "category": notif.category, "status": notif.status},
                request=request,
            )
            messages.success(request, f"Notification '{notif.title}' saved.")
            return redirect("notifications:list")
        return render(request, self.template_name, {"form": form, "title": "Publish Notification"})


class NotificationUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "notifications/notification_form.html"

    def get(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": NotificationForm(instance=notif), "title": "Edit Notification"},
        )

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk)
        old = {"title": notif.title, "status": notif.status}
        form = NotificationForm(request.POST, instance=notif)
        if form.is_valid():
            notif = form.save()
            log_audit_event(
                request.user,
                "NOTIFICATION_UPDATED",
                notif,
                old_value=old,
                new_value={"title": notif.title, "status": notif.status},
                request=request,
            )
            messages.success(request, "Notification updated.")
            return redirect("notifications:list")
        return render(
            request,
            self.template_name,
            {"form": form, "title": "Edit Notification"},
        )
