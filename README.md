# CS311 — Risk-aware Multi-Agent Marketing Assistant

Prototype tư vấn marketing tiếng Việt cho quán cà phê/F&B, phục vụ nghiên cứu **AI Agent coordination, decision-making và collaboration**. Không tự đăng bài, chạy quảng cáo, thanh toán hoặc liên hệ khách hàng. Không có bằng chứng hiệu quả kinh doanh hay Agentic superiority.

Kiến trúc hiện hành: **Lightweight Supervisor-based Multi-Agent System with Bounded Collaboration**. Coordinator chọn công việc bằng `CoordinatorDecisionV2`; Python tạo canonical Analysis, lập lịch, tính ngân sách và kiểm invariants. Không có Agent thứ sáu hoặc graph tùy ý do model sinh.

| Vai trò | Trách nhiệm |
|---|---|
| Coordinator | Intent/scope, selected tasks, information needs và assumptions |
| Research | Evidence collection/assessment, references và handoff |
| Strategy | Proposal, alternatives và allocation |
| Risk & Cost | Independent review của đúng proposal, critique và correction |
| Creative | Content/image brief, placeholders và uncertainty |

Chỉ chạy vai trò phù hợp. Một Research support round, một revision/re-review và một structured repair mỗi logical call; không recursive delegation, transport retry hay provider fallback trong Supervisor. Unknown cost không là zero; approval gắn với proposal identity. DIRECT provisional giữ PARTIAL mà không promote specialist.

## Cài đặt và chạy Mock

Khuyến nghị Python **3.11+** cho một setup dùng cả ứng dụng và tooling tùy chọn; ứng dụng khai báo Python3.10+. Node/npm không cần cho CLI/Streamlit. Chưa kiểm một fresh installation trong consolidation; dùng dependency manifests, không suy từ version mới nhất.

```bash
git clone --branch feature/final-integration https://github.com/qangming0/Risk-aware-Multi-Agent-Marketing-Assistant.git
cd Risk-aware-Multi-Agent-Marketing-Assistant
git rev-parse HEAD
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
.venv/bin/python -m streamlit run app_supervisor.py --browser.gatherUsageStats=false
```

Windows: dùng `py -3 -m venv .venv` và `.venv\Scripts\python.exe` thay interpreter trên. Đối chiếu SHA checkout với final publication record trước khi tái lập. Không cần `.env` hoặc API key cho Mock.

Giữ UI ở **Mock (không API)**. Dữ liệu, ảnh và routing Mock là fixtures/rules; không là live intelligence. CLI interactive:

```bash
.venv/bin/python cli.py --coordinator-interface supervisor-v2 --json
```

Nhập lần lượt: `Lập kế hoạch marketing ngân sách 5 triệu và tạo poster`; `Đổi ngân sách còn 2 triệu và lập kế hoạch`; `Lập kế hoạch marketing ngân sách 0 đồng`; sau đó `exit`. Kiểm cap/allocation/review mới và tải execution JSON/PNG. Literal budget rõ ràng ưu tiên history,zero khác None;input mơ hồ giữ PARTIAL và yêu cầu một cap duy nhất. Đây không phải financial language parser tổng quát.

## Entry points, cấu hình và an toàn

- Product: `cli.py` và **`app_supervisor.py`**; provider factory chọn supervisor-v2.
- Historical: `app.py`, bare `Engine()`/provider constructors và `--coordinator-interface guided-v2|historical` vẫn có để tái lập baseline. Không đổi default historical evaluation để làm đẹp outcomes.
- Live là thao tác chủ ý (`--live` hoặc Live radio), có thể phát sinh phí. Không bật trong demo này. Đề xuất hiện tại **chưa được phê duyệt**: [live validation proposal](docs/final-integration/FINAL_LIVE_VALIDATION_PROPOSAL.md).
- Project **không auto-load `.env`**. `.env.example` chỉ là template biến shell;không commit credentials. `LLM_PROVIDER` hỗ trợ mock/openai/groq/gemini;live adapters đọc `<PROVIDER>_API_KEY`, `<PROVIDER>_MODEL`. Ngoài ra có `TAVILY_API_KEY`, `OPENAI_IMAGE_MODEL`, `OPENAI_SCHEMA_ENFORCEMENT` cho OpenAI. Không có provider fallback.
- Default controls:32logical decisions,48provider attempts,4000completion tokens/request,180giây cooperative deadline,48000payload characters. Supervisor clamps support/revision/reassessment/retry;trần phần mềm không là organization billing cap và không hủy được request đang chạy.
- Conversation state/evidence cache chỉ trong session,không phải durable memory. New conversation reset xóa state hiện tại. Hạ tầng evaluation có persistent quota ledger riêng.

## Tests và evaluation

```bash
.venv/bin/python scripts/offline_validate.py pytest -q
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-matrix-new-directory
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration agentic --coordinator-interface supervisor-v2 --protocol matched --split all --output /tmp/cs311-supervisor-new-directory
```

Output directory phải mới. Offline wrapper loại credentials,chặn external sockets/DNS và kiểm protected manifest. Canonical matrix có historical fixtures và all regression/report tests. Consolidation chạy một final canonical matrix sau khi source ổn định;exact source/count/results nằm trong [current index](docs/final-integration/README.md). Không chạy lặp chỉ để có kết quả đẹp.

Single giữ SingleDecision;Static và Agentic có thể dùng cùng compact interface,inputs và resource ceilings;Static tắt dynamic collaboration theo protocol. Fixture passes,mechanism counts và semantic quality là các lớp khác nhau. Mẫu dev/held-out đã được tác giả quan sát,không coi là blind benchmark. Xem [system evaluation](evaluation/system/README.md),[specialists](evaluation/agents/README.md),[live harness](evaluation/live/README.md).

## Repository và tài liệu

| Vị trí | Mục đích |
|---|---|
| `marketing_team/`, `ui/` | Production Engine/contracts/roles/presentation |
| `evaluation/`, `tests/` | Canonical protocols,fixtures,identity/accounting và regressions |
| `docs/final-integration/README.md` | Index hiện hành:setup,evidence,human gates,proposal |
| `docs/report/`, `output/pdf/` | Academic sources và PDF/build metadata |
| `output/presentation/`, `output/evaluation/` | Editable deck/source-layout preview,response-only re-evaluation form |
| `output/submission/` | Review ZIP,per-file checksum manifest và archive verification |
| `scripts/` | Validation/report/figure/presentation/package tooling |
| `docs/releases/`, `docs/development/`, historical handovers | Dated evidence;không phải hướng dẫn product hiện hành |
| `.agents/`, `.taste-skill/`, `.hallmark/`, `skills-lock.json` | Vendor design tooling, không cần cho app; từ 18/12/2026 không còn track (bản lưu local ngoài repo). `package.json`/`package-lock.json` vẫn track vì `scripts/capture-ui.mjs` cần Playwright |
| `artifacts/` | Phần lớn local ignored evidence/ledger/build logs;vài tracked files là historical research evidence,không phải cache để xóa |

[Demo/defense guide](docs/final-integration/FINAL_DEMO_GUIDE.md),[28Q&A](docs/final-integration/DEFENSE_QA.md),[build reproducibility](docs/final-integration/BUILD_REPRODUCIBILITY.md). Optional builds dùng `requirements-deliverables.txt` riêng;Task C có pin lịch sử trong `requirements-task-c.txt`,không thay pin đó bằng version mới.

## Evidence và giới hạn

- Historical C Supervisor experiment dùng runtime9061450:18runs,11execution-completed,2COMPLETE/13PARTIAL/3WAITING,60requests,16repairs,143164tokens. Không gán cho source consolidated.
- 391/393 human scores ở mức tối đa,kể cả error-only outputs:không hỗ trợ ranking đáng tin. Genuine calibrated re-evaluation vẫn HUMAN_REQUIRED;không dùng AI thay người chấm.
- Raw C archive chưa có trong các project artifact locations đã kiểm:NOT_AVAILABLE. Có summary/forms và transfer manifest;không dựng archive thay thế.
- Evidence IDs hợp lệ không chứng minh entailment,freshness hay credibility. Cached real leads và synthetic fixtures được ghi riêng;không claim fresh web-search quality từ local cache.
- Editable PPTX có text/layout và chart assets;PDF hiện là source-layout preview. PPTX đã render bằng LibreOffice Impress 24.2.7 (16/16 slide không vỡ layout), PowerPoint chưa kiểm.
- Gate lịch sử (17/12/2026, runtime `4e9be3b`, chạy lại sau khi thêm `default_timeout=30` cho AppTest trong `tests/test_supervisor_ui.py`; Python 3.14.7, offline): 1014 tests + 4 subtests, 22/22 jobs, 0 external network, 0 live API call. Bản Mock hiện tại đã sửa việc tự tạo lại ảnh ở lượt đổi ngân sách; quy tắc nhận diện vẫn có giới hạn và không áp dụng cho Live. SYS09 live chưa chạy lại: xem [KNOWN_ISSUES](docs/final-integration/KNOWN_ISSUES.md) và [SYS09 note](docs/final-integration/SYS09_SCHEMA_FAILURE_NOTE.md).
- Software gates không là intelligence metrics. Human acceptance,main merge và official release/tag cần quyết định riêng.

Lịch sử README trước consolidation có thể phục hồi từ local recovery ref `recovery/pre-consolidation-560bb90` hoặc commit560bb905110e440767afc7911adbe3c0146b2cbe;không sao chép lại các release chapters vào hướng dẫn hiện hành.
