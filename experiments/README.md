# Experiments

The checked-in question set contains 20 fixed questions. Use `run-all --dry-run` to validate the plan. Native adapters invoke each framework with the shared deterministic workflow; no language model or network call is made. The resulting runtime comparison measures orchestration overhead only. Repeat count is configurable, although repeated deterministic calls do not estimate model variability. Human answer and entailment scoring remains a manual step using `reports/scoring-rubric.md` and the generated review sheet.
