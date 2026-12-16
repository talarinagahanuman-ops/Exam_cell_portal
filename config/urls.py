from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("students/", include("apps.students.urls")),
    path("courses/", include("apps.courses.urls")),
    path("semesters/", include("apps.semesters.urls")),
    path("subjects/", include("apps.subjects.urls")),
    path("exams/", include("apps.exams.urls")),
    path("results/", include("apps.results.urls")),
    path("fees/", include("apps.fees.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("calendar/", include("apps.academic_calendar.urls")),
    path("documents/", include("apps.documents.urls")),
    path("chatbot/", include("apps.chatbot.urls")),
    path("audit/", include("apps.audit.urls")),
    path("api/", include("api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler400 = "apps.core.views.error_400"
handler403 = "apps.core.views.error_403"
handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"
