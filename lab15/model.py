from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StudentRecord:
    student_id: int
    grades: tuple[int, ...]
    debts: int

    def __post_init__(self) -> None:
        if type(self.student_id) is not int or self.student_id <= 0:
            raise ValueError(f"Invalid student_id: {self.student_id!r}")
        if not isinstance(self.grades, tuple):
            raise ValueError("grades must be a tuple of ints")
        if any(type(g) is not int or not 0 <= g <= 100 for g in self.grades):
            raise ValueError(f"Invalid grades: {self.grades!r}")
        if type(self.debts) is not int or self.debts < 0:
            raise ValueError(f"Invalid debts count: {self.debts!r}")


@dataclass(frozen=True)
class ScholarshipDecision:
    student_id: int
    eligible: bool
    average: float | None
    reason: str