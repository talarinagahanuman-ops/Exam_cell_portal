from rest_framework import serializers

from apps.academic_calendar.models import CalendarEvent
from apps.accounts.models import User
from apps.chatbot.models import ChatConversation, ChatMessage
from apps.courses.models import Course
from apps.documents.models import OfficialDocument
from apps.exams.models import Exam
from apps.fees.models import ExamFee
from apps.notifications.models import Notification
from apps.results.models import Result
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role", "department"]
        read_only_fields = ["id", "username", "role"]


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["id", "code", "name", "department", "duration_years", "total_semesters", "description", "status"]


class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semester
        fields = ["id", "number", "name", "academic_year", "start_date", "end_date", "is_current"]


class SubjectSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source="course.code", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id", "code", "name", "course", "course_code", "semester", "semester_name",
            "credits", "subject_type", "max_marks", "passing_marks", "status",
        ]


class StudentSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    masked_phone = serializers.CharField(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id", "student_id", "full_name", "email", "masked_phone", "course", "course_name",
            "department", "year", "semester", "semester_name", "section", "academic_year",
            "admission_year", "status", "created_at", "updated_at",
        ]


class ExamSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source="course.code", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)

    class Meta:
        model = Exam
        fields = [
            "id", "exam_id", "course", "course_code", "semester", "semester_name",
            "subject", "subject_code", "subject_name", "exam_type", "exam_date",
            "start_time", "end_time", "room", "building", "exam_session",
            "instructions", "status", "is_published",
        ]


class ResultSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)

    class Meta:
        model = Result
        fields = [
            "id", "student", "student_code", "semester", "semester_name",
            "subject", "subject_code", "subject_name", "marks", "maximum_marks",
            "grade", "grade_point", "result_status", "publication_status", "published_date",
        ]


class ExamFeeSerializer(serializers.ModelSerializer):
    student_code = serializers.CharField(source="student.student_id", read_only=True)
    semester_name = serializers.CharField(source="semester.name", read_only=True)
    pending_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = ExamFee
        fields = [
            "id", "student", "student_code", "semester", "semester_name", "fee_type",
            "amount", "paid_amount", "pending_amount", "due_date", "payment_status",
            "transaction_id", "payment_date", "created_at",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id", "title", "description", "category", "priority", "published_date",
            "expiry_date", "status", "is_public", "target_course", "target_semester",
        ]


class CalendarEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalendarEvent
        fields = [
            "id", "title", "category", "start_date", "end_date",
            "description", "course", "semester", "is_published",
        ]


class OfficialDocumentSerializer(serializers.ModelSerializer):
    filename = serializers.CharField(read_only=True)

    class Meta:
        model = OfficialDocument
        fields = [
            "id", "title", "description", "category", "filename",
            "version", "uploaded_date", "published_status",
        ]


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "content", "intent", "sources", "created_at"]


class ChatConversationSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatConversation
        fields = ["id", "title", "created_at", "updated_at", "messages"]


class ChatAskSerializer(serializers.Serializer):
    conversation_id = serializers.IntegerField(required=False)
    message = serializers.CharField(max_length=2000)
