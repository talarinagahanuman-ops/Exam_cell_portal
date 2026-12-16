from django.urls import path
from apps.exams import views

app_name = "exams"

urlpatterns = [
    path("", views.TimetableView.as_view(), name="timetable"),
    path("print/", views.TimetablePrintView.as_view(), name="timetable_print"),
    path("download/csv/", views.TimetableDownloadCSVView.as_view(), name="timetable_csv"),
    path("create/", views.ExamCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.ExamUpdateView.as_view(), name="edit"),
    path("<int:pk>/toggle-publish/", views.ExamTogglePublishView.as_view(), name="toggle_publish"),
]
