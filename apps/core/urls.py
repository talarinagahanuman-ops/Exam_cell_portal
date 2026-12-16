from django.urls import path
from apps.core import views

app_name = "core"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("about/", views.AboutView.as_view(), name="about"),
    path("faqs/", views.FaqView.as_view(), name="faqs"),
    path("contact/", views.ContactView.as_view(), name="contact"),
    path("dashboard/", views.DashboardRedirectView.as_view(), name="dashboard_redirect"),
    path("dashboard/student/", views.StudentDashboardView.as_view(), name="student_dashboard"),
    path("dashboard/admin/", views.AdminDashboardView.as_view(), name="admin_dashboard"),
    path("settings/", views.SystemSettingsView.as_view(), name="system_settings"),
    path("health/", views.health_check, name="health"),
]
