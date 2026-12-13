from agent_benchmark.schemas import BenchmarkResult, Citation, SourceDocument
from agent_benchmark.scoring import citation_metrics


def test_metrics_for_valid_quote():
    doc = SourceDocument(document_id="D-1", title="d", text="A supported fact.")
    result = BenchmarkResult(
        question="q",
        answer="A supported fact.",
        citations=[Citation(document_id="D-1", section="S1", quote="A supported fact.")],
        unsupported_claims=[],
        verification_summary="",
        framework="x",
        framework_version="x",
        model_name="x",
    )
    assert citation_metrics(result, [doc]) == {"citation_precision": 1.0, "citation_coverage": 1.0}
