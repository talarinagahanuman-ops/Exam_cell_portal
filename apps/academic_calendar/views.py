import calendar
from datetime import date
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from apps.academic_calendar.forms import CalendarEventForm
from apps.academic_calendar.models import CalendarEvent
from apps.audit.services import log_audit_event
from apps.core.permissions import RoleRequiredMixin


def _build_month_grid(year: int, month: int, events: list[CalendarEvent]):
    cal = calendar.Calendar(firstweekday=0)
    weeks = []
    for week in cal.monthdatescalendar(year, month):
        row = []
        for day_date in week:
            day_events = [
                ev
                for ev in events
                if ev.start_date <= day_date <= (ev.end_date or ev.start_date)
            ]
            row.append(
                {
                    "date": day_date,
                    "in_month": day_date.month == month,
                    "events": day_events,
                }
            )
        weeks.append(row)
    return weeks


class CalendarListView(View):
    """Accessible publicly for published events, and shows all/management for staff."""

    template_name = "academic_calendar/calendar_view.html"

    def get(self, request):
        today = timezone.localdate()
        try:
            year = int(request.GET.get("year", today.year))
            month = int(request.GET.get("month", today.month))
            if not (1 <= month <= 12):
                raise ValueError
        except ValueError:
            year, month = today.year, today.month

        category = request.GET.get("category", "")
        q = request.GET.get("q", "").strip()
        view_mode = request.GET.get("view", "month")

        qs = CalendarEvent.objects.select_related("course", "semester")
        if not (request.user.is_authenticated and request.user.is_exam_staff):
            qs = qs.filter(is_published=True)

        if category:
            qs = qs.filter(category=category)
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))

        month_start = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        month_end = date(year, month, last_day)

        month_events = list(
            qs.filter(start_date__lte=month_end).filter(
                Q(end_date__gte=month_start) | Q(end_date__isnull=True, start_date__gte=month_start)
            )
        )
        weeks = _build_month_grid(year, month, month_events)

        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1

        return render(
            request,
            self.template_name,
            {
                "events": qs,
                "weeks": weeks,
                "month_name": calendar.month_name[month],
                "year": year,
                "month": month,
                "prev_year": prev_year,
                "prev_month": prev_month,
                "next_year": next_year,
                "next_month": next_month,
                "today": today,
                "categories": CalendarEvent.Category.choices,
                "selected_category": category,
                "q": q,
                "view_mode": view_mode,
            },
        )


class CalendarEventCreateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "academic_calendar/event_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": CalendarEventForm(), "title": "Add Calendar Event"})

    def post(self, request):
        form = CalendarEventForm(request.POST)
        if form.is_valid():
            ev = form.save()
            log_audit_event(
                request.user,
                "CALENDAR_EVENT_CREATED",
                ev,
                new_value={"title": ev.title, "start_date": ev.start_date.isoformat()},
                request=request,
            )
            messages.success(request, f"Event '{ev.title}' created.")
            return redirect("calendar:list")
        return render(request, self.template_name, {"form": form, "title": "Add Calendar Event"})


class CalendarEventUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "academic_calendar/event_form.html"

    def get(self, request, pk):
        ev = get_object_or_404(CalendarEvent, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": CalendarEventForm(instance=ev), "title": f"Edit {ev.title}"},
        )

    def post(self, request, pk):
        ev = get_object_or_404(CalendarEvent, pk=pk)
        form = CalendarEventForm(request.POST, instance=ev)
        if form.is_valid():
            ev = form.save()
            log_audit_event(
                request.user,
                "CALENDAR_EVENT_UPDATED",
                ev,
                new_value={"title": ev.title, "start_date": ev.start_date.isoformat()},
                request=request,
            )
            messages.success(request, f"Event '{ev.title}' updated.")
            return redirect("calendar:list")
        return render(
            request,
            self.template_name,
            {"form": form, "title": f"Edit {ev.title}"},
        )
