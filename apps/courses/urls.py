from django.urls import path
from apps.courses import views

app_name = "courses"

urlpatterns = [
    path("", views.CourseListView.as_view(), name="list"),
    path("create/", views.CourseCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.CourseUpdateView.as_view(), name="edit"),
]
