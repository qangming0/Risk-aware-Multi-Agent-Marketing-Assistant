# Role-Decision-V1 — migration specification

Status: experimental opt-in; legacy remains the default. This specification is
written before implementation. No live execution is authorized by this document.

## Ownership and mapping

LLM-authoritative: options, selection, rationale, sufficiency, confidence, issues,
refinement, handoff/draft, claims/citations, risks/material_risk, assumptions,
unknowns, limitations, review verdict, correction and target, new cost items with
their original basis. No adapter selects, upgrades evidence, prices an unknown,
infers support from confidence, or resolves contradictory intent.

Strategy intents: DELIVER, PARTIAL, ASK_USER, RESEARCH_SUPPORT, REASSESS.
Creative intents: DELIVER, PARTIAL, ASK_USER, SUPPORT, REASSESS.
DELIVER -> COMPLETED; PARTIAL -> PARTIAL; ASK_USER -> NEED_INFORMATION;
support and REASSESS -> NEED_SUPPORT. Questions/reasons must be meaningful.
Concrete support and reassessment are mutually exclusive. Strategy research support
must explicitly target research, identify required information and include the
objective and reason. The same payload supplies StrategyReport.support and
AgentResult.support_requests. requested_boxes is always [] in this interface.

Risk has one verdict. REVISION_REQUIRED -> NEED_REVISION and requires the existing
RevisionRequest. INSUFFICIENT_INFORMATION requires an explicit incomplete action
(PARTIAL, ASK_USER, SUPPORT or REASSESS). Other verdicts describe a completed
review, not approval of campaign execution. Root assessment is an exact copy of
the verdict; revision_target and feedback copy the revision target/correction.
Other roles have no independent review verdict: root assessment is null.
Never guess or replace a revision owner. Validate against the runtime-bound
proposal owners and existing issue ownership checks.

StrategyReport.support, root costs/citations/assumptions and routing are constructed
from the selected option, report and explicit support; null selection + SUFFICIENT
is rejected. Creative draft is generated once, then copied exactly to text and
image_prompt. Creative root citations are the ordered union of declared claim
citations. Unauthorized images are rejected, never removed.

proposal_id/strategy_id/review_id come from the trusted invocation payload. Risk
also receives a private invocation state snapshot, not serialized to the provider.
The existing Engine cost_items/financial_assessment calculate ReviewReport.costs
on a copy of that state with the explicitly declared reviewer cost items overlaid.
New cost provenance is retained; USER_STATED additions must match supplied user
costs. Unknown costs remain null/UNKNOWN. Existing contextual validators remain
authoritative, including reference integrity, financial overrides and review gates.

Adapter output is a complete canonical AgentResult and is validated again. Mapping
failures are observable; no legacy normalization or fallback is permitted.

## Integration and behavior

Version: role-decision-v1; adapter version: role-decision-v1.1. Three role prompts
are separate assets; frozen legacy prompts/candidates remain unchanged. Coordinator,
Research, direct response, synthesis and SingleDecision remain on their existing
contracts. Static/Agentic share the new specialist boundary and retain their policies.
Repair validates the actual decision schema, at most one physical repair, under
the existing quota reservation. Contextual failures remain Engine failures, with
no independent adapter retry.

Raw public decision content, wire schema/prompt hashes, adapter version and mapped
canonical output are recorded; no private reasoning streams. Identity pins the
interface and source assets. Legacy mode does not change prompt or wire construction.

Observable consequence: Strategy assessment=null no longer suppresses the existing
conditional synthesis branch. Do not change finalization to hide this: measure and
budget the extra call. COMPLETED remains a draft/review result; unresolved costs,
dependency failures and safety gates can still produce PARTIAL.

## Acceptance and experiment boundaries

Preserve all original tests, prompts, datasets, artifacts and ledger. Historical
invalid AgentResults remain invalid; synthetic semantic projections are labelled
as such and never counted as new model responses. Declared-claim checks do not
detect all unsupported business assertions; manual review remains mandatory.

Offline acceptance covers normal delivery, support, revision, questions,
reassessment, context, negative intent combinations, grounding limits, unknown
costs, quotas, dependencies and legacy behavior. Only SYS02/SYS09 development
fixtures are used for this migration. No held-out tuning. Live readiness also
requires bounded call-graph feasibility and manual grounding review, not test count.

Provisional campaign allocation is unchanged: pilots 12, SYS02 comparison 12,
SYS09 comparison 24, SYS09 cross-feedback ablation 8, demo 4, reserve 16 = 76.
If a full legitimate revision graph exceeds six attempts, report it and propose
an explicit reallocation; do not disable required work or silently expand budgets.
