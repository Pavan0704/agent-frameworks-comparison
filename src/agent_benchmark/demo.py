"""Streamlit portfolio demo for the offline citation-grounded workflow."""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from agent_benchmark.corpus import load_corpus
from agent_benchmark.scoring import citation_metrics
from agent_benchmark.runner import run_offline
from agent_benchmark.schemas import BenchmarkResult, QuestionInput


st.set_page_config(
    page_title="Agent Frameworks in Practice",
    page_icon="🔎",
    layout="wide",
)

CORPUS_DIR = ROOT / "data" / "sources"
QUESTIONS_FILE = ROOT / "data" / "questions.json"
RUNS_FILE = ROOT / "results" / "framework-native-offline-final-2026-12-12.jsonl"


@st.cache_data
def load_questions() -> list[dict[str, str]]:
    rows = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    return [
        {"id": str(row.get("id", "")), "question": str(row["question"])}
        for row in rows
    ]


documents = load_corpus(CORPUS_DIR)
doc_titles = {doc.document_id: doc.title for doc in documents}
questions = load_questions()

st.title("Agent Frameworks in Practice")
st.caption("A small, reproducible study of citation-grounded research workflows.")
st.info(
    "This demo is fully offline and deterministic. It does not call an LLM or the internet. "
    "The framework adapters in the recorded comparison wrap the same evidence workflow, "
    "so those timings describe orchestration overhead, not answer quality.",
    icon="ℹ️",
)

try_tab, compare_tab, method_tab = st.tabs(
    ["Try the research workflow", "Recorded framework comparison", "Method and limits"]
)

with try_tab:
    st.subheader("Ask a question about the bundled sources")
    examples = {row["id"]: row["question"] for row in questions}
    selected_id = st.selectbox(
        "Start with a fixed benchmark question",
        options=["Custom question", *examples],
        format_func=lambda key: (
            "Write your own question" if key == "Custom question" else f"{key}: {examples[key]}"
        ),
    )
    initial_question = "" if selected_id == "Custom question" else examples[selected_id]
    question_text = st.text_area(
        "Question",
        value=initial_question,
        max_chars=500,
        height=90,
        help="The workflow can only use the three bundled fictional source documents.",
    )
    run_clicked = st.button("Run offline workflow", type="primary")

    if run_clicked:
        if not question_text.strip():
            st.warning("Enter a question first.")
        else:
            try:
                result = run_offline(
                    QuestionInput(
                        question=question_text.strip(),
                        question_id=selected_id if selected_id != "Custom question" else "demo",
                    ),
                    documents,
                    framework="offline-demo",
                )
                st.session_state["latest_demo_result"] = result.model_dump()
            except Exception as exc:  # Present expected input/workflow errors to the visitor.
                st.error(f"The offline workflow could not complete: {exc}")

    saved_result = st.session_state.get("latest_demo_result")
    if saved_result:
        result = BenchmarkResult.model_validate(saved_result)
        st.divider()
        st.markdown("### Answer")
        st.write(result.answer)
        st.caption(result.verification_summary)

        if result.citations:
            st.markdown("### Exact passages selected")
            for citation in result.citations:
                title = doc_titles.get(citation.document_id, citation.document_id)
                st.markdown(f"**{citation.document_id} · {title} · {citation.section}**")
                st.code(citation.quote, language=None)
        else:
            st.caption("No matching evidence was selected, so the workflow abstained.")

        with st.expander("Execution trace"):
            for step in result.trace:
                st.write(f"• {step}")
        st.caption(
            f"Elapsed time: {result.elapsed_seconds:.4f} s · "
            "Mode: deterministic lexical evidence selection"
        )

with compare_tab:
    st.subheader("One saved offline run across four adapters")
    st.write(
        "The table summarizes the checked-in run of 20 questions per adapter. "
        "These results are reproducible orchestration traces, not a model-quality leaderboard."
    )

    @st.cache_data
    def load_run_rows() -> list[dict[str, Any]]:
        rows = []
        with RUNS_FILE.open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    rows.append(json.loads(line))
        return rows

    try:
        run_rows = load_run_rows()
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in run_rows:
            grouped[row["output"]["framework"]].append(row["output"])

        summary_rows = []
        for framework, outputs in sorted(grouped.items()):
            results = [BenchmarkResult.model_validate(output) for output in outputs]
            metrics = [citation_metrics(result, documents) for result in results]
            runtimes = [result.elapsed_seconds for result in results]
            summary_rows.append(
                {
                    "Framework": framework,
                    "Runs": len(outputs),
                    "Mean runtime (s)": round(statistics.mean(runtimes), 4),
                    "Exact quote match proxy": round(
                        statistics.mean(metric["citation_precision"] for metric in metrics), 3
                    ),
                    "Citation presence proxy": round(
                        statistics.mean(metric["citation_coverage"] for metric in metrics), 3
                    ),
                    "Tokens / cost": "Not measured",
                }
            )

        if summary_rows:
            c1, c2, c3 = st.columns(3)
            c1.metric("Framework adapters", len(summary_rows))
            c2.metric("Recorded runs", len(run_rows))
            c3.metric("Questions per adapter", len(run_rows) // len(summary_rows))
            st.dataframe(summary_rows, hide_index=True, use_container_width=True)
            st.bar_chart(
                summary_rows,
                x="Framework",
                y="Mean runtime (s)",
                y_label="Seconds · lower is faster in this offline run",
            )
        else:
            st.warning("The saved run file contains no records.")
    except FileNotFoundError:
        st.error("The saved comparison run file is missing from this repository.")

    st.warning(
        "Exact quote matching only checks that citation text appears in its named source. "
        "It does not judge whether the quote supports the answer. Human answer and entailment "
        "scores are not included in this demo."
    )

with method_tab:
    st.subheader("What this demo does")
    st.markdown(
        """
        - Reads only three self-authored fictional reference documents bundled with the project.
        - Ranks source passages by token overlap and returns exact source quotes.
        - Checks citation strings against the supplied documents.
        - Shows fixed benchmark results from LangGraph, Deep Agents, CrewAI, and AutoGen adapters.
        """
    )
    st.subheader("What this demo does not claim")
    st.markdown(
        """
        - It does not make model calls, estimate token use or cost, or measure answer quality.
        - The lexical selector can miss relevant passages or select weakly related evidence.
        - Exact quote presence is not semantic citation verification.
        - Deep Agents is built on LangGraph, so those two results are not independent runtimes.
        - AutoGen is archived upstream and is included only for historical learning.
        """
    )
    st.markdown(
        "Sources and the complete implementation are available in the "
        "[GitHub repository](https://github.com/Pavan0704/agent-frameworks-comparison)."
    )
