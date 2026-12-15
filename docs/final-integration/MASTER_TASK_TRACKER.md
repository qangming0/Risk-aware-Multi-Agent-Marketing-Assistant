# Master task tracker — 19 original tasks

Original acceptance criteria supplied by user during this execution; condensed faithfully in `original-task-acceptance.json`. Historical progress is distinct from newly verified Phase 1 findings. No later task is marked complete from offline tests. Hours are original planning estimates, not measured work. Original push/live instructions are acceptance criteria for the project, not authorization to execute them now.

| Task | Original deliverable / acceptance criterion | Historical state | Newly verified B07.1 | Remaining acceptance / next action |
|---|---|---|---|---|
| A01 — Bàn giao source | Hai thành viên còn lại có thể clone repository và tiếp tục làm việc trên cùng implementation đã audit; không bắt buộc commit toàn bộ 944 files. | Historical handover + tracked packaging | Clean clone có đủ tracked source và regression assets; remote branch ancestry verified. | Không push trong Phase 1; giữ unpublished audit/local originals. |
| A02 — System Architecture | Có nội dung chương kiến trúc và sơ đồ hoàn chỉnh, được bàn giao dưới dạng có thể đưa trực tiếp vào báo cáo cuối kỳ. | Chapter 3 và architecture figures đã bàn giao | Sources/readability/hash verified; không viết lại chapter. | Đối chiếu source cuối trước nộp; không coi Phase 1 là final scholarly review. |
| A03 — Final review | Gửi danh sách nhận xét cuối cùng sau khi đọc PDF và đối chiếu claims với evidence; thành viên phụ trách sửa code/báo cáo và xuất lại PDF. | PENDING_EXTERNAL_DEPENDENCY | Checklist tồn tại; PDF hiện là draft. | Review near-final PDF và gửi findings; chưa làm. |
| B01 — Coordinator reliability | Coordinator xử lý marketing plan, ngân sách, yêu cầu phức hợp và clarification; có regression tests và bằng chứng live phù hợp. | Partial; SYS09/SYS16 unresolved | Regression pass, raw Mock rubric thấp; không sửa behavior. | Replay root causes, minimal fixes, tests và authorized live evidence. |
| B02 — Specialist contracts | Specialists xử lý typed decisions hợp lệ; các failure modes quan trọng được ghi nhận và kiểm thử. | Implementation/repair tests present; live incomplete | Typed fixtures/regression preserved. | Lập failure→fix→provider matrix và bounded authorized live verification. |
| B03 — Grounding | Regression tests cho invented business facts, unsupported claims và missing information; ghi rõ hallucination chưa phát hiện được. | Representative filters present; coverage limited | Existing tests preserved; không thêm guards/prompts. | Invented facts/unsupported claims/missing info regressions; nêu limits. |
| B04 — Live collaboration | Ít nhất một live trace qua năm logical agents khi phù hợp, cùng support và revision; nếu không hoàn tất phải bàn giao root cause và kết quả thực tế, không dùng Mock giả live. | No verified full five-role success | Mock support/revision observed; không phải live evidence. | Authorized five-role appropriate trace + support/revision hoặc root cause thực. |
| B05 — External tools | Research sử dụng nguồn thật trong tình huống được kiểm soát; image capability và giới hạn provider được mô tả trung thực. | Adapters/fallback present; public search unverified | Local scripted search only, zero external tool APIs. | Controlled real search/provenance/freshness; truthful image capability/fallback. |
| B06 — UI/demo | UI chạy tình huống đại diện, hiển thị đúng agent đã chạy, yêu cầu hỗ trợ, revision và kết quả cuối. | Historical Mock browser QA exists | UI tests nằm trong 721 pass; không fresh browser campaign. | Source-aligned representative UI states, feedback, trace downloads. |
| B07 — Integration/source completion | Repository cuối có thể clone, cài đặt và chạy theo tài liệu; không có API keys/private artifacts; kiểm fresh installation, README, dependencies, version và execution changes. | Inherited integrated Member 3 tip | B07.1 verified; fresh install/report dependencies chưa thử. | B07.2 fresh install, README/version/dependencies và final integration. |
| B08 — AI Agent Design chapter | Chương AI Agent Design hoàn chỉnh, có sơ đồ hoặc ví dụ đầu ra thực tế, phù hợp implementation cuối. | Chapter 4/figure delivered | Presence/hash preserved; current-final alignment not reviewed. | Sync final implementation, contracts, grounding limits and examples. |
| B09 — Secondary ratings | Bộ secondary ratings độc lập và nhận xét kỹ thuật để giảm phụ thuộc một reviewer. | No independent scores | Secondary template tồn tại, 0 filled cells. | Human secondary ratings/notes; overlap ≥5/18 per later audit. |
| C01 — Experimental protocol | Experimental protocol bằng văn bản được cố định trước thực nghiệm chính thức. | Protocol/rubric/locks delivered | 12 portable lock identities match; historical protocol preserved. | Map revisions 42→18, caps 12/8→8/6 and Groq→Gemini without overwriting. |
| C02 — Official experiments | Kết quả thực nghiệm thật có thể tái lập: outputs, traces, token usage, latency, failures, source identity, configuration; giữ kết quả tốt và xấu. | 144 offline and 18 Gemini aggregate records | Tracked outputs/locks preserved; original journals/source snapshot incomplete. | Recover/sanitize originals and reproduce tables; retain failures; no reconstruction now. |
| C03 — Human evaluation | Human ratings hoàn chỉnh cùng lý do; không để semantic_quality=null cho toàn bộ kết quả chính; không thay bằng AI ratings. | 18 AI ratings separate; human pending | Two templates ×18 rows; all ratings null. | Humans score independently, retain reasons, compute agreement after real ratings. |
| C04 — Results analysis | Bảng, biểu đồ và phân tích trace/failure/trade-offs có căn cứ; không khẳng định multi-agent tốt hơn nếu không có bằng chứng. | Existing tables/charts/limitations | Presence/integrity only; no new quality conclusions. | Validate original traces and human results, analyze WAITING/resources/grounding. |
| C05 — Related Work | Introduction, Problem Statement, Related Work có trích dẫn nguồn thật và bibliography thống nhất; ưu tiên nguồn liên quan hơn số lượng. | Intro/Related Work + six references present | Readability/hashes verified; references not browsed or academically verified. | Check each claim against real primary sources; coherent bibliography. |
| C06 — Research chapters | Đầy đủ Methodology, Results, Discussion, threats to validity, limitations, conclusion, future work; phân biệt offline tests và live LLM. | Methodology/Results/Discussion/Conclusion draft | Sources preserved; distinguishes offline/live and AI/human. | Update after technical acceptance and human scores; validity/limitations. |
| C07 — Final report/PDF | Source báo cáo và PDF cuối sẵn sàng nộp, định dạng/references/mục lục/abstract được kiểm; tiếp nhận final review. | 33-page review PDF built historically | PDF/source hashes + structural readability match; no rebuild. | Finish human data/formatting/identity and A03 feedback; final ready-to-submit PDF. |

## Additional implementation checkpoints

| Checkpoint | State | Required exit condition |
|---|---|---|
| B07.1 Integration baseline | COMPLETE after final evidence seal | All G01–G16 pass; source immutable; doc-only local checkpoint |
| B01 | NOT_EXECUTED_THIS_PHASE | Coordinator xử lý marketing plan, ngân sách, yêu cầu phức hợp và clarification; có regression tests và bằng chứng live phù hợp. |
| B02 | NOT_EXECUTED_THIS_PHASE | Specialists xử lý typed decisions hợp lệ; các failure modes quan trọng được ghi nhận và kiểm thử. |
| B03 | NOT_EXECUTED_THIS_PHASE | Regression tests cho invented business facts, unsupported claims và missing information; ghi rõ hallucination chưa phát hiện được. |
| B05 | NOT_EXECUTED_THIS_PHASE | Research sử dụng nguồn thật trong tình huống được kiểm soát; image capability và giới hạn provider được mô tả trung thực. |
| B04 | NOT_EXECUTED_THIS_PHASE | Ít nhất một live trace qua năm logical agents khi phù hợp, cùng support và revision; nếu không hoàn tất phải bàn giao root cause và kết quả thực tế, không dùng Mock giả live. |
| B06 | NOT_EXECUTED_THIS_PHASE | UI chạy tình huống đại diện, hiển thị đúng agent đã chạy, yêu cầu hỗ trợ, revision và kết quả cuối. |
| B07.2 Final integration | NOT_EXECUTED_THIS_PHASE | Fresh environment installation, final source/docs/UI/dependencies/security checks after technical changes |
| C02–C07 Experiments/report completion | NOT_EXECUTED_THIS_PHASE | Recover originals, real human ratings, evidence-based analysis, source-consistent final PDF |
| A03 Final review | NOT_EXECUTED_THIS_PHASE | Read near-final PDF and issue review findings |

Overall project remains incomplete. Full live collaboration, public search, independent human evaluation and submission-ready report remain unresolved.

## Phase 2 verification update — 20261215T105429+0700

Original acceptance criteria and historical progress above remain unchanged.

| Checkpoint | Newly observed state | Remaining original acceptance |
|---|---|---|
| Phase 1 publication | VERIFIED_REMOTE at `359cf124c293fdb42769d7a4f86a04cf8883dc44` | Published only integration branch; main/member refs unchanged |
| B01 implementation | COMPLETE within documented offline contract scope | LLM semantic intent/question necessity and raw text context still require real evidence |
| B01 offline verification | 760 tests, 22/22 matrix jobs, 144/144 system expectations, 19/19 scripted workflows | Exact-candidate G21 and publication status recorded after commit in external phase-result.json |
| B01 live verification | LIVE_VERIFICATION_PENDING | Authorized raw Analysis/repair/delegation evidence; original SYS09/SYS16 scope not claimed resolved live |
| B01 final original deliverable | NOT COMPLETE | Regression success does not replace required live evidence |
| B02 / Phase 3 | NOT_EXECUTED | Begin only from accepted published candidate after G21 passes |

Protected originals, independent human ratings, external tools, final UI acceptance, fresh install and final report remain assigned to their original later tasks.

## Phase 3 — Specialist Contracts & Reliability (20261215T114204+0700)

Original 19 task criteria above remain unchanged. B02 implementation and demonstrated offline contract scope verified: 799 tests, full matrix and scripted workflows. Exact-candidate acceptance/publication is postcommit external evidence. B02 original live deliverable remains LIVE_VERIFICATION_PENDING; do not mark B01/B02/B03 live acceptance complete. Phase 4 starts only after accepted/published/sealed Phase 3.

## Phase 4 — Grounding & Hallucination Mitigation (20261215T121216+0700)

Original 19 task criteria above remain unchanged. B03 implementation and demonstrated offline contract scope verified: 856 tests, full matrix and scripted workflows. Exact-candidate acceptance/publication is postcommit external evidence. B03 original live deliverable remains LIVE_VERIFICATION_PENDING; do not mark B01/B02/B03 live acceptance complete. B03 original regression deliverable may be accepted only within documented cases; no general hallucination-elimination claim. Phase 5 not executed.

## Phase5A — External tools (20261215T142616+0700)

B05 external-tool implementation/offline verification: 925 tests,22/22 matrix,19/19 comparable scripted workflows. Final accepted SHA is postcommit external evidence. B05 remains LIVE_VERIFICATION_PENDING; Phase5B awaits exact user approval. B01–B04 live status unchanged. Phase6/7/9 not executed. Original19 task criteria retained.
