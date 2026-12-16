from django.urls import path
from apps.subjects import views

app_name = "subjects"

urlpatterns = [
    path("", views.SubjectListView.as_view(), name="list"),
    path("create/", views.SubjectCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.SubjectUpdateView.as_view(), name="edit"),
]
