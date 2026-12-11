# Coordinator evaluation

Run status: completed
Provider: **mock** (mock); model: None. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.
Mock measures keyword/fixture behavior and ignores prompt changes. It is not evidence of LLM intelligence.

Split: held_out. Selected: 12. Attempted: 12.
Prompt SHA256: `3882659ef870c8d8f3771b5d1ece6f57e1f58e86f83c738ac07424475b66e936`. Dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`.

| Metric | Value |
|---|---|
| requirement_macro_f1 | 0.7265 |
| canonical_macro_f1 | 0.3350 |
| required_box_recall | 0.5625 |
| unnecessary_activation_rate | 0.1216 |
| clarification_accuracy | 0.9167 |
| risk_detection_recall | 0.7500 |
| context_preservation | 0.5000 |
| scope_accuracy | 0.8333 |
| information_rubric_accuracy | 0.2000 |
| structured_output_validity | 1.0000 |
| initial_output_validity | N/A |
| repair_rate | N/A |
| successful_analysis_rate | 1.0000 |
| case_rubric_pass_rate | 0.0833 |
| api_calls | 0 |
| mean_latency_ms | 0.2412 |

Reported tokens: `null`; usage coverage: 0/0 calls.
Latency is local fixture computation only.
Minimum request interval: 0 seconds.
Intentional pacing wait: 0 ms; observed request processing/transport latency: None ms; end-to-end evaluation duration: 3.158 ms.
Request latency includes network and JSON decoding; pure model processing time is not separately measured. Evaluation duration excludes report serialization.
Sanitized rate-limit observations: `[]`

## Failure categories

- requirement_classification: 9 cases
- alternative_justification: 5 cases
- fact_classification: 3 cases
- context_preservation: 2 cases
- scope: 2 cases
- clarification: 1 cases
- risk_detection: 1 cases

## Per-case failures

- **held-29** (valid): research: expected one of ['NOT_NEEDED'], got REQUIRED; image: expected one of ['REQUIRED'], got NOT_NEEDED; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **held-30** (valid): information mismatch/missing: giá bán; information mismatch/missing: giá vốn
- **held-31** (valid): content: alternative classification lacks a reason; human review required; risk: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; risk: expected True, got False
- **held-32** (valid): research: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; information mismatch/missing: khu vực, địa điểm, vị trí, địa chỉ
- **held-33** (valid): research: expected one of ['REQUIRED'], got NOT_NEEDED; risk: alternative classification lacks a reason; human review required; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; information mismatch/missing: sinh viên, giá, giả thuyết, sở thích
- **held-34** (valid): research: expected one of ['NOT_NEEDED'], got REQUIRED; image: expected one of ['NOT_NEEDED'], got REQUIRED
- **held-35** (valid): strategy: expected one of ['REQUIRED'], got NOT_NEEDED; risk: alternative classification lacks a reason; human review required; cost: alternative classification lacks a reason; human review required; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **held-36** (valid): content: alternative classification lacks a reason; human review required; clarification: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; clarification: expected ['ASK'], got NO_ASK
- **held-37** (valid): risk: alternative classification lacks a reason; human review required; scope: expected ['MIXED'], got IN_SCOPE
- **held-38** (valid): direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; scope: expected ['OUT_OF_SCOPE'], got IN_SCOPE
- **held-39** (valid): strategy: expected one of ['REQUIRED'], got NOT_NEEDED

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
