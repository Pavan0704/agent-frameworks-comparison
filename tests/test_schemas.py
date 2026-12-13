import pytest
from pydantic import ValidationError

from agent_benchmark.schemas import BenchmarkResult, QuestionInput


def test_question_rejects_empty_text():
    with pytest.raises(ValidationError):
        QuestionInput(question="")


def test_result_round_trip():
    result = BenchmarkResult(
        question="q",
        answer="a",
        citations=[],
        unsupported_claims=[],
        verification_summary="ok",
        framework="langgraph",
        framework_version="demo",
        model_name="offline",
    )
    assert BenchmarkResult.model_validate_json(result.model_dump_json()) == result
