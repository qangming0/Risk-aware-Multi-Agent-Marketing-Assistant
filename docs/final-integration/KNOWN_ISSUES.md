# Known issues and deferred work

## 24/12/2026: lỗi của cách năm agent thấy trong thực nghiệm chính (`83cd552`)

Nguồn: [threeway-20261224](evidence-final/threeway-20261224/README.md). Chưa sửa.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Bộ kiểm tra từ chối câu trả lời thẳng của Coordinator | K754, K729 (giảm giá 25%): nội dung tính đúng nhưng bị từ chối 2 lần, trace chỉ ghi `value_error` | Ghi rõ lý do từ chối, tìm nguyên nhân |
| Chuỗi rỗng trong `constraints` làm hỏng Risk & Cost | K135 | Cân nhắc bỏ qua phần tử rỗng |
| Groq HTTP 400 `json_validate_failed` ở Strategy | K472, lượt giảm ngân sách | Ghi nhận |
| Câu cần so sánh phương án nhưng câu trả lời chỉ có phần rủi ro | Cả 3 lượt tình huống 4 và 3 lượt tình huống 6 | Xem lại cách Coordinator giao việc |
| Risk & Cost lặp lại ý của kế hoạch cũ | K885, dù đã sửa ở `5fcd60c` | Ghi nhận |

## 23/12/2026, tối: lỗi live còn mở trên bản demo (runtime `522a513`, cây mã = `684f011`)

Nguồn: [báo cáo lần 9](evidence-final/live-queries/REPORT-run9-7f0b12c.md) mục 6 và [báo cáo lần 10](evidence-final/live-queries/REPORT-run10-b165fa1-reverted.md). Quan sát nhỏ trên năm yêu cầu với Groq `openai/gpt-oss-120b`, không phải benchmark. Bản vá thử ở lần 10 (`b165fa1`) đã bị hoàn tác bằng `522a513`, nên mọi lỗi lần 9 dưới đây vẫn được coi là còn mở trên bản demo.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Hỏi lại số liệu đã có | Lần 9, yêu cầu 3 (trà sữa): lần chạy lại hỏi giá vốn và giá bán dù tin nhắn đã ghi; lần đầu hỏi chi phí kênh. Qwen hỏi giá bánh mì và giá in | Không demo Live yêu cầu 3; yêu cầu này không có bản ghi ví dụ |
| Câu hỏi ghép sai ngữ pháp | "Bạn có thông tin về chưa xác minh Mục tiêu tăng số đơn cụ thể …" (gpt-oss yêu cầu 3 lượt 1). Lần 10 có dạng khác: "phương án ngân sách chưa có chi phí được cấu trúc" | Ghi nhận |
| Khoản chi bị cộng hai lần | Creative chép khoản chi của Strategy với tên khác; known_total_vnd 16.800.000 cho kế hoạch 8.400.000, nên câu trả lời ghi sai "Tổng chi đang vượt ngân sách" và lượt thành PARTIAL (một lần chạy). Lần chạy lại: 8.000.000 cho kế hoạch 4.000.000 (vẫn trong trần) | Ghi nhận; bản vá lần 10 đã hoàn tác |
| Caption lộ số nội bộ | "nguyên liệu chỉ 15.000 đồng!"; lần chạy lại: "Giá vốn mỗi ly 15.000 đồng … Ngân sách chiến dịch tối đa 12 triệu đồng", kèm câu tiếng Anh thừa | Ghi nhận |
| Giảm ngân sách bằng cách đưa khoản trả tiền về 0 đ | "Tạo video TikTok/Instagram (20 video x 0 đ)" trong khi người làm vẫn là freelancer; kế hoạch để dư phần lớn ngân sách | Ghi nhận |
| Rủi ro chung chung; điều kiện phá giới hạn đã nêu | Rủi ro không dùng số của tin nhắn (yêu cầu 2, 3); điều kiện lặp nguyên văn cách giảm rủi ro. Yêu cầu 2 lần đầu: điều kiện gợi ý "khuyến mãi nhỏ" và "thêm nhân viên" dù ngân sách 0 đồng và chỉ có hai người | Bản ghi yêu cầu 2 lấy từ lần chạy lại, không có lỗi này |
| Qwen (mô hình không được chọn) | Strategy trả nhiều phương án mà không chọn nên Risk & Cost bị chặn; văn bản lẫn chữ nước ngoài | Không dùng Qwen khi demo |
| Kiểm tra tự động của script | "không chi vào thứ người dùng cấm" báo KHÔNG ĐẠT khi kế hoạch không có dòng chi; `agent_failed` không ghi agent "valid" nhưng không xong việc | Chỉ ảnh hưởng script quan sát, không ảnh hưởng app |
| Lần 10 (đã hoàn tác, không còn trên bản demo) | Lượt đổi ngân sách thành PARTIAL; caption có khối "Thông tin quán"; lộ quy tắc 90% ("10.8M hoặc 12M"); dòng tóm tắt "Mới xong một phần" gây hiểu sai | Chỉ ghi lại; xem báo cáo lần 10 mục 6 |


## 23/12/2026: bản demo CaféCrew (runtime `303e64a`, cây mã = `19d5275`)

Nguồn: [quan sát live 23/12](evidence-final/live-cafecrew-20261223/README.md) và kiểm Mock offline. Đây là quan sát nhỏ trên một kịch bản, không phải benchmark.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Research live thường chỉ hoàn thành một phần | Run 6: cả 3/3 lượt đầy đủ PARTIAL, chủ yếu do nghiên cứu PARTIAL | Không sửa trước buổi bảo vệ; nói rõ khi demo |
| Creative bị bộ kiểm tra từ chối | Câu trả lời đầu của Creative thường sai `claim_span`; ở run 7 (bản đã hoàn tác), một lượt bị từ chối cả lần sửa (`user_fact_provenance`) nên thiếu Creative | Giữ validator; không nới lỏng |
| Risk & Cost vẫn REVISION_REQUIRED sau một vòng sửa | Run 7, lượt 2 và 3 (bản đã hoàn tác); run 6 có verdict INSUFFICIENT_INFORMATION ở một lượt | Kết quả PARTIAL được giữ nguyên, không chạy lại |
| Bản ghi dự phòng có điểm yếu nội dung | `best-live-trace-run6-run3.json`: kết quả PARTIAL; giảm giá cho 40 ly mỗi ngày, bằng số khách hiện nay; ngưỡng phi thực tế 0,5 khách mỗi lượt bấm | Luôn nói ba điểm này khi mở bản ghi |
| Hỏi lại số liệu đã có, dự báo chưa ai biết, điều kiện lặp, giảm giá 20% ghi 0 đ | Run 6 (bản đã chốt). Bản sửa `64aed4d` nhắm vào các lỗi này nhưng đã bị hoàn tác | Ghi nhận, không sửa trong bản đã chốt |
| Mock: trả lời "không có số liệu" làm các lượt ngân sách sau hỏi lại | Kiểm offline với `Engine(product_rules=True)`: sau "không có số liệu", lượt 2 triệu lại WAITING | Demo trả lời bằng số (FINAL_DEMO_GUIDE bước 2b) |
| Lỗi cũ "lượt 2 triệu vẫn sinh ảnh" | Không xuất hiện trong giao diện `app_supervisor.py` (product rules chỉ tạo poster sau khi trả lời); vẫn còn trên CLI/Mock lịch sử | Mục 17/12 bên dưới giữ nguyên |
| Slide ngân sách từng dùng ảnh giao diện cũ | Đã chụp lại ngày 24/12/2026, xem [ghi chú](evidence-final/finalization-20261224/NOTES.md) | Đã xong |

## Finalization 17/12/2026 — current open items

Source kiểm: runtime `4e9be3b` (`7486671` + `4e9be3b`); gate chạy lại ở phase 5 trên `b9e7f3f` + thay đổi `default_timeout=30` trong `tests/test_supervisor_ui.py`. Môi trường: **Python 3.14.7**, venv `manual-qa/run-kbuwyv/venv` (cùng venv với evidence của `7486671`). Gate offline: 1014 tests + 4 subtests, 22/22 jobs, 0 external network, 0 live API call. Record: [current-source-verification.json](evidence-final/current-source-verification.json).

| Issue | Evidence/state | Follow-up |
|---|---|---|
| **Lượt 3 (“Đổi ngân sách còn 2 triệu và lập kế hoạch”) vẫn sinh ảnh** | Browser và AppTest Mock: lượt 3 chạy Creative, `image=true`, artifact PNG mới, dù lượt 3 không yêu cầu poster. Nguyên nhân quan sát được: Mock `mock_analysis` (agents.py, historical, không sửa) nối query lượt trước khi câu bắt đầu bằng “đổi/giảm/tăng/…”, nên lượt 3 kế thừa “tạo poster” của lượt 2. Lượt 6 (“Ngân sách marketing … giảm xuống còn 3 triệu”) không có ảnh. Budget/allocation/review identity của lượt 3 vẫn đúng (2M/1.6M/review mới). Chỉ là hành vi routing của Mock fixture; chưa kiểm với model live. | Chưa sửa (không đổi runtime trong finalization). Khi demo: nói rõ ảnh ở lượt 3 là do Mock routing kế thừa yêu cầu poster, không phải yêu cầu mới. [phase1-l5-apptest-summary.json](evidence-final/finalization-20261217/phase1-l5-apptest-summary.json) |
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
