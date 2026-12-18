# Release candidate team handover — 16 December 2026

> Trạng thái mới hơn (finalization 17/12/2026, runtime `4e9be3b`): 1014 tests + 4 subtests, 22/22 matrix jobs, 0 external network, 0 live API call; deck đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm; report PDF 48 trang. Xem [MASTER_TASK_TRACKER.md](MASTER_TASK_TRACKER.md) và [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Nội dung bên dưới giữ nguyên.

**Bugfix closure supersession:** the Mock zero-budget failure below is preserved historical evidence at0ba602f. It is now corrected and verified by48targeted tests,984tests+4subtests/22jobs and realbrowser5M→2M→0 withnewreviewIDs. DIRECTprovisionalstatusisnowPARTIAL,notFAILED;truefailuresremainFAILED. No critical engineering blocker remains in the verified scope. Rawarchives,humanre-evaluation and OFFICE_RENDERING_PENDING remain;humanacceptance/mainmerge not executed. See BUGFIX_RELEASE_CLOSURE.md for exact tested identity and remaining limits.


**Later completion evidence:** real browser/download checks now exist,with a confirmed Mock zero-budget failure. Earlier readiness statements below are dated snapshots. See FINAL_DEMO_GUIDE.md and FINAL_ACCEPTANCE_PROPOSAL.md;human approval remains pending.


This candidate consolidates the accepted A/B work, Option B supervisor implementation and member C research/reporting history. It is ready for bounded Mock demonstration. Final human acceptance, raw evidence transfer and report review remain pending. No live calls or new live experiments were performed during finalization. No claim of Agentic superiority is supported.

## Source and verification

- A: `c0f9efeab9bc6d48f98503216e5739569cf2e572`.
- B: `ba356afb91c8000c3ca2cfe1f0dea772f3e87ed5`.
- C: `045c8359606f1f6fc9cf7d3468fb6ea1f63ce09c` (12 commits merged with history).
- Final Option B fixes: `a6b9d2f` (DIRECT provisional guard, review evidence mapping/presence, integer Mock allocation and regressions).
- Unified test/acceptance source: `7d4d2b32350801a505007f6dc2ce6b25b175e7eb`. Subsequent changes are report/docs/PDF only; no later production-code change.
- 971 tests + 4 subtests; 22/22 canonical offline jobs; zero external network attempts; original protected hashes verified. No additional full matrix run.
- Eight bounded Mock/structured-stub acceptance scenarios passed. Automated Streamlit AppTest covers selected roles, artifact/trace download controls and budget follow-up. Manual browser acceptance has not occurred.
- Final publication commit/remote identities are recorded after publication in local `artifacts/final-integration/master-finalization/FINAL_SOURCE_IDENTITY.json`, avoiding self-referential tracked commit IDs.

## Installation and launch

Use Python 3.10+ and the repository dependency files. Existing verification reused the established manual-QA environment, with `pip check` passing; nothing was reinstalled. A fresh demonstration machine can prepare its own environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
.venv/bin/python cli.py 'Lập kế hoạch marketing ngân sách 5 triệu' --coordinator-interface supervisor-v2 --json
.venv/bin/python cli.py --coordinator-interface supervisor-v2 --json
.venv/bin/python -m streamlit run app_supervisor.py
```

For interactive CLI, enter the 5M planning request, then `Đổi ngân sách còn 2 triệu và lập kế hoạch`, then `exit`. In Streamlit retain **Mock (không API)**. API keys and `--live` are unnecessary for this demonstration. Dependency installation commands above are future setup instructions, not actions performed during this session.

On the original machine, the verified local venv (not tracked; it lives in `artifacts/` next to the repository folder) can also launch the UI without installation:

```bash
../artifacts/final-integration/manual-qa/run-kbuwyv/venv/bin/python -m streamlit run app_supervisor.py
```

Historical `app.py`, bare `Engine()` and historical evaluation defaults remain distinct from the supervisor product entrypoint. Explicitly select supervisor-v2 in a directly constructed provider/Engine or system evaluation configuration.

## Demonstration sequence and trace reading

All Mock content, evidence and images are scripted fixtures. They show software execution, not live intelligence or a valid business recommendation.

1. Caption: show selected Creative work without unnecessary Strategy/Research.
2. 5M plan: show Strategy proposal followed by independent Risk & Cost; allocation belongs to Strategy, totals/limits belong to Python.
3. Follow-up to 2M: show current cap/new proposal and new review identity. Previous approval must not be reused. Also show zero-budget preservation if useful.
4. Research handoff: use the existing scenario represented by `tests/test_supervisor_lifecycle.py::test_five_roles_receive_real_handoff_objects`. Acceptance artifacts contain actual synthetic upstream products and evidence IDs. Do not invent real-source claims.
5. Independent user-proposal review: existing fixture verifies Risk & Cost without forcing Strategy; unparsed proposal costs remain unknown and PARTIAL.
6. Explain revision/re-review using existing over-cap stub regression and saved evidence; do not deliberately break a valid Mock proposal merely to obtain a REVISION event.
7. Show trace download, selected participation, COORDINATOR_DECISION versus CANONICAL_PLAN, ROLE_POLICY, HANDOFF, review proposal identity, optional REROUTE/REVISION and termination. Events are diagnostics, not a quality score.

The runtime preserves compact CoordinatorDecisionV2, canonical adapter and five logical roles. It allows one actionable Research support round, one revision/re-review and one structured repair per logical call, with no arbitrary reassessment/transport retry/fallback. Multiple review subjects can be explicitly deferred. Final answers retain unknowns and Creative limitations.

## Evidence separation and interpretation

| Evidence class | Source/scope | What it establishes |
|---|---|---|
| Historical baseline offline | Frozen fixtures and Task C historical matrix | Scripted mechanism behavior; not model quality |
| Historical live pilots | Existing Phase 5/6 and Task C Groq/Gemini records | Actual historical successes/failures; source-specific |
| Option B offline | 967 +4 at9061450, then40 targeted after local guards | Earlier implementation evidence; not final unified matrix |
| C supervisor live | Runtime9061450, C branch10b077f, fixed local evidence |18runs:11execution-completed;2COMPLETE/13PARTIAL/3WAITING;60requests/16repairs/143164tokens |
| Human evaluation | Committed original anonymized summary/forms |391/393maximum;193/195equal pairs; severe ceiling effect, unreliable architecture ranking |
| Final candidate verification | Unified source7d4d2b3;971+4/22jobs;8acceptance | Software gate, Mock/stub handoff and UI automation; no new model experiment |

C configuration totals: Single24requests/3repairs/45360tokens/6execution-completed; Static16/5/39062/3; Agentic20/8/58742/2. In23invalid requests:16semantic,3contextual,2schema,2adapter validation labels. A validation label alone does not establish exact root cause or a software defect. WAITING alone does not establish that clarification was legitimate. No new resource/transport/software failure is inferred from unavailable raw traces. Actual monetary charge for C: NOT_AVAILABLE in these aggregates.

Raw `CS311-supervisor-v2.zip`, historical Gemini archive and private original rating sheets are not available in the checked integration/shared artifact locations. Member C must transfer sanitized archives plus checksums through an approved private channel; retain original source identities and mappings. Committed forms contain exported responses, but do not replace the original execution archive. No outputs or ratings were fabricated.

## Known limits and troubleshooting

- DIRECT unknown-cost response remains PARTIAL with text/costs preserved and no specialist promotion. Its box still displays FAILED with a generic incomplete message. This is a known noncritical presentation inconsistency; do not read it as approved financial advice.
- Unknown user-proposal costs, finite lexical fact provenance, semantic grounding and multiple deferred review targets remain limitations.
- If the UI shows legacy behavior, verify `app_supervisor.py` and selected Mock mode. If imports fail, use the intended venv/dependency manifests. Do not solve a demo failure by enabling live API or changing validation.
- If artifact/trace download controls fail in a real browser, preserve the trace and report the exact issue. Automated AppTest does not prove a browser download round-trip.
- C's candidate/deliverables identities intentionally describe historical source, not this release candidate. A source-mismatch error in a historical plan verifier is not permission to overwrite that identity or execute it.
- No final-source live collaboration, real fresh search, human quality ranking or business effectiveness has been established. Existing Phase6C authorization is not resumed.

## Responsibilities and human gate M09

| Owner | Remaining action |
|---|---|
| A | Manual Mock demonstration/browser download round-trip; A03 near-final PDF content/visual review; architecture/defense presentation and final acceptance findings |
| B | Explain compact contract/runtime safeguards and noncritical DIRECT presentation; assess any concrete findings with the user before further development/live work |
| C | Transfer sanitized original experiment archives/checksums and privately retained rating sheets/mapping; verify original traces, report tables/citations and any future adjudication |
| Two human reviewers | Calibrate0/N/A against three error-only outputs, independently re-evaluate under a new version, cite evidence; preserve391maximum original scores and record disagreements/adjudication separately |
| User and ChatGPT | Decide manual/report acceptance, whether controlled live verification is scientifically necessary, and whether/when main integration is authorized |

Human re-evaluation checklist: read query/context/output first; mask configuration/trace until initial scores are saved; distinguish a valid answer from an error-only response; use0 for observed noncompliance and N/A only when not applicable/unassessable; give an output quotation or reason; retain missingness and paired-case denominators; never replace human judgments with AI scores. Re-evaluation has not been performed.

Candidate is suitable for Mock demo. Scientific ranking and final submission remain unaccepted. Further live validation is a user/research decision requiring a new exact protocol/source/budget approval, not an automatic next step. Raw archive absence blocks deeper independent root-cause verification; manual browser/A03/human review remain open.

Proposed main procedure, NOT EXECUTED: after human acceptance, review the candidate diff and final SHA, fetch remote branches, check concurrent changes, use a normal reviewed merge/PR according to team policy, preserve all historical results, then verify main. No main merge, release or tag is authorized here.

## Concise presentation outline

1. Research problem, cafe/F&B advisory scope and research questions.
2. Five logical roles; compact semantic Coordinator versus deterministic runtime.
3. Strategy→independent review and actual evidence handoff; bounded support/revision.
4. Clearly labelled Mock demonstration with5M→2M and honest PARTIAL.
5. Source-separated historical/live/offline results; token/repair/completion counts.
6. Negative results, ceiling-effect human ratings and threats to validity; no superiority claim.
7. Reproducibility, known limits and outstanding human acceptance decisions.
