from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api import views

router = DefaultRouter()
router.register("students", views.StudentViewSet, basename="api-students")
router.register("courses", views.CourseViewSet, basename="api-courses")
router.register("subjects", views.SubjectViewSet, basename="api-subjects")
router.register("semesters", views.SemesterViewSet, basename="api-semesters")
router.register("exams", views.ExamViewSet, basename="api-exams")
router.register("results", views.ResultViewSet, basename="api-results")
router.register("fees", views.ExamFeeViewSet, basename="api-fees")
router.register("notifications", views.NotificationViewSet, basename="api-notifications")
router.register("calendar", views.CalendarEventViewSet, basename="api-calendar")
router.register("documents", views.OfficialDocumentViewSet, basename="api-documents")
router.register("chat/conversations", views.ChatConversationViewSet, basename="api-chat-conversations")

urlpatterns = [
    path("auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", views.CurrentUserAPIView.as_view(), name="api_current_user"),
    path("chat/ask/", views.ChatAskAPIView.as_view(), name="api_chat_ask"),
    path("schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    path("", include(router.urls)),
]
