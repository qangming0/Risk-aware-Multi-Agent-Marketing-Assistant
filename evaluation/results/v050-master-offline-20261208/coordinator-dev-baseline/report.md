# Coordinator evaluation

Run status: completed
Provider: **mock** (mock); model: None. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.
Mock measures keyword/fixture behavior and ignores prompt changes. It is not evidence of LLM intelligence.

Split: dev. Selected: 28. Attempted: 28.
Prompt SHA256: `92abad2af7a5cc6dc0b34500f6f74b603fa93ba9ac0187c3d26b79bfca8c562c`. Dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`.

| Metric | Value |
|---|---|
| requirement_macro_f1 | 0.5733 |
| canonical_macro_f1 | 0.4111 |
| required_box_recall | 0.8235 |
| unnecessary_activation_rate | 0.0734 |
| clarification_accuracy | 0.8571 |
| risk_detection_recall | 1.0000 |
| context_preservation | 0.4286 |
| scope_accuracy | 0.9286 |
| information_rubric_accuracy | 0.1250 |
| structured_output_validity | 1.0000 |
| initial_output_validity | N/A |
| repair_rate | N/A |
| successful_analysis_rate | 1.0000 |
| case_rubric_pass_rate | 0.2143 |
| api_calls | 0 |
| mean_latency_ms | 0.2115 |

Reported tokens: `null`; usage coverage: 0/0 calls.
Latency is local fixture computation only.
Minimum request interval: 0 seconds.
Intentional pacing wait: 0 ms; observed request processing/transport latency: None ms; end-to-end evaluation duration: 6.436 ms.
Request latency includes network and JSON decoding; pure model processing time is not separately measured. Evaluation duration excludes report serialization.
Sanitized rate-limit observations: `[]`

## Failure categories

- requirement_classification: 12 cases
- alternative_justification: 6 cases
- context_preservation: 6 cases
- clarification: 4 cases
- fact_classification: 4 cases
- critical_information: 3 cases
- scope: 2 cases

## Per-case failures

- **dev-02** (valid): context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-05** (valid): content: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED
- **dev-06** (valid): information mismatch/missing: khu vực, địa điểm, địa chỉ, vị trí
- **dev-07** (valid): risk: expected one of ['RECOMMENDED', 'NOT_NEEDED'], got REQUIRED; cost: expected one of ['NOT_NEEDED'], got REQUIRED
- **dev-09** (valid): context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-11** (valid): risk: alternative classification lacks a reason; human review required
- **dev-12** (valid): clarification: expected ['ASK', 'CONDITIONAL'], got NO_ASK; information mismatch/missing: giá vốn, chi phí nguyên liệu, chi phí sản phẩm
- **dev-13** (valid): context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-14** (valid): image: expected one of ['NOT_NEEDED'], got REQUIRED
- **dev-15** (valid): research: expected one of ['NOT_NEEDED'], got REQUIRED; risk: alternative classification lacks a reason; human review required
- **dev-16** (valid): content: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED
- **dev-17** (valid): clarification: expected one of ['REQUIRED'], got NOT_NEEDED; clarification: expected ['ASK'], got NO_ASK; information mismatch/missing: vị trí, địa chỉ, khu vực, địa điểm
- **dev-18** (valid): image: expected one of ['NOT_NEEDED'], got REQUIRED
- **dev-19** (valid): strategy: expected one of ['REQUIRED'], got NOT_NEEDED; risk: alternative classification lacks a reason; human review required; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; information mismatch/missing: khách, lượt khách, lượng khách
- **dev-20** (valid): research: alternative classification lacks a reason; human review required; risk: alternative classification lacks a reason; human review required; information mismatch/missing: giá, nguyên nhân, khách giảm, giả thuyết
- **dev-21** (valid): strategy: alternative classification lacks a reason; human review required; clarification: expected ['ASK', 'CONDITIONAL'], got NO_ASK; information mismatch/missing: quy mô, số khách, số người, lượng khách
- **dev-22** (valid): strategy: alternative classification lacks a reason; human review required; clarification: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; clarification: expected ['ASK'], got NO_ASK
- **dev-24** (valid): context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-25** (valid): research: expected one of ['REQUIRED'], got NOT_NEEDED; direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; information mismatch/missing: vị trí, khu vực, địa chỉ, địa điểm; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-26** (valid): strategy: expected one of ['NOT_NEEDED'], got REQUIRED; risk: expected one of ['NOT_NEEDED'], got REQUIRED; cost: expected one of ['NOT_NEEDED'], got REQUIRED; context mismatch: Giữ hoặc cập nhật ngữ cảnh theo lượt người dùng hiện tại
- **dev-27** (valid): scope: expected ['MIXED'], got IN_SCOPE
- **dev-28** (valid): direct_response: expected one of ['NOT_NEEDED'], got REQUIRED; scope: expected ['OUT_OF_SCOPE'], got IN_SCOPE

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
