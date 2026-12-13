from __future__ import annotations

from .schemas import BenchmarkResult, SourceDocument


def verify_citations(result: BenchmarkResult, documents: list[SourceDocument]) -> list[str]:
    by_id = {d.document_id: d for d in documents}
    issues: list[str] = []
    for citation in result.citations:
        doc = by_id.get(citation.document_id)
        if doc is None or citation.quote not in doc.text:
            issues.append(
                f"Invalid or non-exact citation: {citation.document_id}/{citation.section}"
            )
    if result.answer.strip() and not result.citations:
        issues.append("Answer has no citations")
    return issues


def citation_metrics(result: BenchmarkResult, documents: list[SourceDocument]) -> dict[str, float]:
    issues = verify_citations(result, documents)
    precision = (
        0.0
        if not result.citations
        else 1 - sum("Invalid" in x for x in issues) / len(result.citations)
    )
    coverage = 0.0 if not result.answer.strip() else (1.0 if result.citations else 0.0)
    return {"citation_precision": precision, "citation_coverage": coverage}
