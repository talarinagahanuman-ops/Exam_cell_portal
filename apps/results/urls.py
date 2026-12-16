from django.urls import path
from apps.results import views

app_name = "results"

urlpatterns = [
    path("", views.ResultListView.as_view(), name="list"),
    path("student/<int:student_id>/", views.StudentTranscriptView.as_view(), name="student_transcript"),
    path("create/", views.ResultCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.ResultUpdateView.as_view(), name="edit"),
    path("<int:pk>/publish/", views.ResultPublishView.as_view(), name="publish"),
]
