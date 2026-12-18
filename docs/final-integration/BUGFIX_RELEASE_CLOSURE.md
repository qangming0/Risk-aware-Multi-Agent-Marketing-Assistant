# Final budget bugfix and release closure

> Trạng thái mới hơn (finalization 17/12/2026, runtime `4e9be3b`): 1014 tests + 4 subtests, 22/22 matrix jobs, 0 external network, 0 live API call; deck đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm; report PDF 48 trang. Xem [MASTER_TASK_TRACKER.md](MASTER_TASK_TRACKER.md) và [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Nội dung bên dưới giữ nguyên.

Starting checkpoint: `0ba602fc2125c039084dcb3cb723a4858e7e1507`. Architecture remains frozen; no prompts or historical protected assets changed. No live API calls or new experiments.

## Confirmed root cause

UI calls Engine.run(query,previous) without a normalized budget. Historical mock_analysis concatenates current text with historical queries and recognizes only triệu/tr. It misses “0 đồng”,then matches5triệu in history. mock_supervisor copies that cap into its decision;canonical Analysis,Strategy4M and Risk & Cost review then use5M and return COMPLETE. The first wrong point is Mock classification,not financial arithmetic. Original failed trace/hash is preserved in evidence-final/bugfix-closure/verification.json.

Production already protected explicit structured context budget=0. Without supplied context,the same natural-language literal was not deterministically bound;an incorrect model cap could pass. This is an offline-confirmed boundary gap,not an observed live failure. The correction binds recognized explicit budget literals before either Mock or production Coordinator execution and checks them again at the adapter boundary.

## Minimal source correction

- `marketing_team/supervisor.py`: narrow literal budget assignment helper;current assignments only,zero distinct from None;whole VND and triệu/tr forms;reject alternatives/multiple assignments;fallback to trusted current/previous cap only when no current cap. Mock reuses historical classifier for task selection but no longer uses its history-derived budget.
- `marketing_team/engine.py`:Supervisor-only binding to current user_context,contradiction rejection and policy event. Historical Engine/agents.py remains unchanged.
- DIRECT:only the intentional provisional branch becomes PARTIAL/PARTIAL with text/unknowncost retained,no specialist activation. Actual exceptions keep FAILED and honest error diagnostics.
- Tests:actual natural-language Mock Engine sequence,zero/wholeVND formats,missing/ambiguous cap,adapter omission,production structured-boundary disagreement,wrong proposal rejection,current review identity,UI path and real direct failure.

This is not a general-purpose financial parser. Supported literal assignments use ngân sách followed by an amount in triệu/tr/đồng/VND (optional còn/là/mới/tối đa). Ambiguous/range/multiple assignments stop without choosing an old cap or approving a proposal. Model task selection,contracts and semantic validators remain in force.

## Verification and provenance

Before correction,the new natural-language regression reproduced5M instead of0. One subsequent test-harness assertion was initially placed in the wrong search-failure test;it was moved to the intended DIRECT regression. This was not a runtime failure or validator relaxation. Final targeted group:48PASS.

Exactly one canonical matrix after final runtime corrections:984tests+4subtests,22/22jobs,zero external network,protected assets verified. Exact tested source: HEAD0ba602f plus staged tree `89cc46a9c208470e4bf97eba34628373a45f7c1f`;patch/file/runtime object IDs recorded in evidence-final/bugfix-closure/verification.json. Later changes affect documentation/build/deliverables only;runtime/tests are identical to that snapshot. No repeated full matrix.

| Case | Before | After real-browser Mock |
|---|---|---|
| Initial5M | Correct | Cap5M,allocation4M,reviewA,COMPLETE |
| Followup2M | Correct | Cap2M,allocation1.6M,reviewB,COMPLETE |
| Followup0đồng | Cap5M,allocation4M,COMPLETE—wrong | Cap0,allocation0,reviewC,COMPLETE |

All three corrected JSON traces were downloaded through Chrome and parsed. Review IDs are distinct;UI text renders current reference budget/total0₫;screenshots retained alongside traces. These are scripted Mock outcomes,not live intelligence or business approval. Original before traces remain unchanged.

## Deliverable and research scope

Only affected budget/matrix/status statements and budget-followup figure were updated;the other10figures are unchanged. Report rebuilt because source changed. Editable16-slide deck and its labelled source-layout PDF are updated;**OFFICE_RENDERING_PENDING** because the existing environment has no Impress renderer. No source-layout preview is claimed as actual Office rendering.

C experiment remains runtime9061450:18runs,11execution-completed,60HTTP,16repairs,143164tokens. Original human ratings and all negative results remain unchanged. Rawarchives are NOT_AVAILABLE in the previously searched project locations;independent deep root-cause verification remains limited. Genuine calibrated human re-evaluation is HUMAN_REQUIRED;the391/393maximum ratings do not establish ranking.

Engineering gate is PASS within tested scope. Recommend proceeding to human Mock demonstration/report/deck acceptance,not automatic main merge or official release. Exact publication SHA,report pages,ZIP checksum and clean/remote verification are recorded in local final-bugfix-closure/STATE.json and final-completion state after commit. Any further live workload or final release requires its own human decision.
