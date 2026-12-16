from django.urls import path
from apps.fees import views

app_name = "fees"

urlpatterns = [
    path("", views.FeeListView.as_view(), name="list"),
    path("create/", views.FeeCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.FeeUpdateView.as_view(), name="edit"),
]
