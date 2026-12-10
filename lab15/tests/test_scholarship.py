from __future__ import annotations

import copy
import unittest

from model import ScholarshipDecision, StudentRecord
from rules import evaluate_functional, evaluate_imperative
from service import ScholarshipService
from sources import CsvTextStudentSource, MemoryStudentSource


class ScholarshipSubsystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.records = (
            StudentRecord(101, (90, 90), 0),
            StudentRecord(102, (90, 90), 0),
            StudentRecord(103, (85, 80), 0),
            StudentRecord(104, (95, 100), 1),
            StudentRecord(105, (), 0),
            StudentRecord(106, (100, 100), 0),
            StudentRecord(107, (70, 75), 0),
            StudentRecord(108, (85, 85), 0),
        )
        self.csv_text = (
            "student_id,grades,debts\n"
            "101,90 90,0\n"
            "102,90 90,0\n"
            "103,85 80,0\n"
            "104,95 100,1\n"
            "105,,0\n"
            "106,100 100,0\n"
            "107,70 75,0\n"
            "108,85 85,0\n"
        )

    def test_normal_calculation(self) -> None:
        approved, rejected = evaluate_imperative(self.records, 85.0)
        self.assertEqual(
            approved,
            [
                ScholarshipDecision(106, True, 100.0, "ELIGIBLE"),
                ScholarshipDecision(101, True, 90.0, "ELIGIBLE"),
                ScholarshipDecision(102, True, 90.0, "ELIGIBLE"),
                ScholarshipDecision(108, True, 85.0, "ELIGIBLE"),
            ],
        )
        self.assertEqual([r.student_id for r in rejected], [103, 104, 105, 107])

    def test_empty_collection(self) -> None:
        approved, rejected = evaluate_functional((), 85.0)
        self.assertEqual(approved, [])
        self.assertEqual(rejected, [])

    def test_empty_grades_excluded_without_zero(self) -> None:
        student = (StudentRecord(1, (), 0),)
        approved, rejected = evaluate_imperative(student, 0.0)
        self.assertEqual(approved, [])
        self.assertEqual(
            rejected,
            [ScholarshipDecision(1, False, None, "NO_GRADES")],
        )

    def test_boundary_threshold_included(self) -> None:
        student = (StudentRecord(1, (80, 90), 0),)
        approved, rejected = evaluate_imperative(student, 85.0)
        self.assertEqual(len(approved), 1)
        self.assertEqual(approved[0].average, 85.0)
        self.assertEqual(rejected, [])

    def test_tie_breaker_by_id(self) -> None:
        tied = (
            StudentRecord(20, (88, 88), 0),
            StudentRecord(5, (88, 88), 0),
            StudentRecord(12, (88, 88), 0),
        )
        approved, _ = evaluate_functional(tied, 80.0)
        self.assertEqual([d.student_id for d in approved], [5, 12, 20])

    def test_debts_reject_even_with_high_average(self) -> None:
        debtor = (StudentRecord(1, (100, 100), 2),)
        approved, rejected = evaluate_imperative(debtor, 60.0)
        self.assertEqual(approved, [])
        self.assertEqual(
            rejected,
            [ScholarshipDecision(1, False, 100.0, "HAS_DEBTS")],
        )

    def test_invalid_record_invariants(self) -> None:
        with self.assertRaises(ValueError):
            StudentRecord(0, (80,), 0)
        with self.assertRaises(ValueError):
            StudentRecord(1, (105,), 0)
        with self.assertRaises(ValueError):
            StudentRecord(1, (80,), -1)

    def test_invalid_threshold_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_imperative(self.records, -1.0)
        with self.assertRaises(ValueError):
            evaluate_functional(self.records, 101.0)

    def test_duplicate_id_rejected(self) -> None:
        dup_records = (
            StudentRecord(1, (90,), 0),
            StudentRecord(1, (95,), 0),
        )
        with self.assertRaises(ValueError):
            MemoryStudentSource(dup_records)

    def test_input_immutability(self) -> None:
        snapshot = copy.deepcopy(self.records)
        evaluate_imperative(self.records, 85.0)
        evaluate_functional(self.records, 85.0)
        self.assertEqual(self.records, snapshot)

    def test_equivalence_and_source_integration(self) -> None:
        mem_source = MemoryStudentSource(self.records)
        csv_source = CsvTextStudentSource(self.csv_text)

        res_mem_imp = ScholarshipService(mem_source, evaluate_imperative).run(85.0)
        res_mem_func = ScholarshipService(mem_source, evaluate_functional).run(85.0)
        res_csv_imp = ScholarshipService(csv_source, evaluate_imperative).run(85.0)
        res_csv_func = ScholarshipService(csv_source, evaluate_functional).run(85.0)

        self.assertEqual(res_mem_imp, res_mem_func)
        self.assertEqual(res_csv_imp, res_csv_func)
        self.assertEqual(res_mem_imp, res_csv_imp)

    def test_corrupted_csv_raises_value_error(self) -> None:
        bad_csv = "student_id,grades,debts\n10,not_a_number,0\n"
        with self.assertRaises(ValueError):
            CsvTextStudentSource(bad_csv).load()


if __name__ == "__main__":
    unittest.main()