# Phase 1 decisions

| Decision | Observed basis | Rationale / trace |
|---|---|---|
| Preserve original workspace; isolate worktree | Untracked audit, logs and experiment outputs; branch Coordinator | No stash/switch/discard; `workspace-inventory.json`, before/after hashes |
| Select Member 3 remote SHA `3df9c0dd9d7f93a695e950c2afd8935c8aea12f9` | Six ancestry checks; 10/13/28 ahead main; no divergence | Retains all three incremental contributions without merge |
| Use local `feature/final-integration` | Exact initial baseline identity | New branch/worktree; original branch stays unchanged |
| Keep evidence outside tracked source | Dedicated unique execution path `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-01/20261215T103246+0700` | Seven small docs only in Git; no generated result churn |
| Reuse current Python environment | Suitable core/dev/UI installed versions and pip check PASS | No package changes/network; fresh-install claim explicitly excluded |
| Preserve report-build dependency gap | Optional pinned Pillow differs; ReportLab/Markdown/PyMuPDF unavailable | Record B07.2/C07 dependency; no PDF rebuild required in Phase 1 |
| Run supported 22-job matrix unchanged | Inspected matrix structure; all jobs guarded | 22/22 exit 0, raw Mock rubric diagnostics recorded separately |
| Scripted smoke uses existing 16 cases | `evaluation/system/cases.vi.json`, existing fixture provider and Engine | External adapter records full state/reports/events/counters without app changes |
| Independent clone uses Git metadata | Tests/config require Git identity | Local clone without ignored assets, exact tracked hashes, 721 pass |
| Classify source/history and JUnit token-shaped findings as synthetic | Same parametrized safe_schema_error_details security test | Initial final-scan failure retained; JUnit IDs parsed and exact known synthetic fixture verified before adapter-only classification fix/retry. No actual credential exposure identified |
| Accept original task allocation from user clarification | Full original A01–C07 deliverables supplied while checks continued | Original-task-acceptance.json and tracker; no inferred A02 criterion |
| Preserve historical negatives and originals gap | PARTIAL/WAITING/failed/invalidated artifacts present; derivatives not originals | C02 follow-up; no artifact reconstruction, rerun or relabeling |
| Local checkpoint only after all gates | Final docs/evidence/source/security validations | Commit docs only, record SHA outside committed manifest; no push/merge |

No application/prompt/contract/evaluation-expectation changes permitted or performed. No subsequent phase executed.
