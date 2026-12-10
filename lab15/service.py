from __future__ import annotations

from collections.abc import Callable

from model import ScholarshipDecision, StudentRecord
from rules import evaluate_imperative
from sources import StudentSource

RuleFn = Callable[
    [Iterable_or_Tuple := tuple[StudentRecord, ...], float],
    tuple[list[ScholarshipDecision], list[ScholarshipDecision]],
]


class ScholarshipService:
    def __init__(self, source: StudentSource, rule: RuleFn = evaluate_imperative) -> None:
        self._source = source
        self._rule = rule

    def run(self, min_avg: float) -> tuple[list[ScholarshipDecision], list[ScholarshipDecision]]:
        records = self._source.load()
        return self._rule(records, min_avg)