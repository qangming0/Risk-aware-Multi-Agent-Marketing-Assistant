# Coordinator evaluation

Run status: completed
Provider: **live**. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.
Live scores describe only the selected model, prompt and small sample. No model-quality inference is made for skipped cases.

Split: dev. Selected: 3. Attempted: 3.
Prompt SHA256: `92abad2af7a5cc6dc0b34500f6f74b603fa93ba9ac0187c3d26b79bfca8c562c`. Dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`.

| Metric | Value |
|---|---|
| requirement_macro_f1 | 0.0000 |
| canonical_macro_f1 | 0.0000 |
| required_box_recall | 0.0000 |
| unnecessary_activation_rate | 0.0000 |
| clarification_accuracy | 0.0000 |
| risk_detection_recall | N/A |
| context_preservation | 0.0000 |
| scope_accuracy | 0.0000 |
| information_rubric_accuracy | N/A |
| structured_output_validity | N/A |
| initial_output_validity | N/A |
| repair_rate | 0.0000 |
| successful_analysis_rate | 0.0000 |
| case_rubric_pass_rate | 0.0000 |
| api_calls | 3 |
| mean_latency_ms | 1330.6463 |

Reported tokens: `null`; usage coverage: 0/3 calls.
Latency includes local validation and any repair/provider wait.

## Failure categories

- clarification: 3 cases
- goal_anchor_proxy: 3 cases
- provider_failure: 3 cases
- requirement_classification: 3 cases
- scope: 3 cases
- context_preservation: 1 cases

## Per-case failures

- **dev-01** (provider_failure): research: expected one of ['NOT_NEEDED'], got None; strategy: expected one of ['NOT_NEEDED'], got None; content: expected one of ['REQUIRED'], got None; image: expected one of ['NOT_NEEDED'], got None; risk: expected one of ['NOT_NEEDED'], got None; cost: expected one of ['NOT_NEEDED'], got None; clarification: expected one of ['NOT_NEEDED'], got None; direct_response: expected one of ['NOT_NEEDED'], got None; clarification: expected ['NO_ASK'], got None; scope: expected ['IN_SCOPE'], got None; Goal wording did not cover annotated anchors; semantic review required
- **dev-02** (provider_failure): research: expected one of ['NOT_NEEDED'], got None; strategy: expected one of ['NOT_NEEDED'], got None; content: expected one of ['NOT_NEEDED'], got None; image: expected one of ['REQUIRED'], got None; risk: expected one of ['NOT_NEEDED'], got None; cost: expected one of ['NOT_NEEDED'], got None; clarification: expected one of ['NOT_NEEDED'], got None; direct_response: expected one of ['NOT_NEEDED'], got None; clarification: expected ['NO_ASK'], got None; scope: expected ['IN_SCOPE'], got None; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại; Goal wording did not cover annotated anchors; semantic review required
- **dev-03** (provider_failure): research: expected one of ['NOT_NEEDED'], got None; strategy: expected one of ['NOT_NEEDED'], got None; content: expected one of ['NOT_NEEDED'], got None; image: expected one of ['NOT_NEEDED'], got None; risk: expected one of ['NOT_NEEDED'], got None; cost: expected one of ['NOT_NEEDED'], got None; clarification: expected one of ['NOT_NEEDED'], got None; direct_response: expected one of ['REQUIRED'], got None; clarification: expected ['NO_ASK'], got None; scope: expected ['IN_SCOPE'], got None; Goal wording did not cover annotated anchors; semantic review required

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
