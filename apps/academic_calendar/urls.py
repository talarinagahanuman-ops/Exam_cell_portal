from django.urls import path
from apps.academic_calendar import views

app_name = "calendar"

urlpatterns = [
    path("", views.CalendarListView.as_view(), name="list"),
    path("create/", views.CalendarEventCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.CalendarEventUpdateView.as_view(), name="edit"),
]
