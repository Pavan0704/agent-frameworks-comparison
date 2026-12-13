from agent_benchmark.schemas import BenchmarkResult, Citation, SourceDocument
from agent_benchmark.scoring import verify_citations


def _result(citations):
    return BenchmarkResult(
        question="q",
        answer="fact",
        citations=citations,
        unsupported_claims=[],
        verification_summary="",
        framework="x",
        framework_version="x",
        model_name="x",
    )


def test_exact_citation_passes():
    doc = SourceDocument(document_id="D-1", title="d", text="A supported fact.")
    assert (
        verify_citations(
            _result([Citation(document_id="D-1", section="Section 1", quote="A supported fact.")]),
            [doc],
        )
        == []
    )


def test_invalid_and_missing_citations_are_flagged():
    doc = SourceDocument(document_id="D-1", title="d", text="A supported fact.")
    bad = Citation(document_id="D-1", section="Section 1", quote="Unsupported wording")
    assert verify_citations(_result([bad]), [doc])
    assert verify_citations(_result([]), [doc]) == ["Answer has no citations"]
