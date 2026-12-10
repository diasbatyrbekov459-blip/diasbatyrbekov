from __future__ import annotations

from collections.abc import Iterable

from model import ScholarshipDecision, StudentRecord


def validate_threshold(min_avg: float) -> None:
    if type(min_avg) not in (int, float) or not 0.0 <= float(min_avg) <= 100.0:
        raise ValueError(f"Invalid min_avg threshold: {min_avg!r}")


def _evaluate_student(student: StudentRecord, threshold: float) -> ScholarshipDecision:
    if not student.grades:
        return ScholarshipDecision(
            student_id=student.student_id,
            eligible=False,
            average=None,
            reason="NO_GRADES",
        )

    avg = sum(student.grades) / len(student.grades)
    if student.debts > 0:
        return ScholarshipDecision(
            student_id=student.student_id,
            eligible=False,
            average=avg,
            reason="HAS_DEBTS",
        )
    if avg < threshold:
        return ScholarshipDecision(
            student_id=student.student_id,
            eligible=False,
            average=avg,
            reason="BELOW_THRESHOLD",
        )
    return ScholarshipDecision(
        student_id=student.student_id,
        eligible=True,
        average=avg,
        reason="ELIGIBLE",
    )


def evaluate_imperative(
    records: Iterable[StudentRecord],
    min_avg: float,
) -> tuple[list[ScholarshipDecision], list[ScholarshipDecision]]:
    validate_threshold(min_avg)
    threshold = float(min_avg)

    approved: list[ScholarshipDecision] = []
    rejected: list[ScholarshipDecision] = []

    for item in records:
        decision = _evaluate_student(item, threshold)
        if decision.eligible:
            approved.append(decision)
        else:
            rejected.append(decision)

    approved_sorted = sorted(
        approved,
        key=lambda d: (-(d.average if d.average is not None else -1.0), d.student_id),
    )
    rejected_sorted = sorted(rejected, key=lambda d: d.student_id)
    return approved_sorted, rejected_sorted


def evaluate_functional(
    records: Iterable[StudentRecord],
    min_avg: float,
) -> tuple[list[ScholarshipDecision], list[ScholarshipDecision]]:
    validate_threshold(min_avg)
    threshold = float(min_avg)

    decisions = tuple(_evaluate_student(item, threshold) for item in records)

    approved_sorted = sorted(
        (d for d in decisions if d.eligible),
        key=lambda d: (-(d.average if d.average is not None else -1.0), d.student_id),
    )
    rejected_sorted = sorted(
        (d for d in decisions if not d.eligible),
        key=lambda d: d.student_id,
    )
    return approved_sorted, rejected_sorted