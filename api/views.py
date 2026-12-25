from django.db.models import Q
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer

from api.serializers import (
    CalendarEventSerializer,
    ChatAskSerializer,
    ChatConversationSerializer,
    ChatMessageSerializer,
    CourseSerializer,
    ExamFeeSerializer,
    ExamSerializer,
    NotificationSerializer,
    OfficialDocumentSerializer,
    ResultSerializer,
    SemesterSerializer,
    StudentSerializer,
    SubjectSerializer,
    UserSerializer,
)
from apps.academic_calendar.models import CalendarEvent
from apps.chatbot.models import ChatConversation
from apps.chatbot.services import process_chat_message
from apps.core.permissions import IsStaffOrAdminOrReadOnly
from apps.courses.models import Course
from apps.documents.models import OfficialDocument
from apps.exams.models import Exam
from apps.fees.models import ExamFee
from apps.notifications.models import Notification
from apps.notifications.services import get_visible_notifications_for_user, mark_notification_read
from apps.results.models import Result
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]
    @extend_schema(responses=UserSerializer)

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["code", "name", "department"]
    filterset_fields = ["status", "department"]


class SemesterViewSet(viewsets.ModelViewSet):
    queryset = Semester.objects.all()
    serializer_class = SemesterSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    filterset_fields = ["number", "academic_year", "is_current"]


class SubjectViewSet(viewsets.ModelViewSet):
    queryset = Subject.objects.select_related("course", "semester").all()
    serializer_class = SubjectSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["code", "name"]
    filterset_fields = ["course", "semester", "subject_type", "status"]


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["student_id", "full_name", "department"]
    filterset_fields = ["course", "semester", "status", "academic_year"]

    def get_queryset(self):
        user = self.request.user
        qs = Student.objects.select_related("course", "semester", "user")
        if user.is_student:
            return qs.filter(user=user)
        return qs


class ExamViewSet(viewsets.ModelViewSet):
    serializer_class = ExamSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["exam_id", "subject__name", "subject__code", "room"]
    filterset_fields = ["course", "semester", "subject", "exam_type", "exam_date", "status", "is_published"]

    def get_queryset(self):
        user = self.request.user
        qs = Exam.objects.select_related("course", "semester", "subject")
        if user.is_student:
            student = getattr(user, "student_profile", None)
            if not student:
                return qs.none()
            return qs.filter(is_published=True, course=student.course, semester=student.semester)
        return qs


class ResultViewSet(viewsets.ModelViewSet):
    serializer_class = ResultSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["student__student_id", "subject__code", "subject__name"]
    filterset_fields = ["semester", "subject", "result_status", "publication_status"]

    def get_queryset(self):
        user = self.request.user
        qs = Result.objects.select_related("student", "semester", "subject")
        if user.is_student:
            return qs.filter(
                student__user=user,
                publication_status=Result.PublicationStatus.PUBLISHED,
            )
        return qs


class ExamFeeViewSet(viewsets.ModelViewSet):
    serializer_class = ExamFeeSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["student__student_id", "transaction_id"]
    filterset_fields = ["semester", "fee_type", "payment_status"]

    def get_queryset(self):
        user = self.request.user
        qs = ExamFee.objects.select_related("student", "semester")
        if user.is_student:
            return qs.filter(student__user=user)
        return qs


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["title", "description"]
    filterset_fields = ["category", "priority", "status"]

    def get_queryset(self):
        include_expired = self.request.user.is_exam_staff
        return get_visible_notifications_for_user(self.request.user, include_expired=include_expired)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        mark_notification_read(request.user, notif)
        return Response({"status": "marked_read"})


class CalendarEventViewSet(viewsets.ModelViewSet):
    serializer_class = CalendarEventSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["title", "description"]
    filterset_fields = ["category", "course", "semester", "is_published"]

    def get_queryset(self):
        qs = CalendarEvent.objects.select_related("course", "semester")
        if self.request.user.is_student:
            student = getattr(self.request.user, "student_profile", None)
            qs = qs.filter(is_published=True)
            if student:
                qs = qs.filter(Q(course__isnull=True) | Q(course=student.course))
        return qs


class OfficialDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = OfficialDocumentSerializer
    permission_classes = [IsStaffOrAdminOrReadOnly]
    search_fields = ["title", "description"]
    filterset_fields = ["category", "published_status"]

    def get_queryset(self):
        qs = OfficialDocument.objects.all()
        if self.request.user.is_student:
            return qs.filter(published_status=OfficialDocument.Status.PUBLISHED)
        return qs


class ChatConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ChatConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatConversation.objects.prefetch_related("messages").filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatAskAPIView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "chatbot"

    @extend_schema(
        request=ChatAskSerializer,
        responses={
            200: inline_serializer(
                name="ChatAskResponse",
                fields={
                    "conversation_id": serializers.IntegerField(),
                    "conversation_title": serializers.CharField(),
                    "message": ChatMessageSerializer(),
                },
            )
        },
    )

    def post(self, request):
        serializer = ChatAskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conv_id = serializer.validated_data.get("conversation_id")
        question = serializer.validated_data["message"]

        if conv_id:
            conv = ChatConversation.objects.filter(pk=conv_id, user=request.user).first()
            if not conv:
                return Response(
                    {"detail": "Conversation not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            conv = ChatConversation.objects.create(user=request.user)

        assistant_msg = process_chat_message(request.user, conv, question)
        return Response(
            {
                "conversation_id": conv.id,
                "conversation_title": conv.title,
                "message": ChatMessageSerializer(assistant_msg).data,
            },
            status=status.HTTP_200_OK,
        )
