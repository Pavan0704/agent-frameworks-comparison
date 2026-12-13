from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class QuestionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1)
    question_id: str = "adhoc"


class Citation(BaseModel):
    document_id: str
    section: str
    quote: str = Field(min_length=1)


class UnsupportedClaim(BaseModel):
    claim: str
    reason: str


class BenchmarkResult(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    unsupported_claims: list[UnsupportedClaim]
    verification_summary: str
    framework: str
    framework_version: str
    model_name: str
    model_configuration: dict[str, object] = Field(default_factory=dict)
    elapsed_seconds: float = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None
    trace: list[str] = Field(default_factory=list)
    error: str | None = None


class SourceDocument(BaseModel):
    document_id: str
    title: str
    text: str


class RunRecord(BaseModel):
    question_id: str
    input: QuestionInput
    output: BenchmarkResult
    run_number: int = 1
