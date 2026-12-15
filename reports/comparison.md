# Comparison report

## Status

The native adapter smoke paths use LangGraph, Deep Agents, CrewAI, and AutoGen orchestration APIs with a shared deterministic workflow. Deep Agents receives a local fake chat model and all filesystem, shell, and subagent tools are excluded. AutoGen uses a two-agent custom team without a model client. No remote model calls are made.

## Measured results

Run: 20 fixed questions, one repeat per framework, Python 3.11.13, pinned dependencies in `uv.lock`, Windows. No model or network calls were made.

| Framework | Version | Runs | Mean elapsed (s) | SD (s) | Completion | Exact quote match | Citation presence proxy |
|---|---:|---:|---:|---:|---:|---:|---:|
| LangGraph | 1.3.2 | 20 | 0.0683 | 0.2957 | 100% | 100% | 100% |
| Deep Agents | 0.7.48 | 20 | 0.0430 | 0.0959 | 100% | 100% | 100% |
| CrewAI | 1.15.51 | 20 | 0.2803 | 1.1647 | 100% | 100% | 100% |
| AutoGen AgentChat | 0.7.5 | 20 | 0.0160 | 0.0477 | 100% | 100% | 100% |

Input/output tokens and estimated cost are unavailable because the workflow makes no model calls. An AI-assisted rubric audit of the 20 unique deterministic answers is recorded in [rubric-review.csv](rubric-review.csv), with method and limitations in [rubric-review.md](rubric-review.md). The same outputs are repeated for each adapter, so the scores are repeated rather than independent framework evaluations. This audit is not an independent human review. The exact quote match metric checks only that cited text occurs in the named file. It does not by itself evaluate whether the quote supports the claim. The citation presence figure is a simple proxy, not claim-level coverage.

The recorded elapsed time includes the framework adapter call and deterministic workflow. The first call can include import and initialization cost, which contributes to the high variation. These are descriptive local measurements from one run, not a significance test or a general performance ranking.

The raw records are in [framework-native-offline-final-2026-12-12.jsonl](../results/framework-native-offline-final-2026-12-12.jsonl). The summary table is [framework-summary.csv](framework-summary.csv), the chart is in `figures/elapsed-by-framework.png`.

## Interpretation and limitations

This compares a narrow offline orchestration path, not model accuracy or production readiness. The shared lexical selector can miss evidence or return incomplete answers; manual review is still needed. Deep Agents shares LangGraph infrastructure, so the pair is not an independent systems comparison. AutoGen is archived and unsupported; treat it as a historical learning target only. Model outputs can be wrong even when they cite sources.

