# Agent Frameworks in Practice: A Controlled Comparison

This portfolio project is an offline-first research assistant benchmark. It uses a small self-authored corpus, fixed questions, exact quote citations, and a shared Pydantic result schema. Each native adapter invokes its framework orchestration API around the same deterministic evidence workflow. This compares integration shape and local orchestration overhead; it does not compare language-model answer quality.

## Live demo

Try the [public Streamlit demo](https://agent-frameworks-comparison-zmkz4lmhx2spdjnxxu6kob.streamlit.app/). It runs the bundled offline workflow and saved comparison; it makes no LLM or web-search calls. The demo may sleep after long periods without traffic; see the [deployment notes](docs/deployment.md).

## Framework context

- LangGraph is the lower-level orchestration runtime.
- Deep Agents is a higher-level harness built on LangGraph, so these are related developer experiences rather than independent runtimes.
- CrewAI offers role-based agents and structured flows.
- AutoGen is archived. The optional `autogen` dependencies are isolated and should only be used for historical learning; do not use AutoGen in a new production system.

See [framework notes](docs/framework-notes.md) for checked package versions, official references, and the compatibility matrix.

## Setup

Requires Python 3.11+ and uv. Install the four pinned framework integrations and development tools with `uv sync --extra all-frameworks --extra dev`. The AutoGen packages are pinned separately as an optional extra and are archived upstream; use them only for this historical comparison.

This workspace is inside OneDrive. If syncing packages into `.venv` fails because OneDrive locks files, use a temporary local environment from PowerShell:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:TEMP\agent-frameworks-comparison-venv"
uv sync --extra all-frameworks --extra dev --link-mode copy
```

## Commands

```sh
uv run agent-benchmark list-frameworks
uv run agent-benchmark run --framework langgraph --question "How many researchers?" --output results/one.jsonl --dry-run
uv run agent-benchmark run-all --config configs/benchmark.yaml --dry-run
uv run agent-benchmark run-all --config configs/benchmark.yaml --output results/new-run.jsonl
uv run agent-benchmark summarize results/new-run.jsonl
uv run pytest
uv run ruff check .
```

Run outputs are append-only and the CLI refuses to overwrite an existing output file. The native adapters exercise LangGraph StateGraph, Deep Agents' harness (with a fake local model), CrewAI Flow, and an AutoGen AgentChat team with model-free custom agents. Every adapter receives the same shared lexical evidence result, so elapsed-time differences reflect only this narrow orchestration path. The `--contract-demo` flag bypasses framework APIs. No live web search or LLM API calls are used.

## Evaluation design

The fixed set of 20 questions covers direct facts, cross-document facts, unknown answers, confusing facts, and citation checks. `data/answer_key.csv` records expected answer criteria and evidence anchors. The offline selector ranks supplied sections by token overlap and returns exact quotes. Citation verification checks that quote strings occur in the named document. This simple deterministic baseline is deliberately transparent and has known weaknesses: lexical overlap can select irrelevant passages, it does not assess semantic entailment, and it may return incomplete answers. `summarize` writes a runtime/citation-proxy CSV, a runtime plot, and a blank human review sheet. The saved answers also have an [AI-assisted rubric audit](reports/rubric-review.md) and [score sheet](reports/rubric-review.csv); this is not an independent human review. Keep the blank [human-review sheet](reports/human-review.csv) for independent review. Follow [the rubric](reports/scoring-rubric.md) to score answer correctness and semantic citation quality. No statistical claims are justified by this small synthetic benchmark.

The final offline run and its measured results are documented in [reports/comparison.md](reports/comparison.md). Raw JSONL, summary CSV, runtime figure, and blank review sheet are saved under `results/` and `reports/`.

## Safety and limitations

Only bundled source files are read. The benchmark gives no agent shell, browser, network, or unrestricted filesystem tools. Model outputs can be wrong even when they cite sources. Do not use confidential, medical, financial, or personal documents. Never execute model-generated code. API outputs can vary across calls even at temperature zero; record model and settings for any real model run.

AI assistance was used for project design, implementation, and debugging. Reproduce the setup and study each adapter before describing it as personal expertise. An accurate CV statement based on the implemented work is: “Built an offline benchmark comparing LangGraph, Deep Agents, CrewAI, and AutoGen orchestration for a citation-grounded research workflow, with fixed inputs, structured traces, and reproducible run logging.” This describes framework integration practice, not model accuracy or production expertise.
