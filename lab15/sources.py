from __future__ import annotations

import csv
from collections.abc import Iterable, Sequence
from io import StringIO
from pathlib import Path
from typing import Protocol

from model import StudentRecord


class StudentSource(Protocol):
    def load(self) -> tuple[StudentRecord, ...]: ...


def _ensure_unique_ids(records: Iterable[StudentRecord]) -> tuple[StudentRecord, ...]:
    seen: set[int] = set()
    result: list[StudentRecord] = []
    for rec in records:
        if rec.student_id in seen:
            raise ValueError(f"Duplicate student_id: {rec.student_id}")
        seen.add(rec.student_id)
        result.append(rec)
    return tuple(result)


class MemoryStudentSource:
    def __init__(self, records: Sequence[StudentRecord]) -> None:
        self._records = _ensure_unique_ids(records)

    def load(self) -> tuple[StudentRecord, ...]:
        return self._records


class CsvTextStudentSource:
    REQUIRED_COLUMNS = {"student_id", "grades", "debts"}

    def __init__(self, csv_text: str) -> None:
        self._csv_text = csv_text

    def load(self) -> tuple[StudentRecord, ...]:
        reader = csv.DictReader(StringIO(self._csv_text))
        if reader.fieldnames is None:
            raise ValueError("Empty or invalid CSV header")
        missing = self.REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing:
            raise ValueError(f"Missing required CSV columns: {sorted(missing)}")

        parsed: list[StudentRecord] = []
        for line_no, row in enumerate(reader, start=2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV row at line {line_no}")
            try:
                sid = int(row["student_id"].strip())
                debts = int(row["debts"].strip())
                raw_grades = row["grades"].strip()
                grades = (
                    tuple(int(part) for part in raw_grades.split())
                    if raw_grades
                    else ()
                )
            except ValueError as exc:
                raise ValueError(f"Invalid numeric data at line {line_no}") from exc

            parsed.append(StudentRecord(student_id=sid, grades=grades, debts=debts))

        return _ensure_unique_ids(parsed)


def load_csv_file(path: str | Path) -> CsvTextStudentSource:
    content = Path(path).read_text(encoding="utf-8")
    return CsvTextStudentSource(content)