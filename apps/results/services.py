from decimal import Decimal, ROUND_HALF_UP
from apps.results.models import Result


def calculate_semester_summary(student, semester=None, include_draft: bool = False) -> dict:
    """Compute total marks, percentage, SGPA, CGPA, and backlog counts for a student."""
    qs = Result.objects.select_related("subject", "semester").filter(student=student)
    if not include_draft:
        qs = qs.filter(publication_status=Result.PublicationStatus.PUBLISHED)

    all_results = list(qs)
    if semester is not None:
        sem_results = [r for r in all_results if r.semester_id == semester.id]
    else:
        sem_results = all_results

    def _compute_metrics(items: list[Result]) -> dict:
        if not items:
            return {
                "total_marks": Decimal("0.00"),
                "max_marks": Decimal("0.00"),
                "percentage": Decimal("0.00"),
                "gpa": Decimal("0.00"),
                "backlogs": 0,
                "passed_count": 0,
                "total_subjects": 0,
                "overall_status": "N/A",
            }
        total_marks = sum(r.marks for r in items)
        max_marks = sum(r.maximum_marks for r in items)
        percentage = (
            ((total_marks / max_marks) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if max_marks > 0
            else Decimal("0.00")
        )
        total_credits = sum(r.subject.credits for r in items)
        weighted_points = sum(r.grade_point * r.subject.credits for r in items)
        gpa = (
            (weighted_points / total_credits).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if total_credits > 0
            else Decimal("0.00")
        )
        backlogs = sum(1 for r in items if r.result_status in {Result.ResultStatus.FAIL, Result.ResultStatus.BACKLOG, Result.ResultStatus.ABSENT})
        passed_count = len(items) - backlogs
        overall_status = "PASS" if backlogs == 0 else "BACKLOG"
        return {
            "total_marks": total_marks,
            "max_marks": max_marks,
            "percentage": percentage,
            "gpa": gpa,
            "backlogs": backlogs,
            "passed_count": passed_count,
            "total_subjects": len(items),
            "overall_status": overall_status,
        }

    sem_metrics = _compute_metrics(sem_results)
    cgpa_metrics = _compute_metrics(all_results)

    return {
        "results": sem_results,
        "total_marks": sem_metrics["total_marks"],
        "max_marks": sem_metrics["max_marks"],
        "percentage": sem_metrics["percentage"],
        "sgpa": sem_metrics["gpa"],
        "cgpa": cgpa_metrics["gpa"],
        "backlogs": sem_metrics["backlogs"],
        "total_backlogs": cgpa_metrics["backlogs"],
        "overall_status": sem_metrics["overall_status"],
    }
