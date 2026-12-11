# Coordinator evaluation

Run status: partial_provider_failure
Provider: **groq** (live); model: openai/gpt-oss-120b. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.
Live scores describe only the selected model, prompt and small sample. No model-quality inference is made for skipped cases.

Split: dev. Selected: 3. Attempted: 2.
Prompt SHA256: `92abad2af7a5cc6dc0b34500f6f74b603fa93ba9ac0187c3d26b79bfca8c562c`. Dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`.

| Metric | Value |
|---|---|
| requirement_macro_f1 | 0.3977 |
| canonical_macro_f1 | 0.3977 |
| required_box_recall | 0.5000 |
| unnecessary_activation_rate | 0.1429 |
| clarification_accuracy | 0.5000 |
| risk_detection_recall | N/A |
| context_preservation | 0.0000 |
| scope_accuracy | 0.5000 |
| information_rubric_accuracy | N/A |
| structured_output_validity | 0.5000 |
| initial_output_validity | 0.5000 |
| repair_rate | 0.5000 |
| successful_analysis_rate | 0.5000 |
| case_rubric_pass_rate | 0.0000 |
| api_calls | 3 |
| mean_latency_ms | 3727.6665 |

Reported tokens: `{"prompt_tokens": 4336, "completion_tokens": 1999, "total_tokens": 6335}`; usage coverage: 2/3 calls.
Latency includes local validation and any repair/provider wait.

## Failure categories

- requirement_classification: 2 cases
- clarification: 1 cases
- context_preservation: 1 cases
- goal_anchor_proxy: 1 cases
- scope: 1 cases
- structured_output: 1 cases

## Per-case failures

- **dev-01** (valid): research: expected one of ['NOT_NEEDED'], got RECOMMENDED; strategy: expected one of ['NOT_NEEDED'], got RECOMMENDED
- **dev-02** diagnostic: `{"category": "rate_limit", "http_status": 429, "retry_after_seconds": 1.0}`
- **dev-02** (invalid_output): research: expected one of ['NOT_NEEDED'], got None; strategy: expected one of ['NOT_NEEDED'], got None; content: expected one of ['NOT_NEEDED'], got None; image: expected one of ['REQUIRED'], got None; risk: expected one of ['NOT_NEEDED'], got None; cost: expected one of ['NOT_NEEDED'], got None; clarification: expected one of ['NOT_NEEDED'], got None; direct_response: expected one of ['NOT_NEEDED'], got None; clarification: expected ['NO_ASK'], got None; scope: expected ['IN_SCOPE'], got None; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại; Goal wording did not cover annotated anchors; semantic review required
- **dev-03** diagnostic: `{"category": "rate_limit", "http_status": 429, "retry_after_seconds": 1.0}`
- **dev-03**: skipped_provider; not scored.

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
