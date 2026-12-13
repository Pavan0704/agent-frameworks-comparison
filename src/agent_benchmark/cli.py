from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer
from rich import print

from .adapters import FRAMEWORKS
from .adapters.runtime import ensure_frameworks_installed, run_framework
from .corpus import load_corpus
from .logging import append_run, read_runs
from .runner import run_offline
from .schemas import BenchmarkResult, QuestionInput
from .scoring import citation_metrics

app = typer.Typer(help="Offline-first agent framework comparison")
ROOT = Path(__file__).resolve().parents[2]


def _questions(path: Path) -> list[dict[str, str]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise typer.BadParameter("Question file must contain a JSON list")
    for row in raw:
        if not isinstance(row, dict) or not isinstance(row.get("question"), str):
            raise typer.BadParameter("Every question must be an object with a question string")
    return raw


def _config_value_path(config: dict[str, Any], key: str, fallback: Path) -> Path:
    value = config.get(key)
    if value is None:
        return fallback
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


@app.command("list-frameworks")
def list_frameworks() -> None:
    for name, description in FRAMEWORKS.items():
        print(f"[bold]{name}[/bold]: {description}")


@app.command()
def run(
    framework: str = typer.Option(..., help="Framework label"),
    question: str = typer.Option(..., help="Question text"),
    corpus: Path = typer.Option(ROOT / "data/sources", exists=True, file_okay=False),
    output: Path = typer.Option(
        ..., help="New JSONL output path; existing files are never overwritten"
    ),
    dry_run: bool = typer.Option(False, help="Validate and show the planned steps without running"),
    contract_demo: bool = typer.Option(
        False, help="Use the shared lexical baseline instead of the native adapter"
    ),
) -> None:
    if framework not in FRAMEWORKS:
        raise typer.BadParameter(f"Choose one of: {', '.join(FRAMEWORKS)}")
    if output.exists():
        raise typer.BadParameter(f"Output already exists: {output}; choose a new path")
    docs = load_corpus(corpus)
    item = QuestionInput(question=question)
    if dry_run:
        print(
            {
                "framework": framework,
                "question": question,
                "documents": len(docs),
                "steps": ["search corpus", "draft answer", "verify citations"],
                "model_calls": 0,
            }
        )
        return
    result = (
        run_offline(item, docs, framework)
        if contract_demo
        else run_framework(framework, item, docs)
    )
    append_run(output, "adhoc", item, result, 1)
    print(result.model_dump())


@app.command("run-all")
def run_all(
    output: Path | None = typer.Option(
        None, help="New JSONL output path; config output is used when omitted"
    ),
    config_path: Path | None = typer.Option(None, "--config", exists=True, dir_okay=False),
    questions: Path | None = typer.Option(None, exists=True),
    corpus: Path | None = typer.Option(None, exists=True, file_okay=False),
    dry_run: bool = typer.Option(False),
    contract_demo: bool = typer.Option(
        False, help="Use the shared lexical baseline instead of framework adapters"
    ),
    repeats: int | None = typer.Option(None, min=1, max=10, help="Runs per question and framework"),
) -> None:
    config: dict[str, Any] = {}
    if config_path is not None:
        import yaml

        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise typer.BadParameter("Benchmark config must be a YAML object")
        config = loaded
    output = output or _config_value_path(config, "output", ROOT / "results/runs.jsonl")
    questions = questions or _config_value_path(config, "questions", ROOT / "data/questions.json")
    corpus = corpus or _config_value_path(config, "corpus", ROOT / "data/sources")
    repeats = repeats or int(config.get("repeats", 1))
    frameworks = config.get("frameworks", list(FRAMEWORKS))
    if (
        not isinstance(frameworks, list)
        or not frameworks
        or any(name not in FRAMEWORKS for name in frameworks)
    ):
        raise typer.BadParameter(
            "Config frameworks must be a non-empty list of known framework names"
        )
    if repeats < 1 or repeats > 10:
        raise typer.BadParameter("Repeats must be between 1 and 10")
    if output.exists() and not dry_run:
        raise typer.BadParameter(f"Output already exists: {output}; choose a new path")
    if not dry_run and not contract_demo:
        ensure_frameworks_installed(frameworks)
    items = _questions(questions)
    docs = load_corpus(corpus)
    plan = {
        "frameworks": frameworks,
        "questions": len(items),
        "repeats": repeats,
        "model_calls": 0,
        "mode": "offline contract demo" if contract_demo else "framework-native offline",
    }
    if dry_run:
        print(plan)
        return
    for framework in frameworks:
        for row in items:
            item = QuestionInput(question=row["question"], question_id=row.get("id", "adhoc"))
            for run_number in range(1, repeats + 1):
                result = (
                    run_offline(item, docs, framework)
                    if contract_demo
                    else run_framework(framework, item, docs)
                )
                append_run(output, item.question_id, item, result, run_number)
    print(f"Wrote {len(frameworks) * len(items) * repeats} records to {output}")


@app.command()
def summarize(
    results: Path = typer.Argument(..., exists=True),
    corpus: Path = typer.Option(ROOT / "data/sources", exists=True, file_okay=False),
    csv_output: Path = typer.Option(ROOT / "reports/framework-summary.csv"),
    plot_output: Path = typer.Option(ROOT / "reports/figures/elapsed-by-framework.png"),
    review_output: Path = typer.Option(ROOT / "reports/human-review.csv"),
) -> None:
    import matplotlib.pyplot as plt
    import pandas as pd

    rows = read_runs(results)
    documents = load_corpus(corpus)
    metrics: list[dict[str, Any]] = []
    for row in rows:
        output = row["output"]
        citation = citation_metrics(BenchmarkResult.model_validate(output), documents)
        metrics.append(
            {
                "question_id": row["question_id"],
                "framework": output["framework"],
                "framework_version": output["framework_version"],
                "run_number": row["run_number"],
                "elapsed_seconds": output["elapsed_seconds"],
                "citation_precision_exact_match": citation["citation_precision"],
                "citation_presence_proxy": citation["citation_coverage"],
                "answer_correctness_human_review": None,
                "completed": bool(output.get("answer")) and output.get("error") is None,
                "unsupported_claim_count": len(output.get("unsupported_claims", [])),
                "input_tokens": output.get("input_tokens"),
                "output_tokens": output.get("output_tokens"),
                "estimated_cost_usd": output.get("estimated_cost_usd"),
                "error": output.get("error"),
            }
        )
    frame = pd.DataFrame(metrics)
    summary = frame.groupby("framework", as_index=False).agg(
        runs=("question_id", "count"),
        mean_elapsed_seconds=("elapsed_seconds", "mean"),
        std_elapsed_seconds=("elapsed_seconds", "std"),
        mean_exact_match_citation_precision=("citation_precision_exact_match", "mean"),
        mean_citation_presence_proxy=("citation_presence_proxy", "mean"),
        answer_correctness_human_review=("answer_correctness_human_review", "mean"),
        completion_rate=("completed", "mean"),
        unsupported_claims_reported=("unsupported_claim_count", "sum"),
        mean_input_tokens=("input_tokens", "mean"),
        mean_output_tokens=("output_tokens", "mean"),
        mean_estimated_cost_usd=("estimated_cost_usd", "mean"),
        errors=("error", lambda values: values.notna().sum()),
    )
    csv_output.parent.mkdir(parents=True, exist_ok=True)
    plot_output.parent.mkdir(parents=True, exist_ok=True)
    review_output.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(csv_output, index=False)
    review = frame[["question_id", "framework", "framework_version", "run_number"]].copy()
    review["answer_correctness_0_1"] = ""
    review["citation_precision_0_1"] = ""
    review["citation_coverage_0_1"] = ""
    review["unsupported_claim_rate_0_1"] = ""
    review["completion_0_1"] = ""
    review["review_notes"] = ""
    review.to_csv(review_output, index=False)
    plot_data = summary.sort_values("mean_elapsed_seconds")
    ax = plot_data.plot.barh(
        x="framework", y="mean_elapsed_seconds", legend=False, color="#3377aa"
    )
    ax.set_xlabel("Mean elapsed seconds")
    ax.set_ylabel("Framework adapter")
    ax.set_title("Deterministic offline orchestration runtime (not model quality)")
    ax.bar_label(ax.containers[0], fmt="%.3f", padding=4)
    plt.tight_layout()
    plt.savefig(plot_output, dpi=160)
    plt.close()
    print(
        {
            "records": len(rows),
            "by_framework": summary.to_dict(orient="records"),
            "csv": str(csv_output),
            "plot": str(plot_output),
            "human_review_template": str(review_output),
            "note": "Runtime and exact-string checks only. Answer correctness needs human review.",
        }
    )


if __name__ == "__main__":
    app()
