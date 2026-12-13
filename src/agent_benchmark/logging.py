from __future__ import annotations

import json
from pathlib import Path

from .schemas import BenchmarkResult, QuestionInput, RunRecord


def append_run(
    path: Path, question_id: str, question: QuestionInput, result: BenchmarkResult, run_number: int
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = RunRecord(
        question_id=question_id, input=question, output=result, run_number=run_number
    )
    with path.open("a", encoding="utf-8") as stream:
        stream.write(record.model_dump_json() + "\n")


def read_runs(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]
