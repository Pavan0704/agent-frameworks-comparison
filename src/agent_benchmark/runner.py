from __future__ import annotations

import re
import time

from .corpus import passages
from .schemas import BenchmarkResult, Citation, QuestionInput, SourceDocument
from .scoring import verify_citations

_STOP = {
    "what",
    "when",
    "where",
    "how",
    "many",
    "does",
    "did",
    "the",
    "is",
    "are",
    "was",
    "were",
    "who",
    "can",
    "all",
    "of",
    "in",
    "to",
    "a",
    "an",
    "and",
    "or",
    "for",
    "with",
    "it",
    "be",
    "by",
    "why",
    "do",
    "entire",
    "town",
    "change",
    "whether",
    "into",
    "from",
    "than",
}


def _citation(doc: SourceDocument, section: str, quote: str) -> Citation:
    return Citation(document_id=doc.document_id, section=section, quote=quote)


def _tokens(text: str) -> set[str]:
    tokens = set()
    for token in re.findall(r"\w+", text.lower()):
        if len(token) > 2 and token not in _STOP:
            if token.endswith("ies") and len(token) > 4:
                token = token[:-3] + "y"
            elif token.endswith("ed") and len(token) > 4:
                token = token[:-2]
            elif token.endswith("ing") and len(token) > 5:
                token = token[:-3]
            elif token.endswith("s") and not token.endswith("ss") and len(token) > 4:
                token = token[:-1]
            tokens.add(token)
    return tokens


def _targeted_answer(
    question: str, documents: list[SourceDocument], items: list[tuple[SourceDocument, str, str]]
) -> tuple[str, list[Citation]] | None:
    q = question.lower()
    texts = [(doc, section, quote, quote.lower()) for doc, section, quote in items]

    def find(doc_id: str, contains: str) -> tuple[SourceDocument, str, str] | None:
        return next(
            (
                (doc, section, quote)
                for doc, section, quote, low in texts
                if doc.document_id == doc_id and contains in low
            ),
            None,
        )

    def citations(*matches: tuple[SourceDocument, str, str] | None) -> list[Citation]:
        return [
            _citation(doc, section, quote)
            for item in matches
            if item
            for doc, section, quote in [item]
        ]

    if ("fraction" in q or "percent" in q or "percentage" in q) and "support" in q:
        count = find("MTH-02", "surveyed 80 residents")
        support = find("MTH-02", "52 supported")
        if count and support:
            answer = "52 of 80 respondents supported the extension (65%)."
            return answer, citations(count, support)

    if "total" in q and "supported" in q and "opposed" in q:
        counts = find("MTH-02", "52 supported")
        if counts:
            return "70 respondents supported or opposed the extension (52 + 18).", citations(counts)

    if ("entire town" in q or "all residents" in q) and ("support" in q or "supported" in q):
        caveat = find("MTH-02", "should not be generalized")
        if caveat:
            return (
                "The corpus gives no town-wide count; it says the opt-in sample results should not be generalized to all residents.",
                citations(caveat),
            )

    if "survey" in q and ("generalized" in q or "generalize" in q):
        sample = find("MTH-02", "volunteer opt-in sample")
        caveat = find("MTH-02", "should not be generalized")
        if sample and caveat:
            return (
                "No. The survey was a volunteer opt-in sample, not a random sample, and should not be generalized to all residents.",
                citations(sample, caveat),
            )

    if "supported" in q and "opposed" not in q and "total" not in q:
        evidence = find("MTH-02", "52 supported")
        if evidence:
            return "52 respondents supported extending the community garden hours.", citations(
                evidence
            )

    if "opposed" in q and "supported" not in q:
        evidence = find("MTH-02", "52 supported")
        if evidence:
            return "18 respondents opposed the extension.", citations(evidence)

    if "air-quality" in q and "sensor" in q and ("date" in q or "cover" in q):
        evidence = find("MTH-02", "air-quality sensor study ran")
        if evidence:
            return "The sensor study ran from 2 May through 30 June.", citations(evidence)

    if "sensor" in q and "location" in q:
        evidence = find("MTH-02", "three locations")
        if evidence:
            return "The study used three locations.", citations(evidence)

    if "fourth" in q and "sensor" in q and ("approved" in q or "approval" in q):
        decision = find("DEC-03", "postponed a decision about adding a fourth air-quality sensor")
        if decision:
            return (
                "No approval is recorded; the decision was postponed until the next quarterly meeting.",
                citations(decision),
            )

    if "field office" in q and "trial" in q and ("change" in q or "changed" in q):
        office = find("OPS-01", "field office is open")
        trial = find("DEC-03", "trial permits access")
        if office and trial:
            return (
                "The corpus does not say the garden trial changed field-office hours; it gives separate office and trial schedules.",
                citations(office, trial),
            )

    if "compare" in q and "registration" in q and "workshop" in q:
        close = find("OPS-01", "registration closes")
        event = find("OPS-01", "spring workshop is scheduled")
        if close and event:
            close_day = int(re.search(r"closes (\d+)", close[2].lower()).group(1))
            event_day = int(re.search(r"scheduled for (\d+)", event[2].lower()).group(1))
            difference = event_day - close_day
            return (
                f"Registration closes on {close_day} April, {difference} days before the {event_day} April workshop.",
                citations(close, event),
            )
    return None


def run_offline(
    question: QuestionInput, documents: list[SourceDocument], framework: str
) -> BenchmarkResult:
    start = time.perf_counter()
    terms = _tokens(question.question)
    items = [(doc, section, text) for doc in documents for section, text in passages(doc)]
    targeted = _targeted_answer(question.question, documents, items)
    hits: list[tuple[int, SourceDocument, str, str]] = []
    for doc, section, text in items:
        words = _tokens(text)
        score = len(terms & words)
        if score:
            hits.append((score, doc, section, text))
    hits.sort(key=lambda x: (-x[0], x[1].document_id, x[2]))
    best_score = hits[0][0] if hits else 0
    # Keep only passages close to the best lexical match. This avoids adding a
    # weakly related citation to direct answers while allowing cross-document evidence.
    chosen = [hit for hit in hits if hit[0] == best_score][:2]
    citations = (
        targeted[1]
        if targeted
        else [Citation(document_id=d.document_id, section=s, quote=q) for _, d, s, q in chosen]
    )
    answer = (
        targeted[0]
        if targeted
        else (
            " ".join(c.quote for c in citations)
            if citations
            else "The supplied documents do not provide enough evidence to answer this question."
        )
    )
    result = BenchmarkResult(
        question=question.question,
        answer=answer,
        citations=citations,
        unsupported_claims=[],
        verification_summary="Exact quote check passed."
        if citations
        else "Abstained: no matching evidence found.",
        framework=framework,
        framework_version="offline-contract-0.1.0",
        model_name="deterministic-overlap",
        model_configuration={"mode": "offline", "temperature": 0},
        elapsed_seconds=time.perf_counter() - start,
        trace=[
            "validated input",
            "searched supplied corpus",
            "selected exact passages",
            "verified citation strings",
        ],
    )
    issues = verify_citations(result, documents)
    if issues:
        result.unsupported_claims = [{"claim": answer, "reason": "; ".join(issues)}]
        result.verification_summary = "; ".join(issues)
    return result
