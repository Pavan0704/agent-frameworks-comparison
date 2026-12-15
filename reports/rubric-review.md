# Rubric review of the saved offline run

## Result

The saved run contains 20 unique questions repeated through four framework adapters. A rubric-based review of each unique answer found all 20 answers correct and complete for the expected criteria, with direct supporting citations and no unsupported factual claims. The 20-question review scores are copied to the four adapter rows in [rubric-review.csv](rubric-review.csv), because the adapters return the same answer and citation set for each question.

| Measure | Score |
|---|---:|
| Answer correctness | 20/20 (100%) |
| Citation precision | 20/20 (100%) |
| Citation coverage | 20/20 (100%) |
| Unsupported-claim rate | 0/20 (0%) |
| Completion | 20/20 (100%) |

## Method and limits

This is an AI-assisted review against the expected criteria in `data/answer_key.csv` and the rubric in [scoring-rubric.md](scoring-rubric.md). It checks whether each answer addresses the question, whether its quoted passages support the answer, and whether the structured result is present. It is not an independent human review. Scores must not be described as human-verified or as four independent evaluations: each adapter wraps the same deterministic answer workflow, and the repeated rows are identical by design.

The dataset is small and fictional. These scores describe this fixed run only; they do not establish general answer quality, semantic citation performance on other corpora, or production readiness. An independent reviewer can still check the answers using the blank template [human-review.csv](human-review.csv).

