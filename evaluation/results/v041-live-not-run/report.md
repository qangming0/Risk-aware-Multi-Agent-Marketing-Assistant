# Coordinator evaluation

Run status: not_run_missing_credentials
Provider: **live**. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.
Live scores describe only the selected model, prompt and small sample. No model-quality inference is made for skipped cases.

Split: dev. Selected: 3. Attempted: 0.
Prompt SHA256: `3882659ef870c8d8f3771b5d1ece6f57e1f58e86f83c738ac07424475b66e936`. Dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`.

| Metric | Value |
|---|---|
| requirement_macro_f1 | N/A |
| canonical_macro_f1 | N/A |
| required_box_recall | N/A |
| unnecessary_activation_rate | N/A |
| clarification_accuracy | N/A |
| risk_detection_recall | N/A |
| context_preservation | N/A |
| scope_accuracy | N/A |
| information_rubric_accuracy | N/A |
| structured_output_validity | N/A |
| initial_output_validity | N/A |
| repair_rate | N/A |
| successful_analysis_rate | N/A |
| case_rubric_pass_rate | N/A |
| api_calls | 0 |
| mean_latency_ms | N/A |

Reported tokens: `null`; usage coverage: 0/0 calls.
Latency includes local validation and any repair/provider wait.

## Failure categories


## Per-case failures

- **dev-01**: not_run_missing_credentials; not scored.
- **dev-02**: not_run_missing_credentials; not scored.
- **dev-03**: not_run_missing_credentials; not scored.

## Scoring and limits

- Primary macro F1 accepts any annotated label. For a valid alternative, the scored truth is that prediction; otherwise it is the first (canonical) label. Canonical F1 is also reported. Classes without actual/predicted support are excluded from the macro average.
- Required recall includes only boxes whose sole acceptable label is REQUIRED. Alternative paths have separate per-case checks.
- Unnecessary activation means REQUIRED/RECOMMENDED predicted where neither is allowed, divided by annotated negative box opportunities. These are classification labels, not executed agent calls.
- Invalid attempted analyses contribute missing predictions to classification/clarification/context scores; skipped budget/no-key cases are excluded. Successful-analysis rate includes provider failures; structured-output validity excludes failures with no model output. Initial validity and repair rate are live-only.
- Clarification uses blocking questions/requirements and task-relevant information metadata. Risk recall counts a material-risk flag or an active Risk box.
- Context, information and goal checks use explicit fields and annotated aliases. They are lexical/structured proxies, not proof of semantic correctness. Assumption policy and open-ended reasoning still require human review.
- Context fixtures are authored inputs, not model-generated rollouts. Token totals include only observed provider usage, including repair calls. Missing usage stays null; partial usage is not a full cost estimate.

Labels are provisional human-authored rubrics, not an independently adjudicated benchmark. Held-out cases are frozen before prompt edits; developers who authored them are not blind to their contents.
No raw provider errors, API keys or unvalidated model outputs are stored. Validated analysis is retained for human review.
