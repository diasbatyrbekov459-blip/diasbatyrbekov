from __future__ import annotations

import argparse
import sys
from pathlib import Path

from model import StudentRecord
from rules import evaluate_functional, evaluate_imperative
from service import ScholarshipService
from sources import CsvTextStudentSource, MemoryStudentSource, load_csv_file

SAMPLE_RECORDS = (
    StudentRecord(101, (90, 90), 0),
    StudentRecord(102, (90, 90), 0),
    StudentRecord(103, (85, 80), 0),
    StudentRecord(104, (95, 100), 1),
    StudentRecord(105, (), 0),
    StudentRecord(106, (100, 100), 0),
    StudentRecord(107, (70, 75), 0),
    StudentRecord(108, (85, 85), 0),
)

SAMPLE_CSV = """student_id,grades,debts
101,90 90,0
102,90 90,0
103,85 80,0
104,95 100,1
105,,0
106,100 100,0
107,70 75,0
108,85 85,0
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Подсистема назначения стипендии (Вариант 1)")
    parser.add_argument("--min-avg", type=float, default=85.0, help="Порог среднего балла (0..100)")
    parser.add_argument(
        "--rule",
        choices=("imperative", "functional"),
        default="imperative",
        help="Реализация вычислительного правила",
    )
    parser.add_argument(
        "--source",
        choices=("memory", "csv-text", "csv-file"),
        default="memory",
        help="Источник данных",
    )
    parser.add_argument("--csv-path", type=Path, help="Путь к UTF-8 CSV-файлу при --source csv-file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    rule = evaluate_imperative if args.rule == "imperative" else evaluate_functional

    try:
        if args.source == "memory":
            source = MemoryStudentSource(SAMPLE_RECORDS)
        elif args.source == "csv-text":
            source = CsvTextStudentSource(SAMPLE_CSV)
        else:
            if args.csv_path is None:
                print("Ошибка: укажите --csv-path для источника csv-file", file=sys.stderr)
                return 2
            source = load_csv_file(args.csv_path)

        approved, rejected = ScholarshipService(source=source, rule=rule).run(args.min_avg)
    except (ValueError, OSError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1

    print("Допущены:")
    for item in approved:
        print(f"  ID={item.student_id}: avg={item.average:.2f} ({item.reason})")

    print("Отказано:")
    for item in rejected:
        avg_str = f"{item.average:.2f}" if item.average is not None else "N/A"
        print(f"  ID={item.student_id}: avg={avg_str} ({item.reason})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())