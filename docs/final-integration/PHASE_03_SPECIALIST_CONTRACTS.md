# Phase 3 — B02: Specialist Contracts & Reliability

Execution `20261215T114204+0700`; starting commit `9c5142d227b61c8d7c5ebe0a99bb5247adde7e64`; integration branch `feature/final-integration`.

Implementation and demonstrated offline scope complete; precommit checks PASS. Exact-candidate gate G25 necessarily awaits a commit and clean checkout. Final authoritative COMPLETE_OFFLINE, accepted SHA, remote SHA, all final gates and publication timestamp are recorded after verification in `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-03/20261215T114204+0700/phase-result.json` and `final-publication-report.md`. This document is an explicitly labelled precommit snapshot, not a preclaim of postcommit success.

B02 live status: **LIVE_VERIFICATION_PENDING**. B01, B02 and B03 live effectiveness, overall project completion, real search and live five-role collaboration are not established by these results.

## Confirmed root causes and implementation

- App legacy validation closed its repair budget before contextual handoff checks. Engine now binds trusted state to current app LiveProvider legacy; role-decision-v1 retains its existing adapter/binding. Historical ExperimentProvider legacy is deliberately preserved as post-provider validation; it is not equivalent to modern legacy-bound-v2.
- Research synthesis references were checked only after structured() returned. Existing selected-plan/evidence checks now run inside the same initial+one repair and again at handoff. Frozen research.py was restored byte-for-byte after the guard blocked an attempted edit; no protected hash was replaced.
- Legacy review revision could name a role that did not own the current proposal. Reuse existing revision_owners, reject mismatch, never guess a replacement owner.
- Exact-copy excerpts from different URLs lacked corroboration limitations. Annotate copies only after valid selected records exist; retain source IDs and cap behavior, add provenance/report limitations. No semantic independence detector or source-truth claim.
- Optional image failure could create PARTIAL with unconditional ACCEPTABLE and lose valid text at validation. Engine-created partial handoff now keeps useful text and conditional approval only; image still failed.
- Independent reviewer found missing top-level reference validation within the repair boundary, premature dedup data loss, and wrong image task group in the authored test helper. All addressed; follow-up 39 focused tests pass, no substantial blocker reported.

Sources: marketing_team/{engine,providers,specialists,review}.py, evaluation/live/provider.py. New tests: tests/test_specialist_bound_reliability.py. Exact fixes/tests/limits: specialist-failure-catalog.json, root-cause-analysis.md and defect-test-mapping.md. Existing Member 2/3/Phase 2 fixes and all old assertions remain unchanged. No new prompt file in Phase 3.

## Provider, handoff and identity boundaries

34 provider-contract rows /6 local schemas. Actual HTTP-stub production paths cover three providers ×three role-decision specialists and modern legacy specialists, plus Research plan/synthesis. OpenAI/Groq JSON-schema and Gemini JSON-object/local validation are locally observed; real service/schema acceptance and model availability are not tested. Mock/scripted fixtures are separately labelled.

Engine/CLI/Streamlit uses Coordinator guided-v2. Isolated Coordinator retains frozen ANALYZE. Current role-decision prompts are asserted in transmitted stub requests; historical legacy experimental candidates retain original activation/accounting. See prompt-activation-matrix.json, wire-schema-inventory.json and provider-schema-analysis.md. New source identity cannot resume old experimental locks; old lock bytes remain unchanged and pinned old source remains available.

Research objective/relevance, Strategy sufficiency and support intent, Reviewer judgments and Creative quality remain LLM decisions. Python guards enforce structure, current IDs/owner, reference availability, arithmetic, null/unknown preservation and bounded resource use. No semantic defaults, selected option, fact, evidence or successful outcome are fabricated to repair an invalid response.

## Failures and corrective attempts

Initial authored suite: 19 failed/5 passed; one image case failed at incorrect fixture task setup. Corrected task group separately reproduced the actual old Engine PARTIAL/approval validation failure at pinned Phase 2 source. Frozen-asset guard blocked temporary research.py edit before tests; raw bytes restored and checked, implementation moved to Engine boundary. Initial premature dedup broke a frozen cap expectation and could discard valid rows; removed, replaced with post-selection annotations and counterexample coverage. Existing tests/expectations and historical evidence not rewritten. All initial logs/XML retained.

Independent review was a separate read-only AI context, not human semantic evaluation. Findings/counterexamples and follow-up: independent-review-findings.md, 11-independent-review.log. Reviewer did not inspect held-out answers or call project/external APIs.

## Grounding backlog for Phase 4

Undeclared business details in text/image prompts, valid untagged user facts, literal consistency vs unverified paraphrase, citations after edits, assumptions/unknown costs and unvalidated synthesis remain Phase 4 work. Exact-copy warnings are not general source independence. See phase4-grounding-backlog.md. Phase 4 is not executed until this phase's exact candidate is verified, published and sealed.


## Actual offline verification

| Check | Actual observed result |
|---|---|
| Full guarded suite | 799 collected/799 passed; +39 vs 760; 0 fail/errors/skips/deselections; 50.129 s |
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
| G01 — Accepted Phase 2 verified | PASS | `starting-identity.json` |
| G02 — Prior evidence/workspace preserved | PASS | `source-hash-delta.json` |
| G03 — Specialist architecture audited | PASS | `specialist-call-flow.md` |
| G04 — Historical failures investigated | PASS | `specialist-failure-catalog.json` |
| G05 — Provider matrix verified offline | PASS | `provider-contract-matrix.csv` |
| G06 — Before-change reproductions | PASS | `before-change-results.json` |
| G07 — Research reliability | PASS | `research-test-results.json` |
| G08 — Strategy reliability | PASS | `strategy-test-results.json` |
| G09 — Risk/Cost reliability | PASS | `risk-cost-test-results.json` |
| G10 — Creative reliability | PASS | `creative-test-results.json` |
| G11 — Canonical typed handoff | PASS | `specialist-contract-diff.md` |
| G12 — Initial/repair validation | PASS | `repair-contract-test-results.json` |
| G13 — Bounded repair/error classification | PASS | `error-classification-matrix.csv` |
| G14 — Prompt activation/identity | PASS | `prompt-activation-matrix.json` |
| G15 — Independent review addressed | PASS | `independent-review-findings.md` |
| G16 — Targeted regression | PASS | `targeted-accepted.xml` |
| G17 — Development evaluation | PASS | `development-before-after.json` |
| G18 — Held-out no tuning | PASS | `held-out-results.json` |
| G19 — Scripted workflows | PASS | `workflow-verification.json` |
| G20 — Full regression | PASS | `full-regression-summary.json` |
| G21 — Full matrix | PASS | `matrix-summary.json` |
| G22 — Protected/history/security | PASS | `protected-assets-verification.json` |
| G23 — Zero external calls/attempts | PASS | `network-accounting.json` |
| G24 — Docs/journal/evidence | PASS | `evidence-manifest.json` |
| G25 — Exact-candidate clean checkout | BLOCKED | `clean-checkout-summary.json` |


All final gates must pass before publication. The final external acceptance-gates.json, clean-checkout-summary.json and git-publication-verification.json resolve the postcommit gate; exact accepted SHA is not embedded recursively in this commit.

## Evidence and remaining live work

Detailed evidence outside tracked source: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-03/20261215T114204+0700`. `execution-journal.jsonl` records material sanitized commands/times/cwd/exit/duration/expected/actual; `evidence-manifest.json` contains raw SHA256/size/purpose and excludes its own hash. Logs include failed attempts, exact historical versus authored labels, wire modes, resource accounting and limitations. Only small necessary source/tests/docs are committed; generated logs/outputs remain local.

No external project LLM/tool APIs, search/image generation or live mode executed. Offline external attempts zero; local loopback UI interactions remain local. No merges, force pushes, destructive Git operations or user-work discard. Only normal publication of feature/final-integration is authorized. Future live plan is a locally validated budget proposal, not approval or execution; review provider/model availability, exact source/prompt/budget identity and privacy before separate authorization. Use existing resource ledger and stop conditions; combine overlapping B01–B03 criteria in appropriate technical pilots, separate from official experiments.
