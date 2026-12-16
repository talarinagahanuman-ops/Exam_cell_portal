import io
from datetime import date, time, timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from apps.academic_calendar.models import CalendarEvent
from apps.accounts.models import User
from apps.audit.services import log_audit_event
from apps.chatbot.models import KnowledgeFAQ
from apps.chatbot.rag import index_document
from apps.core.models import PortalSetting
from apps.courses.models import Course
from apps.documents.models import OfficialDocument
from apps.documents.services import extract_text_from_document
from apps.exams.models import Exam
from apps.fees.models import ExamFee
from apps.notifications.models import Notification
from apps.results.models import Result
from apps.semesters.models import Semester
from apps.students.models import Student
from apps.subjects.models import Subject


def _build_pdf_bytes(title: str, paragraphs: list[str]) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 60
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(50, y, title)
    y -= 28
    pdf.setFont("Helvetica", 10)
    for para in paragraphs:
        words = para.split()
        line = ""
        for w in words:
            candidate = f"{line} {w}".strip()
            if len(candidate) > 85:
                pdf.drawString(50, y, line)
                y -= 15
                line = w
                if y < 60:
                    pdf.showPage()
                    pdf.setFont("Helvetica", 10)
                    y = height - 60
            else:
                line = candidate
        if line:
            pdf.drawString(50, y, line)
            y -= 22
    pdf.save()
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Seed realistic fictional sample data for Student Examination Cell Portal."

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()

        # 1. Users: Admin & Staff
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@institution.edu",
                "first_name": "Portal",
                "last_name": "Administrator",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "department": "Examination Cell",
            },
        )
        if created:
            admin_user.set_password("Admin@1234")
            admin_user.save()

        staff_user, created = User.objects.get_or_create(
            username="examstaff",
            defaults={
                "email": "staff.examcell@institution.edu",
                "first_name": "Meera",
                "last_name": "Nair",
                "role": User.Role.STAFF,
                "is_staff": True,
                "department": "Examination Cell",
            },
        )
        if created:
            staff_user.set_password("Staff@1234")
            staff_user.save()

        # 2. Courses
        course_specs = [
            ("BTECH-CSE", "B.Tech Computer Science", "Computer Science & Engineering", 4, 8),
            ("BTECH-ECE", "B.Tech Electronics", "Electronics & Communication", 4, 8),
            ("BTECH-EEE", "B.Tech Electrical", "Electrical & Electronics", 4, 8),
            ("BTECH-MECH", "B.Tech Mechanical", "Mechanical Engineering", 4, 8),
            ("BCA", "BCA", "Computer Applications", 3, 6),
            ("MCA", "MCA", "Computer Applications", 2, 4),
            ("MBA", "MBA", "Management Studies", 2, 4),
        ]
        courses = {}
        for code, name, dept, dur, sems in course_specs:
            course, _ = Course.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "department": dept,
                    "duration_years": dur,
                    "total_semesters": sems,
                    "description": f"Official {name} degree program.",
                    "status": Course.Status.ACTIVE,
                },
            )
            courses[code] = course

        # 3. Semesters
        semesters = {}
        for num in range(1, 9):
            sem, _ = Semester.objects.get_or_create(
                number=num,
                academic_year="2026-2027",
                defaults={
                    "name": f"Semester {num}",
                    "start_date": date(2026, 7, 15) if num % 2 == 1 else date(2027, 1, 10),
                    "end_date": date(2026, 12, 30) if num % 2 == 1 else date(2027, 5, 25),
                    "is_current": (num == 5),
                },
            )
            semesters[num] = sem

        # 4. Subjects
        subject_specs = [
            ("CS501", "Data Structures", "BTECH-CSE", 5, 4.0, "THEORY"),
            ("CS502", "DBMS", "BTECH-CSE", 5, 4.0, "THEORY"),
            ("CS503", "Operating Systems", "BTECH-CSE", 5, 4.0, "THEORY"),
            ("CS504", "Computer Networks", "BTECH-CSE", 5, 3.0, "THEORY"),
            ("CS505", "DBMS Laboratory", "BTECH-CSE", 5, 2.0, "LABORATORY"),
            ("CS401", "Design & Analysis of Algorithms", "BTECH-CSE", 4, 4.0, "THEORY"),
            ("CS402", "Software Engineering", "BTECH-CSE", 4, 3.0, "THEORY"),
            ("CS403", "Discrete Mathematics", "BTECH-CSE", 4, 4.0, "THEORY"),
            ("EC501", "Digital Signal Processing", "BTECH-ECE", 5, 4.0, "THEORY"),
            ("EC502", "Microcontrollers & Embedded Systems", "BTECH-ECE", 5, 4.0, "THEORY"),
            ("EE501", "Power Systems Analysis", "BTECH-EEE", 5, 4.0, "THEORY"),
            ("EE502", "Control Systems", "BTECH-EEE", 5, 4.0, "THEORY"),
            ("ME501", "Applied Thermodynamics", "BTECH-MECH", 5, 4.0, "THEORY"),
            ("ME502", "Machine Design", "BTECH-MECH", 5, 4.0, "THEORY"),
            ("BCA301", "Web Application Development", "BCA", 3, 4.0, "THEORY"),
            ("BCA302", "Python Programming Lab", "BCA", 3, 2.0, "PRACTICAL"),
            ("MCA301", "Cloud Computing Architecture", "MCA", 3, 4.0, "ELECTIVE"),
            ("MBA301", "Corporate Financial Strategy", "MBA", 3, 4.0, "THEORY"),
        ]
        subjects = {}
        for code, name, c_code, sem_num, credits, stype in subject_specs:
            subj, _ = Subject.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "course": courses[c_code],
                    "semester": semesters[sem_num],
                    "credits": Decimal(str(credits)),
                    "subject_type": stype,
                    "max_marks": 100,
                    "passing_marks": 40,
                },
            )
            subjects[code] = subj

        # 5. Fictional Students (24 students)
        student_roster = [
            ("CSE1001", "Rahul Kumar", "BTECH-CSE", 5, 3, "A"),
            ("CSE1002", "Ananya Sharma", "BTECH-CSE", 5, 3, "A"),
            ("CSE1003", "Vikram Patel", "BTECH-CSE", 5, 3, "A"),
            ("CSE1004", "Priya Menon", "BTECH-CSE", 5, 3, "B"),
            ("CSE1005", "Arjun Reddy", "BTECH-CSE", 5, 3, "B"),
            ("CSE1006", "Sneha Iyer", "BTECH-CSE", 5, 3, "A"),
            ("CSE1007", "Karan Verma", "BTECH-CSE", 5, 3, "B"),
            ("CSE1008", "Divya Joshi", "BTECH-CSE", 4, 2, "A"),
            ("ECE2001", "Rohan Deshmukh", "BTECH-ECE", 5, 3, "A"),
            ("ECE2002", "Neha Kulkarni", "BTECH-ECE", 5, 3, "A"),
            ("ECE2003", "Siddharth Rao", "BTECH-ECE", 5, 3, "B"),
            ("ECE2004", "Pooja Hegde", "BTECH-ECE", 5, 3, "B"),
            ("EEE3001", "Amit Tiwari", "BTECH-EEE", 5, 3, "A"),
            ("EEE3002", "Kavya Krishnan", "BTECH-EEE", 5, 3, "A"),
            ("EEE3003", "Manish Gupta", "BTECH-EEE", 5, 3, "B"),
            ("MECH4001", "Deepak Choudhary", "BTECH-MECH", 5, 3, "A"),
            ("MECH4002", "Ritu Chauhan", "BTECH-MECH", 5, 3, "A"),
            ("MECH4003", "Nikhil Bansal", "BTECH-MECH", 5, 3, "B"),
            ("BCA5001", "Tanvi Malhotra", "BCA", 3, 2, "A"),
            ("BCA5002", "Harsh Vardhan", "BCA", 3, 2, "A"),
            ("MCA6001", "Ishita Bose", "MCA", 3, 2, "A"),
            ("MCA6002", "Saurabh Mishra", "MCA", 3, 2, "A"),
            ("MBA7001", "Aditi Kapoor", "MBA", 3, 2, "A"),
            ("MBA7002", "Pranav Jain", "MBA", 3, 2, "A"),
        ]

        students = {}
        for idx, (sid, full_name, c_code, sem_num, yr, sec) in enumerate(student_roster, start=1):
            fname, lname = full_name.split(" ", 1)
            username = sid.lower()
            email = f"{username}@student.institution.edu"
            user, u_created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": fname,
                    "last_name": lname,
                    "role": User.Role.STUDENT,
                    "department": courses[c_code].department,
                },
            )
            if u_created:
                user.set_password("Student@123")
                user.save()

            st, _ = Student.objects.get_or_create(
                student_id=sid,
                defaults={
                    "user": user,
                    "full_name": full_name,
                    "email": email,
                    "phone_number": f"90000{10000 + idx}",
                    "course": courses[c_code],
                    "department": courses[c_code].department,
                    "year": yr,
                    "semester": semesters[sem_num],
                    "section": sec,
                    "academic_year": "2026-2027",
                    "admission_year": 2027 - yr,
                    "status": Student.Status.ACTIVE,
                },
            )
            students[sid] = st

        # 6. Exams (Upcoming & Past)
        exam_specs = [
            ("EXM-CSE501", "BTECH-CSE", 5, "CS501", "REGULAR", today + timedelta(days=3), time(10, 0), time(13, 0), "204", "Main Examination Block", "Morning Session", "SCHEDULED", True),
            ("EXM-CSE502", "BTECH-CSE", 5, "CS502", "REGULAR", today + timedelta(days=6), time(10, 0), time(13, 0), "302", "Main Examination Block", "Morning Session", "SCHEDULED", True),
            ("EXM-CSE503", "BTECH-CSE", 5, "CS503", "REGULAR", today + timedelta(days=9), time(14, 0), time(17, 0), "105", "Science Block", "Afternoon Session", "SCHEDULED", True),
            ("EXM-CSE504", "BTECH-CSE", 5, "CS504", "REGULAR", today + timedelta(days=12), time(10, 0), time(13, 0), "208", "Main Examination Block", "Morning Session", "SCHEDULED", True),
            ("EXM-CSE505", "BTECH-CSE", 5, "CS505", "PRACTICAL", today + timedelta(days=15), time(9, 30), time(12, 30), "CS-LAB-2", "Computing Center", "Forenoon Lab", "SCHEDULED", True),
            ("EXM-CSE401-PAST", "BTECH-CSE", 4, "CS401", "SEMESTER", today - timedelta(days=120), time(10, 0), time(13, 0), "201", "Main Examination Block", "Past Session", "COMPLETED", True),
            ("EXM-ECE501", "BTECH-ECE", 5, "EC501", "REGULAR", today + timedelta(days=4), time(10, 0), time(13, 0), "401", "Electronics Block", "Morning Session", "SCHEDULED", True),
            ("EXM-ECE502", "BTECH-ECE", 5, "EC502", "REGULAR", today + timedelta(days=8), time(10, 0), time(13, 0), "402", "Electronics Block", "Morning Session", "SCHEDULED", True),
            ("EXM-EEE501", "BTECH-EEE", 5, "EE501", "REGULAR", today + timedelta(days=5), time(10, 0), time(13, 0), "305", "Engineering Block B", "Morning Session", "SCHEDULED", True),
            ("EXM-MECH501", "BTECH-MECH", 5, "ME501", "REGULAR", today + timedelta(days=5), time(14, 0), time(17, 0), "110", "Mechanical Block", "Afternoon Session", "SCHEDULED", True),
            ("EXM-BCA301", "BCA", 3, "BCA301", "REGULAR", today + timedelta(days=7), time(10, 0), time(13, 0), "108", "IT Block", "Morning Session", "SCHEDULED", True),
            ("EXM-MCA301", "MCA", 3, "MCA301", "SEMESTER", today + timedelta(days=10), time(14, 0), time(17, 0), "210", "IT Block", "Afternoon Session", "SCHEDULED", True),
            ("EXM-MBA301", "MBA", 3, "MBA301", "SEMESTER", today + timedelta(days=11), time(10, 0), time(13, 0), "M-101", "Management Block", "Morning Session", "SCHEDULED", True),
        ]
        for eid, c_code, sem_num, sub_code, etype, edate, stime, etime, room, bldg, sess, status, pub in exam_specs:
            Exam.objects.get_or_create(
                exam_id=eid,
                defaults={
                    "course": courses[c_code],
                    "semester": semesters[sem_num],
                    "subject": subjects[sub_code],
                    "exam_type": etype,
                    "exam_date": edate,
                    "start_time": stime,
                    "end_time": etime,
                    "room": room,
                    "building": bldg,
                    "exam_session": sess,
                    "instructions": "Carry institutional ID card and Hall Ticket. Report 20 minutes before exam start.",
                    "status": status,
                    "is_published": pub,
                },
            )

        # 7. Results (Published for Semester 4 + Draft for Semester 5)
        rahul = students["CSE1001"]
        for sub_code, marks, pub_status in [
            ("CS401", Decimal("88.00"), Result.PublicationStatus.PUBLISHED),
            ("CS402", Decimal("82.00"), Result.PublicationStatus.PUBLISHED),
            ("CS403", Decimal("76.00"), Result.PublicationStatus.PUBLISHED),
            ("CS501", Decimal("91.00"), Result.PublicationStatus.DRAFT),
        ]:
            Result.objects.get_or_create(
                student=rahul,
                semester=subjects[sub_code].semester,
                subject=subjects[sub_code],
                defaults={
                    "marks": marks,
                    "maximum_marks": Decimal("100.00"),
                    "publication_status": pub_status,
                },
            )

        for sid in ["CSE1002", "CSE1003", "CSE1004", "CSE1005"]:
            st = students[sid]
            for sub_code, m in [("CS401", Decimal("79.00")), ("CS402", Decimal("85.00")), ("CS403", Decimal("34.00") if sid == "CSE1005" else Decimal("71.00"))]:
                Result.objects.get_or_create(
                    student=st,
                    semester=semesters[4],
                    subject=subjects[sub_code],
                    defaults={
                        "marks": m,
                        "maximum_marks": Decimal("100.00"),
                        "publication_status": Result.PublicationStatus.PUBLISHED,
                    },
                )

        # 8. Examination Fees
        ExamFee.objects.get_or_create(
            student=rahul,
            semester=semesters[5],
            fee_type=ExamFee.FeeType.EXAMINATION,
            defaults={
                "amount": Decimal("2500.00"),
                "paid_amount": Decimal("0.00"),
                "due_date": today + timedelta(days=10),
                "payment_status": ExamFee.PaymentStatus.PENDING,
            },
        )
        for idx, sid in enumerate(["CSE1002", "CSE1003", "CSE1004", "CSE1005", "ECE2001", "EEE3001", "MECH4001", "BCA5001"]):
            st = students[sid]
            paid = Decimal("2500.00") if idx % 2 == 0 else Decimal("1250.00")
            ExamFee.objects.get_or_create(
                student=st,
                semester=st.semester,
                fee_type=ExamFee.FeeType.EXAMINATION,
                defaults={
                    "amount": Decimal("2500.00"),
                    "paid_amount": paid,
                    "due_date": today + timedelta(days=10),
                    "transaction_id": f"TXN2026{100 + idx}" if paid > 0 else "",
                },
            )

        # 9. Notifications
        notif_specs = [
            (
                "Semester 5 End-Term Examination Timetable Released",
                "The official timetable for Semester 5 Regular and Practical examinations has been published. Please verify your subject codes, timings, and room allocations on the Exam Timetable page.",
                Notification.Category.EXAM,
                Notification.Priority.HIGH,
                today + timedelta(days=20),
                True,
            ),
            (
                "Examination Fee Payment Deadline Announced",
                "Students appearing for Odd Semester examinations must clear their ₹2,500 examination fee before the due date to avoid late fee charges and hall ticket holds.",
                Notification.Category.FEE,
                Notification.Priority.URGENT,
                today + timedelta(days=5),
                True,
            ),
            (
                "Semester 4 Published Results & Revaluation Window",
                "Semester 4 examination results are now published. Students wishing to apply for revaluation may submit applications within 10 working days per Revaluation Rules.",
                Notification.Category.RESULT,
                Notification.Priority.MEDIUM,
                today + timedelta(days=15),
                True,
            ),
            (
                "Mandatory Hall Ticket & ID Verification Guidelines",
                "Candidates must carry a printed Hall Ticket and valid institutional photo ID card to the examination hall. Electronic smartwatches and programmable calculators are strictly prohibited.",
                Notification.Category.IMPORTANT,
                Notification.Priority.HIGH,
                today + timedelta(days=30),
                True,
            ),
        ]
        for title, desc, cat, prio, exp, pub in notif_specs:
            Notification.objects.get_or_create(
                title=title,
                defaults={
                    "description": desc,
                    "category": cat,
                    "priority": prio,
                    "expiry_date": exp,
                    "created_by": staff_user,
                    "status": Notification.Status.PUBLISHED,
                    "is_public": pub,
                },
            )

        # 10. Academic Calendar Events
        cal_specs = [
            ("Odd Semester Commencement", CalendarEvent.Category.SEMESTER_START, date(today.year, 7, 15), None),
            ("Mid-Term Internal Examinations", CalendarEvent.Category.INTERNAL_EXAMS, today - timedelta(days=25), today - timedelta(days=20)),
            ("Exam Fee Payment Deadline", CalendarEvent.Category.EXAM_FEE_DEADLINE, today + timedelta(days=10), None),
            ("Practical & Lab Examinations", CalendarEvent.Category.PRACTICAL_EXAMS, today + timedelta(days=14), today + timedelta(days=18)),
            ("End-Semester Theory Examinations", CalendarEvent.Category.SEMESTER_EXAMS, today + timedelta(days=3), today + timedelta(days=20)),
            ("Winter Semester Break", CalendarEvent.Category.SEMESTER_BREAK, today + timedelta(days=22), today + timedelta(days=35)),
            ("Odd Semester Result Publication", CalendarEvent.Category.RESULTS, today + timedelta(days=40), None),
            ("Revaluation Application Window", CalendarEvent.Category.REVALUATION, today + timedelta(days=42), today + timedelta(days=50)),
            ("Supplementary Examinations", CalendarEvent.Category.SUPPLEMENTARY_EXAMS, today + timedelta(days=60), today + timedelta(days=68)),
        ]
        for title, cat, sdate, edate in cal_specs:
            CalendarEvent.objects.get_or_create(
                title=title,
                start_date=sdate,
                defaults={
                    "category": cat,
                    "end_date": edate,
                    "description": f"Official academic schedule event: {title}.",
                    "is_published": True,
                },
            )

        # 11. Official PDF Documents + RAG Indexing
        doc_specs = [
            (
                "Examination Regulations",
                "Examination_Regulations.pdf",
                OfficialDocument.Category.REGULATIONS,
                [
                    "1. Eligibility: Students must maintain a minimum of 75% attendance in each subject to appear for end-semester examinations.",
                    "2. Missing an Examination: If a student misses a scheduled regular examination due to medical emergencies, an official medical certificate must be submitted to the Examination Cell within 48 hours. Otherwise the candidate is marked Absent (AB) and must appear in the next Supplementary Examination.",
                    "3. Passing Criteria: A minimum of 40% marks in each subject is required to pass. Unfair means in the exam hall lead to cancellation of the entire semester examination.",
                ],
            ),
            (
                "Fee Regulations",
                "Fee_Regulations.pdf",
                OfficialDocument.Category.FEE_RULES,
                [
                    "1. Standard Semester Examination Fee: The regular semester examination fee is INR 2,500 per semester for all B.Tech, BCA, MCA, and MBA programs.",
                    "2. Late Fee Policy: Payments made after the notified due date attract a late fine of INR 500 for up to 5 days and INR 1,000 thereafter.",
                    "3. Supplementary & Revaluation Fee: Supplementary exam fee is INR 750 per paper. Revaluation fee is INR 600 per subject.",
                ],
            ),
            (
                "Revaluation Rules",
                "Revaluation_Rules.pdf",
                OfficialDocument.Category.REVALUATION,
                [
                    "1. Revaluation Procedure: Students dissatisfied with their published theory examination marks may apply for revaluation within 10 working days from the date of result publication.",
                    "2. Process Steps: Submit the online Revaluation Request through the Examination Cell office, pay the revaluation fee of INR 600 per subject, and obtain the receipt.",
                    "3. Outcome: Answer scripts are evaluated independently by a second examiner. If marks change by 5% or more, the revised grade is updated and reflected on the official transcript.",
                ],
            ),
            (
                "Hall Ticket Guidelines",
                "Hall_Ticket_Guidelines.pdf",
                OfficialDocument.Category.HALL_TICKET,
                [
                    "1. Documents Required for Examination: Every candidate must bring (a) the printed official Hall Ticket issued by the Examination Cell and (b) a valid Institutional Student Photo ID card.",
                    "2. Reporting Time: Candidates must occupy their allotted seats at least 20 minutes before the examination start time. Entry is barred 30 minutes after commencement.",
                ],
            ),
            (
                "Academic Calendar Official Circular",
                "Academic_Calendar.pdf",
                OfficialDocument.Category.CALENDAR,
                [
                    "This circular outlines key semester milestones including Mid-Term Internal Exams, Exam Fee Deadlines, Practical Exams, End-Semester Examinations, Result Publication, and Supplementary Examinations for the 2026-2027 academic session.",
                ],
            ),
            (
                "Examination Instructions",
                "Examination_Instructions.pdf",
                OfficialDocument.Category.INSTRUCTIONS,
                [
                    "1. Use blue or black ballpoint pen only on answer booklets.",
                    "2. Mobile phones, smartwatches, Bluetooth devices, and programmable calculators are strictly prohibited inside the examination hall.",
                    "3. Verify your Student ID and Subject Code on the OMR/cover sheet before writing.",
                ],
            ),
        ]

        for title, filename, cat, paragraphs in doc_specs:
            doc, d_created = OfficialDocument.objects.get_or_create(
                title=title,
                defaults={
                    "description": f"Official {title} issued by the Controller of Examinations.",
                    "category": cat,
                    "version": "2026.1",
                    "uploaded_by": staff_user,
                    "published_status": OfficialDocument.Status.PUBLISHED,
                },
            )
            if d_created or not doc.file:
                pdf_bytes = _build_pdf_bytes(title, paragraphs)
                doc.file.save(filename, ContentFile(pdf_bytes), save=True)
                doc.extracted_text = extract_text_from_document(doc)
                doc.save(update_fields=["extracted_text"])
            index_document(doc)

        # 12. Curated FAQs
        faq_specs = [
            (
                "What documents are required for examination?",
                "You must carry your printed official Hall Ticket and your valid Institutional Student ID Card to every examination.",
                "Hall Ticket",
            ),
            (
                "What is the revaluation procedure?",
                "Apply within 10 working days of result publication via the Examination Cell office, pay ₹600 per theory subject, and retain your receipt. Revised marks are updated if the change is 5% or higher.",
                "Revaluation",
            ),
            (
                "What happens if I miss an examination?",
                "If you miss an exam due to a documented medical emergency, submit a medical certificate within 48 hours to the Examination Cell. Otherwise you will be marked Absent (AB) and must register for the Supplementary Examination.",
                "Regulations",
            ),
            (
                "How much is the standard semester examination fee?",
                "The regular semester examination fee is ₹2,500 per semester. Supplementary exams cost ₹750 per subject and revaluation is ₹600 per subject.",
                "Fees",
            ),
        ]
        for q, a, cat in faq_specs:
            KnowledgeFAQ.objects.get_or_create(question=q, defaults={"answer": a, "category": cat, "is_published": True})

        PortalSetting.objects.get_or_create(
            key="EXAM_REPORTING_MINUTES",
            defaults={"value": "20", "description": "Minutes students must arrive before exam start time.", "is_public": True},
        )
        log_audit_event(admin_user, "SEED_DATA_LOADED", None, new_value={"students": len(students)})
        self.stdout.write(self.style.SUCCESS("Successfully seeded Examination Cell Portal database and RAG index."))
