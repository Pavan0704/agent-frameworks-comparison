# Human scoring rubric

Score each answer and citation set against `data/answer_key.csv`.

- **Answer correctness:** 1 = complete and accurate; 0.5 = partly right with no material falsehood; 0 = wrong, materially misleading, or confidently answers an unanswerable question.
- **Citation precision:** fraction of citations that directly support their associated factual claims. Mark a citation invalid if the quote is not exact or does not entail the claim.
- **Citation coverage:** fraction of factual claims requiring evidence that have at least one supporting citation.
- **Unsupported-claim rate:** unsupported factual claims divided by all factual claims. Use `0` when the answer makes no factual claims.
- **Completion:** 1 if a usable structured result was returned, 0 otherwise.

The automated exact-string check only verifies that a quote appears verbatim in its named document. It does not evaluate entailment. Complete `reports/human-review.csv` independently for each run. Reviewers should not treat an answer as correct merely because it has citations. Resolve disagreements with a written note; report missing reviews as missing rather than zero.
