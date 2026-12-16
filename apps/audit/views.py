from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.views import View

from apps.audit.models import AuditLog
from apps.core.permissions import RoleRequiredMixin


class AuditLogListView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN",)
    template_name = "audit/audit_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        action = request.GET.get("action", "").strip()
        qs = AuditLog.objects.select_related("user")
        if q:
            qs = qs.filter(
                Q(user__username__icontains=q)
                | Q(action__icontains=q)
                | Q(object_repr__icontains=q)
                | Q(object_type__icontains=q)
            )
        if action:
            qs = qs.filter(action=action)

        distinct_actions = AuditLog.objects.values_list("action", flat=True).distinct().order_by("action")
        paginator = Paginator(qs, 30)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "actions": distinct_actions,
                "q": q,
                "selected_action": action,
            },
        )
