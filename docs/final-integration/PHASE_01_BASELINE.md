# B07.1 — Verified integration baseline

Execution `20261215T103246+0700`; bắt đầu `2026-12-15T10:32:46.606636+07:00` (Asia/Ho_Chi_Minh).

## Executive summary

**COMPLETE**: G01–G16 được kiểm bằng kết quả chạy thật và final evidence seal. Có source baseline sạch, tái lập được trong independent Git clone bằng môi trường hiện có. Chưa chứng minh fresh installation hoặc live multi-agent intelligence. Không thực hiện B01 hoặc phase sau.

## Integration identity and selection

- Original workspace: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311_baseline`, branch `feature/coordinator-agent`, HEAD `c0f9efeab9bc6d48f98503216e5739569cf2e572`.
- Selected source baseline: `3df9c0dd9d7f93a695e950c2afd8935c8aea12f9`, source `origin/feature/member-3-experiments-report`.
- Local integration branch: `feature/final-integration`, isolated worktree `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311-integration-20261215T103246+0700`.
- Independent clean clone: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311-clean-20261215T103246+0700`; không copy untracked assets.
- Pre-checkpoint HEAD bằng source baseline. Documentation checkpoint SHA chỉ có trong final external `phase-result.json`, tránh tự tham chiếu hash của commit chứa chính tài liệu này.

Fetch thành công. Main `0e044fdcc266f0f2c884802662a66651b2a28b27` → Member 1 (10 ahead main) → Member 2 (13 ahead main; thêm 3 commits) → Member 3 (28 ahead main; thêm 15 commits). Sáu cặp ancestry đều kiểm bằng `git merge-base --is-ancestor`, không chỉ commit counts. Không có divergence hoặc unpublished local commits; chỉ có unpublished untracked reports/results. Không merge/cherry-pick.

Evidence: `01-preflight.log`, `workspace-inventory.json`, `branch-state.json`, `02-branch-verification.log`, `03-baseline-selection.log`, `baseline-identity.json`.

## Contribution and source integrity

Member 1 giữ Coordinator/orchestration, state/contracts, specialists/policies, handover evidence và Chapter 3/figures. Member 2 thêm grounding, regression, cross-platform hashing, runner/security/locking và Chapter 4/collaboration diagrams. Member 3 thêm Gemini, decision/repair changes, Creative/Strategy prompts, experiments/templates, report/PDF/build scripts. Attribution dùng incremental ranges (10/3/15 commits), không ghi công source kế thừa cho thành viên sau.

Không có contribution paths bị thiếu. Các sửa của thành viên sau vào source trước được liệt kê theo Git blob identities; không tuyên bố mọi source cũ còn byte-identical sau đóng góp đã được tích hợp. Trong Phase 1, toàn bộ 2.577 tracked baseline files được hash raw SHA256 và giữ nguyên. Không normalization dữ liệu lịch sử. Source inventory bao gồm `marketing_team/`, prompts, evaluation, tests, scripts, UI, entry points, dependencies, report, figures, PDF và curated evidence.

Evidence: `contribution-matrix.md`, `contribution-details.json`, `changed-files.csv`, `source-inventory.json`, `baseline-hashes.json`, `before-after-integrity.json`.

## Historical evidence and security

67 protected original-test/historical files khớp raw hashes; Coordinator frozen prompt khớp; 31 curated evidence files khớp manifest; existing offline asset manifest khớp; 12/12 preregistered fixed-v2/Gemini identities khớp; 37/37 deliverable hashes khớp. Sáu ignored original dry-run sources còn tại workspace gốc và khớp hash; metadata của 26 original manifest/public-output/verification/dry-run files được giữ riêng. Không biến curated summaries thành originals. PARTIAL/FAIL/WAITING và invalidated fixed-v1 vẫn được bảo toàn.

Security scan đọc 2.577 tracked files, 2.977 reachable history blobs và generated evidence. Source/history findings và JUnit parameter-ID findings từ cùng synthetic security regression input được manual review; không phát hiện critical credential exposure chưa giải quyết. Không track `.env` thật hoặc `private-mapping.json`; ignore rules bảo vệ `.env`, secrets.toml và runtime artifacts. Không dùng external scanner; không tuyên bố scan chứng minh tuyệt đối không có PII.

Evidence: `protected-assets-verification.json`, `experiment-lock-verification.json`, `deliverables-verification.json`, `local-original-artifact-inventory.json`, `security-audit.json`, `06-security-audit.log`.

## Environment and executed verification

Python `3.14.7 | packaged by Anaconda, Inc. | (main, Aug 14 2026, 10:21:40) [GCC 14.3.0]` trên Linux; reused executable `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311_baseline/.venv/bin/python`. Pydantic `2.14.4`, Pytest `9.2.0`, Streamlit `1.67.0`, Pillow `12.3.0`, pip `26.2.1`. `pip check` PASS. Không đổi môi trường user, không cài packages. Core/dev/UI requirements satisfied; optional report build chưa tái lập. Fresh dependency install **NOT_TESTED**, không suy từ test pass.

| Verification | Newly observed result | Evidence |
|---|---|---|
| Regression | 721 collected / 721 passed; 0 failed, errors, skips, deselections; 47.148 s JUnit | `08-regression.log`, `pytest-results.xml`, `regression-summary.json` |
| Independent collection | 721 tests; guarded, 0 external attempts | `08-collection.log` |
| Full supported matrix | 22/22 jobs exit 0; 144/144 system fixture expectations; 0 external attempts | `09-offline-matrix.log`, `matrix-summary.json`, `matrix/validation.json`, individual logs |
| SCRIPTED/MOCK smoke | 16/16 expected outcomes; 10 COMPLETE, 4 PARTIAL, 1 WAITING, 1 BLOCKED; 1 reroute, 2 revisions | `10-mock-smoke.log`, `mock-smoke-summary.json`, `mock-workflows/` |
| Clean independent clone | Exact commit/hash inventory; 721 passed, 47.440 s JUnit; CLI Mock COMPLETE; 0 attempts | `11-clean-checkout.log`, `clean-checkout-regression.log`, `clean-checkout-summary.json`, `clean-checkout-smoke.log` |
| Report | Eight report sources, PDF and 37-deliverable manifest match; pdfinfo confirms 33 pages | `report-inventory.json`, `12-report-integrity.log`, `deliverables-verification.json` |

Command used: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311_baseline/.venv/bin/python scripts/offline_validate.py pytest -q --junitxml=<new-evidence-path>`; matrix `scripts/run_offline_matrix.py --output <new-directory>`. Guard inspected before execution: strips credentials, blocks external socket/DNS events, allows explicit numeric loopback for local UI tests, verifies protected assets before/after. Every completed guard reports 0 external attempts. Loopback interactions are not external APIs.

Historical references **704 tests**, **721 integrated tests**, **22 matrix jobs** are separate observations. Newly observed 721 matches current reference; no test modified to reach a count. Coordinator raw Mock diagnostics are imperfect: dev rubric 6/28; held_out 1/12. Runner does not enforce perfect rubric scores; no semantic quality improvement is claimed. Research/specialist authored fixture results and system expectations are separately indexed.

## Report draft and deferred requirements

Chapters 1–6, conclusion, references, architecture figures, protocol, human rubric, review PDF and build metadata exist/readable. PDF raw SHA256 `12fb190770a669d40246ec24604abd8cc0bcc4038ca729db3c64272465056d7d` matches build manifest. Không rebuild, không A03 visual/content review. Historical Gemini aggregate: 18 runs, 7 PARTIAL, 11 WAITING, 0 COMPLETE; 39 requests, 104.513 tokens; đây là lịch sử, không có calls mới. Human reviewer sheets vẫn 0 điểm; AI ratings tách riêng.

- Fresh dependency installation chưa được thử. Dùng lại môi trường hiện có; `pip check` chỉ chứng minh installed-package consistency. Optional `requirements-report.txt` yêu cầu Pillow 11.3.0 nhưng môi trường có 12.3.0; ReportLab, Markdown, PyMuPDF chưa cài. B07.2 phải kiểm môi trường mới; không nâng/hạ dependency trong Phase 1.

- Không kiểm live LLM, public search, image generation hay toàn workflow năm vai trò. Mock/scripted fixtures không chứng minh semantic intelligence hoặc chất lượng marketing.

- Original experiment journals/source snapshots từ máy chạy Groq/Gemini chưa nằm đầy đủ trong tracked repository. Aggregate metrics/curated public derivatives còn nguyên; C02 cần lấy originals, không tái tạo giả. Historical metrics ghi git_head ba356af, không đủ xác định toàn dirty source đã chạy.

- Human Evaluation chưa có điểm độc lập: hai templates, 18 rows/file và 0/198 ô điểm mỗi file. AI ratings không được coi là human ratings.

- PDF 33 trang là review draft; chỉ kiểm readable structure/hash/source metadata. Chưa thực hiện A03 hoặc final visual review, không sửa/xuất lại PDF.

- Raw Coordinator Mock rubric pass rate dev 6/28 (21.43%), held_out 1/12 (8.33%). Ba matrix jobs exit 0 theo runner hiện có; không có all-rubric-pass gate trong runner. Các số này được giữ nguyên, không gọi là quality success.

- Security audit là local pattern scan và contextual review, không phải bằng chứng loại trừ mọi dạng secret/PII. Không đọc ignored credential files hoặc in secret values.

- Full original task allocation được user bổ sung trong phiên; acceptance criteria được lưu trong original-task-acceptance.json. Báo cáo audit chưa track được giữ tại workspace gốc, không commit/copy vào source baseline.

## Acceptance gates

| Gate | Status | Evidence (relative to execution directory) |
|---|---|---|
| G01 | PASS | `workspace-inventory.json`, `branch-state.json` |
| G02 | PASS | `original-workspace-before.json`, `before-after-integrity.json` |
| G03 | PASS | `branch-state.json`, `commit-graph.txt` |
| G04 | PASS | `baseline-identity.json` |
| G05 | PASS | `contribution-matrix.md`, `contribution-details.json` |
| G06 | PASS | `protected-assets-verification.json`, `experiment-lock-verification.json`, `deliverables-verification.json` |
| G07 | PASS | `security-audit.json`, `06-security-audit.log` |
| G08 | PASS | `environment.json`, `dependency-snapshot.txt`, `07-environment.log`, `reproducibility-environment.md` |
| G09 | PASS | `08-regression.log`, `pytest-results.xml`, `08-collection.log`, `regression-summary.json` |
| G10 | PASS | `09-offline-matrix.log`, `matrix-summary.json`, `matrix/validation.json` |
| G11 | PASS | `10-mock-smoke.log`, `mock-smoke-summary.json` |
| G12 | PASS | `11-clean-checkout.log`, `clean-checkout-regression.log`, `clean-checkout-summary.json`, `clean-checkout-smoke.log` |
| G13 | PASS | `12-report-integrity.log`, `report-inventory.json`, `deliverables-verification.json` |
| G14 | PASS | `before-after-integrity.json`, `final-git-diff.txt` |
| G15 | PASS | `network-accounting.json`, `matrix/validation.json`, `08-regression.log`, `clean-checkout-regression.log` |
| G16 | PASS | `phase-result.json`, `evidence-manifest.json`, `execution-journal.jsonl`, `evidence-index.md`, `original-task-acceptance.json` |


Mỗi gate có explanation trong `acceptance-gates.json`; final `phase-result.json` và verified `evidence-manifest.json` là kết quả chốt. Không hạ điều kiện gate để có PASS.

## Failure and justified retry

Final pre-checkpoint scan ban đầu exit 1 do synthetic token-shaped test input xuất hiện trong JUnit testcase IDs, ngoài source/history findings đã phân loại. Giữ `15-precheckpoint.log` và `security-audit-precheckpoint-failure.json`. Đã parse XML, đối chiếu exact known fixture và tên security test; chỉ sửa audit-adapter classification, không sửa JUnit/test/application. Chạy lại pre-checkpoint sau thay đổi có căn cứ; kết quả cuối trong `security-audit.json`. Không có regression/matrix/clean-checkout failure.

## Changes, safety and next phase

Chỉ thêm bảy files tại `docs/final-integration/`. Application source, prompts, datasets, historical evidence/PDF không đổi. Original unpublished audit hash được đối chiếu trước/sau; workspace gốc giữ nguyên branch/HEAD/status và contents. Detailed evidence ở `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-01/20261215T103246+0700`, không đưa logs lớn vào Git.

External LLM/tool requests: **0**. Offline external attempts: **0**. Pushes: **0**. Merges: **0**. Destructive Git operations: **0**. Git fetch và local clone chỉ dùng cho synchronization/reproducibility. Local documentation-only checkpoint được tạo sau khi final gate/evidence verification thành công, SHA nằm trong external phase-result.

**B01 có thể bắt đầu từ source `3df9c0dd9d7f93a695e950c2afd8935c8aea12f9`**, hoặc documentation checkpoint có cùng production tree. B01 cần tập trung SYS09 semantic validation/delegation, SYS16 WAITING và excessive clarification, giữ nguyên evidence lịch sử. Live/API cần user authorization riêng; originals phụ thuộc C02 và human ratings phụ thuộc C03/B09. Không thực hiện B01 trong phiên này.

## Evidence index

Execution root `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-01/20261215T103246+0700`; `evidence-index.md` liệt kê mọi artifact, `evidence-manifest.json` có relative paths/raw SHA256/sizes/purposes, `execution-journal.jsonl` có command/time/cwd/exit/duration/expectation/status. Audit adapter scripts được giữ trong `driver/`; không thay application implementation.
