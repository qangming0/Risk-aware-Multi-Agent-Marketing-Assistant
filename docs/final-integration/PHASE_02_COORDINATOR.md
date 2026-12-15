# Phase 2 — B01 Coordinator Reliability Engineering

Execution `20261215T105429+0700`; started `2026-12-15T10:54:29.768620+07:00` (Asia/Ho_Chi_Minh).

## Status and identities

Implementation: **COMPLETE within documented offline scope**. Precommit offline checks: **PASS**, with G21 exact-candidate clean checkout necessarily pending until after this document is committed. B01 original acceptance: **LIVE_VERIFICATION_PENDING**. Final authoritative `COMPLETE_OFFLINE`/publication verdict, exact candidate SHA and clean-checkout result are written after verification to `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-02/20261215T105429+0700/phase-result.json` and `git-publication-verification.json`. This committed document is an explicitly labelled precommit record, not a preclaim of future clean-checkout success.

Starting checkpoint: `359cf124c293fdb42769d7a4f86a04cf8883dc44`; production baseline inherited from `3df9c0dd9d7f93a695e950c2afd8935c8aea12f9`. Branch `feature/final-integration`, worktree `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311-integration-20261215T103246+0700`. Phase 1 publication independently verified at exact checkpoint SHA with a normal push; main/member refs unchanged (`phase1-publication.json`, `00-phase1-publication.log`). Phase 1 evidence remains immutable (196 verified entries).

## Scope and architecture

Only Coordinator context, validation, graph-policy consistency, clarification boundary, prompt successor and focused regression/evaluation hooks changed. No specialist contracts/logic, framework, Agent, evaluation annotations or deterministic marketing decision tree introduced. See `coordinator-architecture.md`, `coordinator-call-flow.md` and `coordinator-file-inventory.json`; baseline source was read before edits in `01-coordinator-audit.log`.

LLM retains context-sensitive intent, task choice, task-relative missing-information impact and assumptions. Python enforces eight-box/ownership/graph invariants, demonstrable contradictions to explicit current context, advisory safety, bounded repair and resource accounting. Syntactic question checks cannot prove semantic relevance or necessity.

## Historical failures and root causes

| Issue | Observed cause / reproduction | Change and verification | Remaining uncertainty |
|---|---|---|---|
| Historical SYS09 boxes[7] | Exact original public outputs both put clarification in direct_response dependencies | Existing Member 2 hint still rejects both; new public-only fixture preserves failures | No newly generated live repair or success claimed |
| Optional/promoted budget strategy | Existing Member 3 guard checked only explicit REQUIRED Strategy; budget policy ran before promotion | Compute effective dependency closure, reject future review cycle before repair ends; apply Risk/Cost after promotion | Verified general synthetic graph contracts only |
| Meaningless WAITING / SYS16 “Không có.” | Analysis accepted any nonempty blocking_question; Engine trusted it or specialist feedback | Reject known invalid question forms, fixed repair hint, missing-info checks and final WAITING→safe PARTIAL postcondition | SYS16 original Gemini raw output absent; reproduction is synthetic, not exact replay |
| Repeated supplied information | Provider lacked context guard; later Engine fact merge left stale blocking_question | Reject demonstrably resolved named blocking information inside same one-repair boundary | Normalized exact names, not full semantic aliases or question understanding |
| Stale budget/fact despite current context | Provider accepted contradiction; Engine overwrote fields without reconsidering model plan | Repair non-null budget/fact contradiction to current typed context, including zero/large caps; preserve prior context and explicit constraints | Free-text correction interpretation and free-text assumptions remain model responsibilities |
| Low raw Mock rubric | Simplified keyword Mock bypasses prompt and previous_analysis, while rubric requires conjunction of many dimensions | No Mock/rubric/annotation tuning; equivalent before/after evaluation retained | No live intelligence or prompt-quality measurement |

Details: `failure-catalog.json`, `root-cause-analysis.md`, `historical-evidence-index.md`, `defect-test-mapping.md`. Current historical negatives remain unchanged. Member 2 invalid-dependency diagnostics and Member 3 prior budget-order guard are inherited work, not attributed to this phase.

## Implementation rationale and contracts

- `marketing_team/coordinator.py`: pure context invariants and trusted repair instructions; no field fabrication or query-specific branching.
- `models.Analysis`: rejects placeholder/meaningless blocking questions. The syntax guard supports interrogative, imperative and declarative input requests; it is deliberately not a semantic oracle.
- `providers.LiveProvider.structured`: Coordinator context checks participate in existing initial+one-repair validation. Diagnostics never echo rejected raw outputs/arbitrary exception content. No third model request or unlimited retry.
- `Engine`: pass include_recommended explicitly; check Coordinator contracts before normalization; apply budget safeguards after dependency promotion; invalid final WAITING terminates safely as PARTIAL without inventing a question.
- Prompt `coordinator_guided_v2.txt` supplements frozen ANALYZE. Engine default selects guided-v2; `coordinator_prompt="historical"` reproduces prior instructions only (full historical runtime uses pinned old commit). No historical prompt overwritten.
- Raw evaluation adds explicit `--prompt guided-v2`; `current`/`baseline` retain old identities. Mock ignores instructions. Existing isolated live Coordinator runner still uses frozen ANALYZE; future guided-v2 pilot must use Engine-backed system suite or a separately reviewed activation change.

Public JSON fields/Agent ownership/specialist contracts unchanged. Existing tests and scoring/datasets unchanged. `coordinator-contract-diff.md`, `production-source-diff.patch`, `05-design-decisions.md` provide exact scope/rationale.

## Before/after evidence

| Verification | Before | Final offline result |
|---|---|---|
| Existing targeted suite | 177 passed | Covered again by full suite |
| New acceptance reproductions | 18 failed / 14 passed on unchanged production | 39 new collected cases pass (24 test functions including parameters/controls) |
| Full regression | Phase 1: 721 passed | **760 collected / 760 passed**, 0 failures/errors/skips/deselections; 49.221 s JUnit |
| Raw Coordinator development | 6/28 rubric; 28 valid | **6/28**, analyses and scores identical; macro F1 0.5732674938803073 |
| Guided-v2 raw Mock | Not previously identified | 6/28, prompt_used=false; no prompt-effect inference |
| Final held-out | Historical 1/12 rubric | **1/12**, 12 valid; macro F1 0.7264957264957266; no post-result tuning |
| Full supported matrix | 22 jobs / 144 system expectations | **22/22**, **144/144**, all nine system/ablation mechanism/resource totals and outcome distributions unchanged |
| Integrated workflows | Phase 1: 16 authored fixture outcomes | **19/19**; 13 COMPLETE, 1 WAITING, 4 PARTIAL, 1 BLOCKED; 1 support reroute, 4 revisions |

One authored extension records five logical roles, but is explicitly **SCRIPTED, NOT LIVE**. Legitimate WAITING/PARTIAL/BLOCKED preserved. Tests cover narrow captions, research, budget updates, guided assumptions, critical questions, graph/ownership errors, failed upstream work, malformed/semantic output, successful/failed bounded repair, resource exhaustion, safety and downstream support/revision.

Evidence: `04-synthetic-reproductions.log`, `new-test-inventory.json`, `test-coverage-matrix.md`, `07-regression-tests-final.log`, `07-compatibility-regression.log`, `full-regression-summary.json`, `development-before-after.json`, `held-out-results.json`, `matrix-summary.json`, `matrix-resource-comparison.json`, `workflow-verification.json` and individual traces.

## Failures and justified retries

1. New tests intentionally demonstrated 18 failures before production changes; all evidence retained.
2. First full run: 756 pass/1 fail. Overly narrow question syntax rejected an existing declarative input-request routing fixture. Added general declarative syntax and one positive control; no existing test/assertion/data changed. Compatibility suite 50 passed and first full retry 758 passed. Independent review then added two provenance controls: targeted suite 52 passed and final full suite 760 passed. Initial `11-full-regression.log`/XML retained alongside final run.
3. One exploratory rg command referenced a nonexistent historical findings filename (exit 2); actual evidence was found via inventory/local unit and derivative report. No hidden rerun or fabricated artifact.

4. Independent source review found assumed/conflicting current facts were treated as resolved; two new synthetic cases first failed, then passed after provenance-aware resolution checks. This was not derived from held-out failures; earlier results and initial freeze are retained, final freeze precedes the final held-out run. See `independent-review-fix.json` and `07-independent-review-reproduction.log`.
5. Staged scan first flagged a suffix of the public repository name as a token; corrected token boundary with positive/negative controls, no credential found. See `staged-scanner-initial-failure.json`.

## Integrity, security and environment

67 frozen raw hashes and frozen ANALYZE identity verify. Prior prompts, datasets, scoring, historical results/task_c/handovers/PDF and Phase 1 reports/evidence unchanged. Exact local SYS09 original unit hash preserved. Old fixed/Gemini lock bytes are preserved; changed source has a new identity and cannot silently resume an old lock. `source-hash-delta.json` and `protected-assets-verification.json` record the comparison and implementation freeze.

Read-only local source/history/generated-artifact credential scan PASS (`security-audit.json`), followed by staged-byte check before commit. Synthetic security inputs/JUnit IDs are explicitly classified, never exposed as credentials. No ignored keys/private mappings copied. No new dependencies; `pip check` PASS. Reused Python 3.14.7, Pydantic 2.14.4, Pytest 9.2.0, Streamlit 1.67.0; fresh install not tested. Existing optional report-build dependency gap remains B07.2/C07. Clean checkout at exact candidate after commit is a separate mandatory gate, not inferred from these tests.

## Acceptance gates — precommit snapshot

| Gate | Precommit status | Evidence relative to execution root |
|---|---|---|
| G01 | PASS | `phase1-evidence-verification.json` |
| G02 | PASS | `phase1-publication.json` |
| G03 | PASS | `source-hash-delta.json` |
| G04 | PASS | `coordinator-architecture.md` |
| G05 | PASS | `failure-catalog.json` |
| G06 | PASS | `before-change-results.json` |
| G07 | PASS | `root-cause-analysis.md` |
| G08 | PASS | `targeted-compatibility.xml` |
| G09 | PASS | `test-coverage-matrix.md` |
| G10 | PASS | `07-regression-tests.log` |
| G11 | PASS | `new-test-inventory.json` |
| G12 | PASS | `development-before-after.json` |
| G13 | PASS | `held-out-results.json` |
| G14 | PASS | `workflow-verification.json` |
| G15 | PASS | `full-regression-summary.json` |
| G16 | PASS | `matrix-summary.json` |
| G17 | PASS | `protected-assets-verification.json` |
| G18 | PASS | `security-audit.json` |
| G19 | PASS | `network-accounting.json` |
| G20 | PASS | `evidence-manifest.json` |
| G21 | BLOCKED | `clean-checkout-summary.json` |


G21 is BLOCKED only at this precommit snapshot because policy requires testing the exact commit after creation. Do not publish until it passes. The final external `acceptance-gates.json`, `phase-result.json`, `clean-checkout-summary.json` and `git-publication-verification.json` supersede this timestamped candidate-stage gate snapshot; they do not modify Phase 1 history or embed a recursive commit SHA.

## Remaining limits and live plan

No Groq/OpenAI/Gemini/Tavily/image API called. Offline external attempts zero; local loopback UI tests remain local. Guided-v2 effectiveness, semantic clarification necessity, arbitrary free-text corrections/assumption relevance and original live SYS09/SYS16 acceptance remain unverified. Original Gemini journals/source snapshots remain C02 dependencies; independent human ratings remain C03/B09. No full project completion claim.

`14-live-verification-plan.md` and validated `proposed-live-verification-budget.json` propose (not approve) a small technical pilot: global 16 physical/12 logical/4 repairs, no search/images/transport retry; maximum conservative reservation 704,000 tokens, based on actual runner 40,000+4,000 per completion. Global cap may stop before all representative cases finish. Provider/model availability/quota/input privacy/source identity and exact budget require separate authorization. Technical pilot must stay separate from official experiments; no live launch occurs here.

## Evidence, publication and next phase

Execution evidence: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-02/20261215T105429+0700`. Material commands/outcomes/timestamps: `execution-journal.jsonl`; indexed raw SHA256/size/purpose inventory: `evidence-manifest.json`. Detailed logs, public-only traces and audit adapters remain local; only curated source/tests/docs are committed. Final candidate/remote SHA and URL are stored externally after exact-commit clean-checkout and non-force push. Main/member branches are not targets of any push.

Phase 3 — B02 may begin only after final offline gates and publication verify, using the exact accepted SHA recorded externally. B01 remains LIVE_VERIFICATION_PENDING; Phase 3 and live execution are not performed in this session.
