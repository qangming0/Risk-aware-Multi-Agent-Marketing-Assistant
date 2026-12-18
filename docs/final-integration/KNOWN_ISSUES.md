# Known issues and deferred work

## Mock follow-up update — 19/12/2026

Supervisor Mock đã sửa đường tạo ảnh ở lượt tiếp theo: yêu cầu đổi ngân sách và lập kế hoạch không tự tạo lại poster; yêu cầu ảnh mới hoặc cụm “giữ nguyên các yêu cầu” giữ tác vụ ảnh, trừ khi ảnh bị yêu cầu bỏ. Đây là quy tắc nhận diện literal cho Mock, không phải hiểu ngôn ngữ tổng quát hay bằng chứng live. Kết quả browser và gate 17/12 bên dưới là lịch sử trước sửa.

Kiểm thử source hiện tại bằng `scripts/offline_validate.py pytest -q`: 1022 tests và 4 subtests đạt, 0 kết nối mạng ngoài, protected assets được kiểm tra. Đây không phải kết quả 22 jobs hay xác minh browser/live mới.

## Finalization 17/12/2026 — current open items

Source kiểm: runtime `4e9be3b` (`7486671` + `4e9be3b`); gate chạy lại ở phase 5 trên `b9e7f3f` + thay đổi `default_timeout=30` trong `tests/test_supervisor_ui.py`. Môi trường: **Python 3.14.7**, venv `manual-qa/run-kbuwyv/venv` (cùng venv với evidence của `7486671`). Gate offline: 1014 tests + 4 subtests, 22/22 jobs, 0 external network, 0 live API call. Record: [current-source-verification.json](evidence-final/current-source-verification.json).

| Issue | Evidence/state | Follow-up |
|---|---|---|
| **Lượt 3 (“Đổi ngân sách còn 2 triệu và lập kế hoạch”) từng sinh ảnh** | Browser và AppTest Mock ngày 17/12 ghi nhận artifact PNG mới do classifier lịch sử kế thừa yêu cầu poster. Budget/allocation/review identity vẫn đúng (2M/1.6M/review mới). | Đã sửa đường Supervisor Mock ngày 19/12; giữ nguyên [bằng chứng lịch sử](evidence-final/finalization-20261217/phase1-l5-apptest-summary.json). Không suy ra hành vi Live. |
| SYS09 live vẫn PARTIAL trong lịch sử | `4e9be3b` chỉ sửa thông báo lỗi trung thực theo category; nguyên nhân HTTP 400 `json_validate_failed` chưa xác định; không chạy lại live | B01, xem [SYS09_SCHEMA_FAILURE_NOTE.md](SYS09_SCHEMA_FAILURE_NOTE.md) |
| Budget literal guard | `7486671` thêm cú pháp “ngân sách marketing [của tôi] giảm xuống còn …” và “triệu đồng”; vẫn là bounded literal syntax, không phải financial parsing tổng quát | Giữ PARTIAL cho input mơ hồ |
| Report PDF / deck | Deck đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm. 16/16 slide không vỡ layout khi xuất PDF bằng Impress | Nếu nộp hoặc trình chiếu bằng PowerPoint, mở thử và kiểm 16 slide trước |
| ZIP nộp bài không đủ file cho full test suite | `output/submission/CS311_Final_Submission.zip` không chứa các file tracked mà test đọc: 7 file `artifacts/live-*` (6 `usage-final-0001.jsonl` và `live-system-sys02-02/units/f8aaff27….attempt-0001.json`), `docs/development/v0.5.0-live-baseline.json`, `docs/development/v0.5.0-offline-manifest.json` và 171 file trong `evaluation/results/v050-master-offline-20261208{,-02}/`. Giải nén ZIP rồi chạy pytest sẽ có test lỗi; fresh clone của repo thì đủ | Ghi nhận 18/12/2026, chưa sửa. Muốn chạy full test thì dùng repo (clone), không dùng ZIP |

Các mục bên dưới là snapshot lịch sử, giữ nguyên.

None of these issues was fixed during Phase 1. Historical evidence remains unchanged.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| SYS09 Coordinator semantic validation/delegation | Historical boxes[7] semantic-invalid after repair; PARTIAL before specialist delegation | B01 |
| SYS16 WAITING behavior | Gemini Static/Agentic WAITING without useful question; original draft discusses “Không có.” | B01/C04 |
| Excessive clarification | First-turn WAITING and insufficient useful output; Mock diagnostic rubric imperfect | B01/C04 |
| Structured output/repair failures | Specialist/provider schema, validation, context and repair failure records remain | B02 |
| Creative grounding limitations | Representative regex/claim matching; undeclared image facts, paraphrase/entailment/source quality not established | B03 |
| Full five-agent live workflow | Not independently demonstrated; caption-only success cannot establish all roles/support/revision | B04 |
| External public search | Local/simulated sources do not verify Tavily network retrieval | B05 |
| Original experiment evidence | Tracked summaries/metrics/locks do not contain full original manifests/journals/source snapshots | C02 |
| Independent human evaluation | Reviewer A and B each have 18 rows, 0 filled score cells; AI ratings separate | C03/B09 |
| UI current acceptance | Historical Mock screenshots/browser QA exist; Phase 1 UI tests only | B06 |
| Report submission readiness | 33-page historical PDF draft, final content/format/reference/human data/A03 pending | C05–C07/A03 |
| Fresh environment and optional pins | No fresh install. Core/dev/UI suitable; report pins differ or packages missing | B07.2/C07 |

- Fresh dependency installation chưa được thử. Dùng lại môi trường hiện có; `pip check` chỉ chứng minh installed-package consistency. Optional `requirements-report.txt` yêu cầu Pillow 11.3.0 nhưng môi trường có 12.3.0; ReportLab, Markdown, PyMuPDF chưa cài. B07.2 phải kiểm môi trường mới; không nâng/hạ dependency trong Phase 1.

- Không kiểm live LLM, public search, image generation hay toàn workflow năm vai trò. Mock/scripted fixtures không chứng minh semantic intelligence hoặc chất lượng marketing.

- Original experiment journals/source snapshots từ máy chạy Groq/Gemini chưa nằm đầy đủ trong tracked repository. Aggregate metrics/curated public derivatives còn nguyên; C02 cần lấy originals, không tái tạo giả. Historical metrics ghi git_head ba356af, không đủ xác định toàn dirty source đã chạy.

- Human Evaluation chưa có điểm độc lập: hai templates, 18 rows/file và 0/198 ô điểm mỗi file. AI ratings không được coi là human ratings.

- PDF 33 trang là review draft; chỉ kiểm readable structure/hash/source metadata. Chưa thực hiện A03 hoặc final visual review, không sửa/xuất lại PDF.

- Raw Coordinator Mock rubric pass rate dev 6/28 (21.43%), held_out 1/12 (8.33%). Ba matrix jobs exit 0 theo runner hiện có; không có all-rubric-pass gate trong runner. Các số này được giữ nguyên, không gọi là quality success.

- Security audit là local pattern scan và contextual review, không phải bằng chứng loại trừ mọi dạng secret/PII. Không đọc ignored credential files hoặc in secret values.

- Full original task allocation được user bổ sung trong phiên; acceptance criteria được lưu trong original-task-acceptance.json. Báo cáo audit chưa track được giữ tại workspace gốc, không commit/copy vào source baseline.

## Phase 2 — scope of newly verified improvements

Offline contract guards now reject known meaningless clarification, repeat requests for explicitly supplied named blocking facts, and conflicting current typed budget/facts; optional/promoted budget graph checks and post-promotion independent review are covered. 760 tests/22 jobs/19 scripted workflows pass before candidate checkout. These facts do not retroactively resolve historical live failures.

Still unresolved: semantic excessive clarification, arbitrary latest free-text budget/constraint interpretation, stale free-text assumption relevance, aliases, question specificity beyond syntax, live guided-v2 effectiveness, complete live five-role collaboration and public search. SYS16 original raw Gemini Analysis is missing; exact cause of its displayed “Không có.” cannot be proved from derivatives. B01 LIVE_VERIFICATION_PENDING. Independent human evaluation, original experiment packaging and submission-ready PDF remain later tasks. Fresh dependency installation and optional report-build package gaps unchanged. Final candidate clean-checkout/publication verdict is external postcommit evidence.

## Phase 3 — Specialist Contracts & Reliability (20261215T114204+0700)

No live intelligence/provider compatibility/search/image or human semantic ratings verified. Unknown original Gemini journals/source snapshots remain C02. Historical legacy experiments intentionally retain post-provider contextual rejection; current app legacy and role-decision paths differ. Exact-copy annotations do not prove semantic independence. Grounding gaps explicitly assigned to Phase 4. Fresh install/report rebuild remain B07.2/C07.

## Phase 4 — Grounding & Hallucination Mitigation (20261215T121216+0700)

No live intelligence/provider compatibility/search/image or human semantic ratings verified. Unknown original Gemini journals/source snapshots remain C02. Grounding checks cover documented structural/literal/pattern cases only; paraphrase/entailment, subtle unmarked semantic claims, arbitrary free-text updates and factual truth remain unverified. Fresh install/report rebuild remain B07.2/C07.

## Phase5A — External tools (20261215T142616+0700)

Tavily/Groq credentials absent in checked project configuration; no current provider/model/account access confirmed. Source metadata/URL syntax is not truth/freshness/semantic entailment; frozen Research does not propagate adapter update metadata. Semantic prompt injection and Phase4 grounding limitations remain. App direct execution uses per-turn limits, not persistent experiment authorization; use approved controlled runner for pilot.

## Phase5B — approved Tavily-only pilot

All4 Tavily sources lacked publication/update metadata; commercial/self-reported evidence not causal/credible by default. Groq key not recovered (only known synthetic tests); no model/account access or live collaboration verified.

## Phase6A — offline live readiness

Organization throughput1000RPM/250000TPM/500000RPD/TPD no limit is user-confirmed, not spending permission; Project/Billing/model access/Groq key still require confirmation. Stub completeness is not actual decision quality/collaboration. Source-date/credibility/grounding limitations persist.
