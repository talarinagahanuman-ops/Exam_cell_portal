from django.urls import path
from apps.semesters import views

app_name = "semesters"

urlpatterns = [
    path("", views.SemesterListView.as_view(), name="list"),
    path("create/", views.SemesterCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.SemesterUpdateView.as_view(), name="edit"),
]
