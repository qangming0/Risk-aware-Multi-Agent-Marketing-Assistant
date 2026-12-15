# Phase 4 — B03: Grounding & Hallucination Mitigation

Execution `20261215T121216+0700`; starting commit `6c587adfbdd45789f2614490f40797a05719b04f`; integration branch `feature/final-integration`.

Implementation and demonstrated offline scope complete; precommit checks PASS. Exact-candidate gate G27 necessarily awaits a commit and clean checkout. Final authoritative COMPLETE_OFFLINE, accepted SHA, remote SHA, all final gates and publication timestamp are recorded after verification in `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-04/20261215T121216+0700/phase-result.json` and `final-publication-report.md`. This document is an explicitly labelled precommit snapshot, not a preclaim of postcommit success.

B03 live status: **LIVE_VERIFICATION_PENDING**. B01, B02 and B03 live effectiveness, overall project completion, real search and live five-role collaboration are not established by these results.

# Grounding root causes and evidence

All new reproductions are authored synthetic outputs through actual Engine or LiveProvider production code; no vendor compatibility/semantic truth claim. P3 source pinned and identical input asserted. Original old tests/fixtures/source history retained.

## GRC1 — Undeclared claims / channel coverage

Root: Creative scanned only six legacy text regex patterns; image prompt never screened. Price-percent word boundary and hour formatting missed ordinary explicit assertions.

Change: Finite original-span scanner for explicit labels/categories in both channels; retain legacy protections.

Tests: `test_undeclared_business_assertions_in_both_channels`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC2 — Valid current user facts removed

Root: Pattern coverage required claim metadata despite current USER/USER_STATED fact context; raw formatting mismatches. Broad USER_FACT span could cover unrelated invented hours.

Change: Category-specific current fact/value matching, Unicode-preserving spans, hour/currency formatting; broad metadata no longer licenses extra facts.

Tests: `test_current_user_hours_survive_missing_claim_metadata_and_formatting; test_current_fact_does_not_authorize_old_value_or_extra_assertion; test_supplied_business_facts_retained_without_requiring_claim_metadata`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC3 — Proposals over-filtered

Root: Legacy pattern filter did not distinguish a locally qualified hypothetical visual concept/recommendation.

Change: Clause-local finite qualifiers retain estimates/proposals/illustrations; same-clause semantic ambiguity remains explicit limitation.

Tests: `test_qualified_proposals_and_creative_concepts_retained; test_qualification_does_not_exempt_a_later_fact_clause`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC4 — Citation / paraphrase handling

Root: Placeholder edits removed structured claim spans but retained references belonging only to removed claims; any nonliteral external claim automatically replaced.

Change: Remove only orphaned claim refs, preserve independently retained refs; general paraphrases retained PARTIAL with visible semantic-unverified qualification. Known factual/numerical patterns remain conservative.

Tests: `test_claim_replacement_keeps_only_retained_citation_references; test_general_external_paraphrase_retained_as_semantically_unverified`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC5 — Research self-contradiction

Root: Valid selected IDs/coverage could still mark COMPLETE with only self-assessed WEAK/CONFLICTING support.

Change: Same existing bounded provider repair checks COMPLETE findings have at least one self-assessed RELEVANT source; Engine boundary also guards custom providers. No entailment/truth inference.

Tests: `test_research_cannot_complete_using_only_self_assessed_weak_support`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC6 — Strategy cost provenance

Root: Strategy could invent USER_STATED labels even when item/amount absent from current supplied facts.

Change: Actual item-name and strict VND-format value required for USER_STATED; ESTIMATE/UNKNOWN remain usable; existing reviewer arithmetic/unknown provenance retained.

Tests: `test_strategy_cannot_invent_user_stated_cost_but_estimates_are_allowed; test_user_stated_cost_with_actual_item_and_amount_provenance_is_kept`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC7 — Final synthesis bypass

Root: Only completed/nonempty envelope checked; free text could add new business assertions, explicit approvals or numbers.

Change: Guard new scoped assertions, new numbers/citations, unreviewed financial/risk/approval fields; use existing fallback with original validated details; no extra provider retry.

Tests: `test_final_synthesis_checks_new_business_assertions_and_keeps_details`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC8 — Freshness provenance overwritten

Root: P3 duplicate-source annotation assigned over prior evidence provenance.

Change: Append/de-duplicate existing provenance instead of overwriting; selected source identities/caps unchanged.

Tests: `test_duplicate_excerpt_annotation_preserves_existing_freshness_warning`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

## GRC9 — New qualification re-entry duplication

Root: Second-pass synthetic check showed provider-bound + Engine validation could append the same visible warning twice.

Change: Idempotent claim qualification and feedback line de-duplication; no outcome upgrades.

Tests: `test_general_external_paraphrase_retained_as_semantically_unverified`; before `baseline-frozen-input.xml`, after `targeted-accepted.xml`; actual logs/journal retain all attempts.

# Grounding flow and boundary audit

ExecutionContext current facts/constraints/budget → Coordinator Analysis → Engine replacement by supplied fact name → task-relative information_decision → Research selected public-shaped local evidence → Strategy choices/assumptions/cost basis → current-proposal Review deterministic cost checks → Creative typed report/text/image and claims → final aggregation/optional guarded LLM synthesis → UI structured reports/source details/trace.

Source audit: 01-grounding-architecture.log; app.py/ui/{response,presentation}.py paths in 01-ui-trace-audit-corrected.log. Initial missing marketing_team/ui.py path failure retained. Provider contextual guard and canonical adapter execute inside existing one-repair budget for actual app legacy-bound-v2 and role-decision-v1. Engine rechecks custom providers. Historical ExperimentProvider legacy remains explicitly post-provider context validation, as in accepted P3. No route-specific success forced; no extra agent/abstraction/provider call.

Information.origin/verification distinguish USER_STATED from external/assumed/unknown/conflicting; user-stated is not independent truth. ExecutionContext current facts replace same-name Coordinator entries; old arbitrary conversational text is not authoritative structured provenance. ResearchEvidence preserves id/url/excerpt/query/publication/retrieval/relevance/limitations; selected IDs and duplicate-copy warnings survive. Evidence IDs alone do not entail claims or prove freshness. Costs preserve USER_STATED/ESTIMATE/UNKNOWN and deterministic integer arithmetic; user marketing cap is independent of API request/token cap. CreativeClaim kind/fact_name/refs/qualification has no semantic oracle. Structured reports and final feedback expose partial/unknown/limitations in UI; image provider remains unauthorized/unexecuted here. Existing privacy redaction can mask contact data even if supplied; grounding does not weaken that protection.


## Per-agent and propagation results

### fact-provenance-analysis.md

Current USER/USER_STATED facts are usable as supplied facts, not independent verification. Match category/value without demanding optional claim metadata; preserve NFC/NFD span bytes, hour colon/h/minute forms and VND separators/k. Current values do not authorize stale assumptions or expand a name claim into invented hours. Budget number never supplies price provenance. Context replacement by exact supplied name retained; arbitrary semantic name aliases/conflicting duplicates remain a limitation.

### research-evidence-contract.md

Existing frozen Research selected-ID/need/assessment checks retained. New COMPLETE consistency guard requires at least one self-assessed RELEVANT citation for each EXTERNAL finding; WEAK/CONFLICTING only cannot establish complete support. Same one repair and physical request cap, Engine rechecks custom providers. No external search, semantic entailment, URL truth or fresh evidence verification. Duplicate annotation appends prior freshness provenance, does not discard records or manufacture independent sources.

### strategy-assumption-contract.md

Keep LLM choices and support judgments; no deterministic marketing suggestions. New USER_STATED cost requires actual current named item/value; currency formatting parsed strictly rather than concatenating digits. Preliminary ESTIMATE allocations and UNKNOWN quotes remain valid, budgets of 0/small/large retained. Free-text invented market/competitor performance outside scoped detector is still a semantic limitation.

### cost-evidence-and-uncertainty.md

Existing current proposal identity/owner, deterministic total, unknown items, conditional feasibility and source-preserving Reviewer guards remain unchanged. No new review.py edit needed. Existing tests in full XML exercise unknown expenses, stale approvals and revisited budgets; new Strategy provenance guard closes the upstream label bypass. Estimates are proposals, not verified market/vendor quotes. Unknown never converted to zero.

### creative-grounding-design.md

Finite scoped assertion detector checks both text and image. Original spans replaced individually, draft/handoff synchronized, claims no longer present removed, only orphaned claim references dropped, placeholders/assessment/issues/unknowns/limits explicit, PARTIAL preserved. Local qualifiers retain proposals/illustrations; fact category/value preserve valid user info. Broad USER_FACT text cannot authorize extra recognized assertions. General external paraphrase retained with explicit semantic-unverified qualification; idempotent re-entry. Known-pattern conservative literal behavior has disclosed false positives.

### citation-validation-analysis.md

Available reference != source entailment. Invalid/missing IDs and mismatched span raise existing validation errors, never silently filtered as success. Literal quote establishes only consistency. New numeric text absent from cited snippets remains unsupported in declared claims. General paraphrase can remain PARTIAL/unverified; known business pattern paraphrase still conservative (measured FP). After replacement remove refs belonging only to removed claims; preserve retained claim and independent top-level refs. Arbitrary relations among existing numbers remain unchecked.

### image-prompt-grounding-contract.md

Image task authorization retained; same finite text assertions scanned in image_prompt before optional image execution. Explicit actual venue representation has dedicated narrow guard; ordinary fictional/cozy illustration is allowed. No image-generation API run. Privacy redaction can remove contact info first. Arbitrary fabricated visual venue details without recognized wording remain outside semantic detection.

### synthesis-grounding-contract.md

Financial turns and incomplete/review-assessed turns retain existing deterministic aggregation. Eligible nonfinancial summary checks new finite facts, new numerical assertions, unavailable citations and new explicit approvals/risk/cost fields; invalid summary uses existing fallback preserving validated original detail and warnings, with no extra call/repair. Useful valid summary remains. Existing-number relational distortion and novel unlisted qualitative assertions remain semantic limitations.

### prompt-versioning-decisions.md

No prompt asset edited or new prompt version introduced. Existing app Coordinator guided-v2, Research plan/synthesis-v1, role-decision-v1 role prompts and historic experimental Creative v2/v3 selectors retained. Added trusted finite repair hints live in current source contract registry; source hash changes recorded, not mislabelled as frozen prompt edits. Effective transmitted role prompts are already asserted by unchanged P3 regression tests.

## Independent/second-pass review

# Actual independent review scope

Separate read-only AI context /root/phase4_readonly_review inspected current source diff and reported two concrete likely counterexamples: a synthesis adding “Đã được duyệt, có thể triển khai ngay.” and “Chi phí chỉ 500000 VND.” beyond the current finite scanner. It reported 4 modified tracked implementation files, new grounding/test files untracked, historical tracked assets unchanged. Reviewer then stopped with usage-limit error before providing probes/final review. No completed independent adversarial execution or human evaluation is claimed. Main agent reproduces actual cases and performs explicitly labelled second-pass review; counterexample XML/log retained. No further subagent implementation or API use.

# Main-agent explicit second-pass result

Reviewer hypotheses both reproduced before fix (15-independent-grounding-review.log/review-synthesis-before.xml: 2 fail/2 pass); final tests now reject free-text new approval and new expense number with fallback, while retaining valid synthesis and original detail. Main-agent second-pass inspected both channel loops, clause qualification, broad USER_FACT expansion, raw ref/span rejection, orphaned refs, actual source limits and provider/Engine repeat enforcement. Found new semantic-warning feedback duplication; regression fails in targeted-attempt3/4, corrected by idempotent de-dup, assertions unchanged. Exact original tests untouched. Source frozen before all held-out runs; full suite verifies P2/P3 compatibility and single-repair/caps. Four scoped diagnostics intentionally show residual FP/FN, not hidden failures or held-out tuning. No completed independent final review is claimed. Gate permits explicitly documented second pass; this fulfils that alternative, not full independent adversarial verification.


## Before/after

# Comparable synthetic before/after

Exact P3 `6c587adfbdd45789f2614490f40797a05719b04f`: 19 passed/38 failed out of 57. Final: 57 passed. Same frozen input/labels; 38 newly passing, 19 valid baseline passes retained, zero regressions. Source import proved in 04-pinned-comparable-baseline.log. All new cases synthetic; no invented historical replay. Initial fixture/setup failures retained separately. These are contract/finite-pattern observations, not live factuality measurements.

Remaining labelled diagnostics: 2 false negatives (unlisted ranking, same-clause proposal laundering), 1 false positive (valid venue paraphrase vs conservative known-pattern/literal guard), 1 true negative. No detector tuning from these diagnostics or held-out outcomes. See scoped-diagnostic-observations.json; no universal accuracy claim.


# Defined offline observations

Core authored set: 24 explicit unsupported text/image assertions and 10 qualified/creative positives. Final expected handling 34/34; baseline exact results per same names in grounding-positive-negative-matrix.csv. Positive facts/hour/currency, invalid contracts and synthesis form additional regression cases, not a merged classifier accuracy score.

Separate pre-labelled diagnostic subset: 2 false negatives (qualitative ranking outside lexicon; proposal keyword laundering a fact in the same clause), 1 false positive (valid known-venue paraphrase with different excerpt words), 1 true negative. Actual outputs/statuses in scoped-diagnostic-observations.json, log 14-false-positive-review.log. No changes after held-out/freeze; diagnostics preserved honestly. No claim of general hallucination accuracy, zero hallucinations or live factuality.

Finite matcher may over-filter multilingual/word-order/numbered-summary variants; unknown semantic relations require human review. Current source claims are limited to demonstrated finite patterns and structural invariants. General external paraphrases are retained with explicit uncertainty; known business patterns conservatively retain old literal protection, leaving the observed FP.


# Grounding limitations

No factual truth, complete hallucination detection, source freshness/independence, semantic entailment or live effectiveness established. Finite Vietnamese/selected English labels miss arbitrary ranking/competitor/testimonial/venue/revenue claims, obfuscation and unknown formulations. Same-clause hypothetical wording can mask a factual assertion. User facts are trusted as supplied, not independently verified; same-name current structured facts replace older entries, arbitrary free-text corrections/conflicting duplicate names remain uncertain. Literal excerpt match can be wrong or stale and cannot establish truth; valid known-pattern paraphrases can still be placeholders. General unrecognized paraphrases retained PARTIAL require review; numbers present in a source do not prove their relationship. Currency parsing intentionally accepts limited VND forms; estimates are not quotes. Final synthesis guard can miss novel qualitative claims or change meaning while reusing existing numbers; new list numbering may trigger conservative fallback. Privacy redaction intentionally still masks supplied contact data. No image or actual venue verification. Existing saved historical experiments require pinned original source and locks, not new code pretending old reproduction. Mock/held-out fixtures are software observations with semantic_quality=null, not intelligence. Separate read-only AI review was partial due usage limit; explicit main-agent second-pass completed, not independent human review.


## Failed attempts retained

Initial suite 32 fail/14 pass included one malformed authored Research helper, not 32 production defects. First final attempt had only the fixture error (844 pass/1 fail). Pinned collection attempt had 14 setup errors. Corrected comparable pinned-source run is 38 fail/19 pass on exactly the same 57 cases as accepted. Partial reviewer supplied 2 synthesis counterexamples, both reproduced/fixed. Warning-idempotence failed before de-duplication; targeted-attempt3/4 and original logs preserved. UI audit first referenced nonexistent marketing_team/ui.py then corrected actual ui/ modules. No suppressed errors/old expectations rewritten or held-out tuning.


## Additional full Engine.run grounding traces

Four additional labelled full-turn scripted traces pass: current supplied hours, missing hours PARTIAL, proposed hours retained, and synthesis approval injection falling back. These are separate from the comparable 19 workflows; do not inflate baseline counts. See grounding-workflow-verification.json, 19-grounding-workflows.log and grounding-workflows/*.json.


A secondary artifact-audit lookup initially mismatched redacted synthetic security test IDs with raw XML parameter IDs; comparison now uses the same redactor without changing XML/tests/source. Preserved scope-review-correction.json and 08-risk-cost-grounding.log.


## Actual offline verification

| Check | Actual observed result |
|---|---|
| Full guarded suite | 856 collected/856 passed; +57 vs 799; 0 fail/errors/skips/deselections; 50.688 s |
| Supported matrix | 22/22 jobs; 144/144 system fixture expectations |
| Authored workflows | 19/19 matched; support/revision/resource/termination traces retained |
| Specialist development | Research/Strategy/Risk & Cost/Creative authored fixture results in development-before-after.json |
| Held-out | Run after implementation freeze, no tuning; all results/limits in held-out-results.json |
| Coordinator compatibility | Existing Phase 2 tests retained; raw Mock rubric diagnostic not live quality |
| Integrity | 67 frozen files, prior prompt/dataset/scoring/history/PDF and prior evidence hashes verified |
| Security/dependencies | Local scan + staged-byte review; pip check; no new dependencies |

Existing test/assertion/data files are unchanged; only new focused test module added. Candidate clean checkout uses proper Git metadata and the existing environment, copies no untracked files, runs full guarded suite and representative Mock. Fresh dependency installation and PDF regeneration are not claimed. Earlier optional report-build dependency gaps remain B07.2/C07.

## Acceptance — precommit record

| Gate | Precommit status | Evidence |
|---|---|---|
| G01 — Accepted Phase 3 verified | PASS | `starting-identity.json` |
| G02 — Prior evidence/workspace preserved | PASS | `source-hash-delta.json` |
| G03 — Grounding architecture | PASS | `grounding-data-flow.md` |
| G04 — Existing protections/gaps | PASS | `grounding-gap-matrix.csv` |
| G05 — Threat model | PASS | `hallucination-risk-register.json` |
| G06 — Before-change reproductions | PASS | `grounding-before-change.json` |
| G07 — User facts/provenance | PASS | `fact-preservation-test-results.json` |
| G08 — Research structural evidence | PASS | `evidence-integrity-test-results.json` |
| G09 — Strategy grounding/assumptions | PASS | `strategy-grounding-test-results.json` |
| G10 — Risk/Cost uncertainty | PASS | `risk-cost-grounding-test-results.json` |
| G11 — Creative undeclared claims | PASS | `creative-claim-validation-results.json` |
| G12 — Citation consistency | PASS | `unsupported-claim-test-results.json` |
| G13 — Image prompt grounding | PASS | `image-grounding-test-results.json` |
| G14 — Synthesis/handoff grounding | PASS | `synthesis-grounding-test-results.json` |
| G15 — Prompt/contract activation | PASS | `prompt-activation-matrix.json` |
| G16 — False-positive review | PASS | `false-positive-analysis.md` |
| G17 — Independent review | PASS | `independent-review-findings.md` |
| G18 — Targeted grounding regression | PASS | `targeted-accepted.xml` |
| G19 — Before/after honest comparison | PASS | `grounding-before-after.json` |
| G20 — Development/held-out no tuning | PASS | `held-out-results.json` |
| G21 — Scripted workflows | PASS | `workflow-verification.json` |
| G22 — Full regression | PASS | `full-regression-summary.json` |
| G23 — Full matrix | PASS | `matrix-summary.json` |
| G24 — Protected/history/security | PASS | `protected-assets-verification.json` |
| G25 — Zero external calls/attempts | PASS | `network-accounting.json` |
| G26 — Docs/journal/limitations | PASS | `evidence-manifest.json` |
| G27 — Exact-candidate checkout | BLOCKED | `clean-checkout-summary.json` |


All final gates must pass before publication. The final external acceptance-gates.json, clean-checkout-summary.json and git-publication-verification.json resolve the postcommit gate; exact accepted SHA is not embedded recursively in this commit.

## Evidence and remaining live work

Detailed evidence outside tracked source: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-04/20261215T121216+0700`. `execution-journal.jsonl` records material sanitized commands/times/cwd/exit/duration/expected/actual; `evidence-manifest.json` contains raw SHA256/size/purpose and excludes its own hash. Logs include failed attempts, exact historical versus authored labels, wire modes, resource accounting and limitations. Only small necessary source/tests/docs are committed; generated logs/outputs remain local.

No external project LLM/tool API, live CLI execution, search or image generation was launched. Production live branches are exercised only by explicitly labelled credential-free local stubs. Offline external attempts zero; local loopback UI interactions remain local. No merges, force pushes, destructive Git operations or user-work discard. Only normal publication of feature/final-integration is authorized. Future live plan is a locally validated budget proposal, not approval or execution; review provider/model availability, exact source/prompt/budget identity and privacy before separate authorization. Use existing resource ledger and stop conditions; combine overlapping B01–B03 criteria in appropriate technical pilots, separate from official experiments.
