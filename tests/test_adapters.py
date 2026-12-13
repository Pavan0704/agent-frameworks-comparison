import pytest

from agent_benchmark.adapters import FRAMEWORKS
from agent_benchmark.adapters.runtime import ensure_frameworks_installed, run_framework
from agent_benchmark.corpus import load_corpus
from agent_benchmark.runner import run_offline
from agent_benchmark.schemas import QuestionInput


def test_contract_demo_returns_shared_schema_for_each_label():
    docs = load_corpus(__import__("pathlib").Path(__file__).parents[1] / "data/sources")
    for framework in FRAMEWORKS:
        result = run_offline(
            QuestionInput(question="How many volunteer researchers are there?"), docs, framework
        )
        assert result.framework == framework
        assert result.citations
        assert result.model_name == "deterministic-overlap"


def test_framework_native_offline_adapters():
    try:
        ensure_frameworks_installed(list(FRAMEWORKS))
    except RuntimeError as exc:
        pytest.skip(str(exc))
    docs = load_corpus(__import__("pathlib").Path(__file__).parents[1] / "data/sources")
    question = QuestionInput(question="How many volunteer researchers are there?")
    for framework in FRAMEWORKS:
        result = run_framework(framework, question, docs)
        assert result.framework_version
        assert result.citations
        assert "deterministic-offline" in result.model_configuration["execution_mode"]
