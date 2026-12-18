# Final Agent technical review

> Trạng thái mới hơn (finalization 17/12/2026, runtime `4e9be3b`): 1014 tests + 4 subtests, 22/22 matrix jobs, 0 external network, 0 live API call; deck đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm; report PDF 48 trang. Xem [MASTER_TASK_TRACKER.md](MASTER_TASK_TRACKER.md) và [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Nội dung bên dưới giữ nguyên.

**Bugfix closure supersession:** the Mock zero-budget failure below is preserved historical evidence at0ba602f. It is now corrected and verified by48targeted tests,984tests+4subtests/22jobs and realbrowser5M→2M→0 withnewreviewIDs. DIRECTprovisionalstatusisnowPARTIAL,notFAILED;truefailuresremainFAILED. No critical engineering blocker remains in the verified scope. Rawarchives,humanre-evaluation and OFFICE_RENDERING_PENDING remain;humanacceptance/mainmerge not executed. See BUGFIX_RELEASE_CLOSURE.md for exact tested identity and remaining limits.


Source: accepted production b0c7ddb (runtime/test objects identical to7d4d2b3). Uses inspected source,existing test/acceptance artifacts,and committed C request summaries. No runtime/prompt changes.

Coordinator selects semantic tasks through CoordinatorDecisionV2; Python owns compatible graph relationships,scheduling,arithmetic,review,caps. Strategy owns proposal/allocation; Risk & Cost critiques the actual proposal. Research supplies evidence/handoff objects; Creative retains placeholders/unknowns and checks upstream identities. One actionable Research support round and one revision/re-review are allowed; no arbitrary reassessment/transport retry/fallback. Current budget/context is checked,old approval not carried into a new turn.

Offline handoff evidence: tests/test_supervisor_lifecycle.py five-role/support/revision/followup regressions and master-finalization/M04-acceptance states. These are authored local/stub objects,not actual live semantic success.

| Case/configuration | Objective / role | Observed validation sequence | Repair and final outcome | Confidence / implication |
|---|---|---|---|---|
| SYS09/agentic | Allocate5M;Coordinator/Strategy | coordinator repair=0:semantic_validation; coordinator repair=1:valid; strategy repair=0:semantic_validation; strategy repair=1:contextual_validation | incomplete/PARTIAL | High confidence in recorded sequence/label;exact raw cause NOT_AVAILABLE; extra steps/repair can cost tokens without completing answer |
| SYS09/static | Allocate5M;Strategy | coordinator repair=0:valid; strategy repair=0:semantic_validation; strategy repair=1:schema_validation | incomplete/PARTIAL | High confidence in recorded sequence/label;exact raw cause NOT_AVAILABLE; extra steps/repair can cost tokens without completing answer |
| SYS11/agentic | Plan with missing quotes;Strategy/Creative | coordinator repair=0:valid; strategy repair=0:semantic_validation; strategy repair=1:valid; risk_cost repair=0:valid; creative repair=0:contextual_validation; creative repair=1:contextual_validation | incomplete/PARTIAL | High confidence in recorded sequence/label;exact raw cause NOT_AVAILABLE; extra steps/repair can cost tokens without completing answer |
| SYS16/static | Budget correction2M;Coordinator | coordinator repair=0:semantic_validation; coordinator repair=1:schema_validation | incomplete/PARTIAL | High confidence in recorded sequence/label;exact raw cause NOT_AVAILABLE; extra steps/repair can cost tokens without completing answer |
| SYS16/agentic | Budget correction2M;Coordinator | coordinator repair=0:semantic_validation; coordinator repair=1:semantic_validation | incomplete/PARTIAL | High confidence in recorded sequence/label;exact raw cause NOT_AVAILABLE; extra steps/repair can cost tokens without completing answer |

Additional observed success: SYS11/static Strategy initial semantic_validation was followed by valid repair,then Risk & Cost;executioncompleted/COMPLETE. This establishes that particular recorded repair path,not general superiority. C README describes ungrounded “new cafe” context in SYS16/Single and Creative context failures in SYS11; treat narrative and public form as evidence at their own granularity,not reconstructed raw JSON.

No inference that schema is unsupported,model misunderstood a particular instruction,or adapter implementation is defective follows from category alone. Structured-valid output can be semantically poor; semantic validator rejection is not necessarily a software crash. Software root cause confidence remains UNKNOWN without raw artifact.

F01 real-browser finding: after5M→2M history,the user request “Lập kế hoạch marketing ngân sách 0 đồng” downloads supervisor trace with budget_vnd5000000 and COMPLETE. Observed high-confidence Mock UI budget-preservation failure; source path calls historical mock classifier inside mock_supervisor. Attribution to a precise parsing/history rule was not audited or repaired. It does not establish live-model behavior. Preserve screenshots/trace; block unconstrained zero-budget demo and unconditional main acceptance pending human decision. Explicit ExecutionContext zero-budget stub tests pass a different input path.

DIRECT known issue: existing stub output with unknown cost is PARTIAL,retains text and unknown amount,does not activate specialists;its DIRECT box is FAILED with generic incomplete text. This is presentation inconsistency,not financial approval. Real-browser Mock has no fixture selection for this exact typed response; do not claim live/browser coverage.

Termination is bounded by task/call/deadline/support/revision/repair caps; honest PARTIAL/WAITING/BLOCKED remains valid. No engineering intervention was initiated after the browser defect. User/ChatGPT retain correction decisions.
