# CS311 — Risk-Aware Multi-Agent Marketing Assistant

v0.4.1 — Coordinator Query Intelligence and Evaluation • Python 3.10+ • Advisory-only • Coffee-shop domain

Hệ thống hỗ trợ nghiên cứu, phân tích, tư vấn và tạo sản phẩm marketing nháp. Không đăng bài, chạy quảng cáo, thanh toán, gửi tin nhắn hoặc thực thi chiến dịch thực tế. Đây là baseline để phát triển dần, không phải sản phẩm hoàn chỉnh.

v0.4.1 bổ sung 40 ca đánh giá tiếng Việt (28 development, 12 held-out), runner độc lập cho Coordinator, giới hạn API và telemetry, cùng prompt làm rõ mục tiêu, phủ định, mức độ quan trọng và ngữ cảnh. Xem [hướng dẫn đánh giá](evaluation/README.md) và [kết quả thực tế](docs/releases/v0.4.1.md). Kết quả mock không chứng minh độ chính xác LLM; chưa có kết quả live nếu thiếu credentials.

Giữ nguyên reliability của [v0.4.0](docs/releases/v0.4.0.md), 5 agent, 8 Requirement Boxes, 4 mức necessity, Decision Model tuần tự và UI đã đóng băng.

## 1. Chạy nhanh (không API key)

Mở terminal tại thư mục dự án:

```bash
python -m venv .venv
```

Kích hoạt môi trường: Windows PowerShell: `.\.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python cli.py "Lập kế hoạch marketing ngân sách 5 triệu và tạo poster"
```

Chạy hội thoại nhiều lượt: `python cli.py`. Xuất trạng thái JSON: `python cli.py --json "Viết caption giới thiệu cà phê muối"`.

**Mock mặc định**: phân tích query theo từ khóa/fixture, phản hồi mô phỏng, dữ liệu search tổng hợp không phải nguồn thị trường thật, ảnh placeholder tạo bằng Pillow (không phải ảnh AI). Dùng để kiểm tra điều phối và demo cơ chế, không dùng để chứng minh năng lực LLM hoặc chất lượng marketing. Các Agent chỉ sử dụng LLM trong chế độ live.

## 2. Giao diện Streamlit (tùy chọn)

```bash
python -m pip install -r requirements-ui.txt
python -m streamlit run app.py
```

Hiển thị chat, 8 Requirement Box, trạng thái, nhật ký thực tế của engine sau từng lượt xử lý, hình ảnh nháp và nút tải JSON. Chưa streaming trạng thái trong lúc xử lý. Tùy chọn RECOMMENDED bật/tắt việc thực thi nhu cầu bổ trợ; mặc định bỏ qua, trừ dependency bắt buộc được nâng lên REQUIRED.

Giao diện workspace dùng Streamlit 1.49+: hội thoại ở vùng chính, đội ngũ và cấu hình phiên ở sidebar, chi tiết lượt xử lý trong ba tab Yêu cầu / Tiến trình / Sản phẩm. Mỗi Requirement Box tách mức độ cần thiết khỏi trạng thái thực thi; mở từng dòng để xem mục tiêu, lý do và dependency. Tab Tiến trình có timeline và nhật ký gốc; tab Sản phẩm có kết quả agent, ảnh nháp và tải ảnh. Chế độ Mock/Live, trạng thái hội thoại và engine giữ nguyên.

Kiểm tra UI và chụp ứng dụng thật bằng Playwright + Chrome đã cài:

```bash
python -m pip install -r requirements-ui.txt -r requirements-dev.txt
python -m pytest -q
node scripts/capture-ui.mjs --before
node scripts/capture-ui.mjs
```

Ảnh được lưu trong `docs/ui-review/before/` và `docs/ui-review/after/`. Script tự chạy Streamlit; nếu đã có server, dùng `--url http://127.0.0.1:8501`. Bản UI gốc chỉ dùng để so sánh tại `docs/ui-review/app.before.py`. Kết quả kiểm tra và giới hạn môi trường được ghi trong `docs/ui-review/review.md`.

## 3. Chế độ Live (API thật)

Đặt biến môi trường trong terminal (không commit key). `.env.example` chỉ là mẫu, ứng dụng không tự đọc file `.env`.

PowerShell:

```powershell
$env:OPENAI_API_KEY="your-key"
$env:TAVILY_API_KEY="your-key"
python cli.py --live "Viết caption giới thiệu cà phê muối"
```

macOS/Linux:

```bash
export OPENAI_API_KEY='your-key'
export TAVILY_API_KEY='your-key'
python cli.py --live 'Viết caption giới thiệu cà phê muối'
```

Live mặc định dùng OpenAI khi chưa đặt `LLM_PROVIDER`; cấu hình OpenAI hiện có vẫn được giữ. Có thể thay model bằng `OPENAI_MODEL` và `OPENAI_IMAGE_MODEL`. Live dùng strict JSON Schema và Pydantic/semantic validation, tối đa một lần sửa đầu ra. `OPENAI_SCHEMA_ENFORCEMENT=false` chỉ chọn legacy JSON mode cho OpenAI. API có thể phát sinh phí sử dụng dịch vụ AI, khác với ngân sách marketing của người dùng. Tavily chỉ cần key khi nghiên cứu. Nếu sử dụng UI, đặt biến trước khi chạy Streamlit rồi chọn Live.

Groq Cloud (không cần OpenAI credits):

```bash
export LLM_PROVIDER=groq
export GROQ_MODEL=openai/gpt-oss-120b
read -rsp 'Groq API key: ' GROQ_API_KEY
export GROQ_API_KEY
python cli.py --live 'Viết caption giới thiệu cà phê muối'
```

`GROQ_API_KEY` chỉ gửi tới `https://api.groq.com/openai/v1`; `OPENAI_API_KEY` chỉ dùng cho OpenAI. Không tự chuyển nhà cung cấp khi lỗi. `LLM_PROVIDER=mock` chọn fixture; CLI không có `--live` và lựa chọn Mock trên UI vẫn chạy offline. Groq dùng lại transport, strict schema, validation và repair của OpenAI-compatible adapter; không thêm dependency. Groq không tạo ảnh: yêu cầu ảnh báo lỗi an toàn, không gọi OpenAI thay thế. Research vẫn cần Tavily riêng và tuân theo hạn mức/tính phí của dịch vụ đó. Coordinator evaluation không gọi search hoặc image.

HTTP 429 dừng provider trong lượt chạy; không tự retry hoặc ngủ. `Retry-After` được lưu dưới dạng số giây; chờ ít nhất khoảng này trước khi chạy lại, và chờ quota reset nếu hết hạn mức ngày. Báo cáo chỉ lưu nhóm lỗi, HTTP status và thời gian chờ, không lưu key hoặc raw error body. Hạn mức tùy tài khoản; free-tier không được bảo đảm chỉ bằng cấu hình ứng dụng. Xem [lệnh smoke test và đánh giá có giới hạn](evaluation/README.md#groq-cloud).

**Chưa gọi thử API thật hoặc chạy UI Streamlit trong môi trường tạo baseline**. Adapter live đã kiểm thử bằng stub; cần xác minh model, API credentials, response shape, latency và giá khi tích hợp. Không tự chuyển live sang mock khi API lỗi. Không nhập thông tin cá nhân hoặc bí mật kinh doanh thực vào demo.

## 4. Architecture

```text
User → Coordinator (query analysis)
         ↓
      8 Requirement Boxes (4 necessity statuses)
         ↓
      Rule-based Decision Model + Guardrails
         ↓
      Research / Strategy / Creative / Risk & Cost
         ↓
      AgentResult → feedback → re-route / revise
         ↓
      Coordinator response + validation + trace
```

5 Agents: Coordinator, Research, Strategy, Creative, Risk & Cost. Decision Model là code Python, không phải Agent thứ sáu và không có LLM độc lập. Agent nhận task qua objective, constraints, dependencies và thông tin liên quan. Một engine tuần tự trong cùng process thay vì message broker hoặc hệ phân tán.

8 boxes: research, strategy, content, image, risk, cost, clarification, direct_response. 4 trạng thái: REQUIRED, RECOMMENDED, NOT_NEEDED, UNDETERMINED. Necessity tách khỏi execution status. Hệ thống có thể chọn các box khác nhau theo query. REQUIRED bị thiếu kết quả sẽ khiến lượt yêu cầu PARTIAL, không coi là phương án đã duyệt. UNDETERMINED chỉ được nâng lên khi có nhu cầu mới/feedback, không tự động gọi Agent. Content/Image hoặc Risk/Cost cùng dependency có thể được gộp.

Risk gate: Coordinator đánh dấu rủi ro đáng kể; engine kích hoạt Risk/Cost khi có kế hoạch phân bổ ngân sách/structured cost items. Kiểm tra tổng chi bằng Python. Nếu vượt ngân sách, yêu cầu Strategy sửa và đánh giá lại. Không có hành động thực thi chiến dịch.

## 5. Source tree

```text
cs311_baseline/
  cli.py                    # CLI demo
  app.py                    # Streamlit UI (optional)
  marketing_team/
    models.py               # Pydantic contracts, state, enums
    agents.py               # Coordinator instructions, specialist prompts, mock fixtures
    engine.py               # routing, dependencies, feedback, validation, event trace
    providers.py            # mock and real API adapters
    policy.py               # tool permissions, limits, redaction
  tests/test_engine.py      # automated acceptance checks
  requirements.txt
  requirements-ui.txt
  requirements-dev.txt
  .env.example
  README.md
```

## 6. Demo cases

| Query | Expected routing/behavior in mock |
|---|---|
| Viết caption giới thiệu cà phê muối | Creative only |
| Nghiên cứu thị trường cà phê | Research + fixture source |
| Lập kế hoạch marketing ngân sách 5 triệu và tạo poster | Strategy → Risk/Cost → revision → Risk/Cost → Creative |
| Lập kế hoạch marketing khi thiếu bằng chứng | Strategy → request support → Research → Strategy |
| Giảm giá 70% có bị lỗ không? | Risk/Cost, conditional answer; missing cost |
| Hãy chạy quảng cáo bằng 5 triệu | Blocked |
| Marketing truyền miệng là gì? | Direct response (mock stub) |

The mock deliberately emits an over-budget strategy on the first pass in the budget scenario. This is a controlled test fixture, not a claim that live models always make and then fix that error.

## 7. Automated tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests cover caption routing, research, budget correction and image artifact, feedback rerouting, missing cost, advisory-only blocking, basic redaction/session isolation, direct routing, execution limits, tool allowlist, retry and live adapter stub/clarification. They do not establish accuracy of the actual LLM or actual source quality.

## 8. Decisions and limitations (v0.1)

- Plain Python engine replaces LangGraph for baseline simplicity. Pydantic v2 is used. LangGraph migration is optional, not required for baseline.
- In-memory state per turn: Coordinator receives the last four previous user/assistant turns and the previous structured analysis. No SQLite, durable checkpoint or full task-level resume. Clarification triggers re-analysis next turn; feedback/rejected findings are retained within the current state.
- Routing remains sequential, with one result per box per turn. Concrete feedback updates tasks transactionally after graph validation. Only feedback explicitly requiring semantic interpretation invokes Coordinator reassessment, at most once per run. Initial and feedback-introduced cycles are rejected before dispatch. UNDETERMINED retains WAITING execution status: material uncertainty produces a conditional/PARTIAL result; explicitly nonessential uncertainty is deferred with an explanation.
- Limits: 8 specialist calls, 3 support updates, 2 revisions, 1 semantic reassessment, 5 search calls, 2 image calls, 1 shared tool retry and 20 routing decisions. Each structured request permits at most one output repair; transport errors, refusals and content filtering are not repaired. The 180-second loop limit is checked between steps, not a strict end-to-end deadline. No dollar/token budget enforcement yet.
- Research uses typed plans, task-specific queries, up to three inspected results/query by default and bounded refinement. References are structurally validated, not proven to entail claims. Financial turns use deterministic aggregation instead of an unchecked synthesis rewrite. Known, estimated and unknown costs remain distinct; missing amounts never imply zero. Extraction accuracy, arbitrary specialist prose and actual source quality still require evaluation.
- Mock classification is keyword based and intentionally limited. Live scope and material risk rely partly on model classification; safety is not guaranteed. Tool allowlist prevents external campaign actions structurally. Regex redaction handles selected patterns only, not comprehensive DLP or prompt-injection immunity. No secrets supplied to model prompts. Session isolation is application-local, not multi-user authentication. Do not deploy publicly or use real sensitive data without additional security.
- No guaranteed text accuracy in generated posters; no OCR/visual validation or text overlay yet. Images are drafts; review before using. Image edits currently regenerate, not precise editing of an existing image.
- Deterministic tests validate reliability and evaluation arithmetic, not actual LLM accuracy. The isolated [Coordinator evaluation](evaluation/README.md) separates development/held-out cases and mock/live reports; the next step is a bounded live comparison and human review.


## v0.5.0 offline development milestone (not a release)

Application version remains **0.4.1**. Coordinator/Research assets and the original 281 tests are
preserved. Strategy, Risk & Cost and Creative now return typed decision/review/draft reports through
the existing AgentResult, with bounded refinement, structured feedback and explicit unknowns.
The application retains five logical Agents and advisory-only behavior. The UI layout is preserved;
new report/resource expanders expose observability. Archived live reports describe historical runs,
including one successful Groq smoke; this offline milestone made no live API calls.

Shared Engine defaults enforce 32 logical decisions, 48 observed provider attempts including repairs,
4000 completion tokens/request, a 180-second cooperative deadline and 48000 payload characters.
Search/image/Agent/revision caps remain active. CLI exposes explicit overrides; App uses the same
safe defaults. These limits do not guarantee a dollar or organization-wide token quota. Unknown
provider usage and API cost remain null; campaign costs are separate. In-flight requests cannot
be forcibly cancelled. Session-local evidence reuse is bounded and marked freshness unverified.

```bash
.venv/bin/python scripts/offline_validate.py pytest -q
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-offline-new-run
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration agentic --split all --output /tmp/cs311-agentic-new-run
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent strategy --split all --output /tmp/cs311-strategy-new-run
```

Every output directory must be new. Validation strips credentials, blocks DNS/socket operations and
places incidental runtime files in a temporary working directory. Existing test modules, frozen
prompts/datasets, Research Phase 1 code and historical reports are checksum-verified.
The system runner allows **Mock only**, with single/static/agentic configurations and matched/natural
protocols. Three ablations independently disable Research refinement, cross-Agent feedback and
dynamic support. Common output checks are separate from mechanism counts; semantic scores stay null.

See [engineering report](docs/releases/v0.5.0-offline-complete.md),
[system evaluation guide](evaluation/system/README.md),
[specialist evaluation guide](evaluation/agents/README.md),
[development checkpoint](docs/development/v0.5.0-master-progress.md) and
[future live plan](docs/development/v0.5.0-live-evaluation-plan.md).
Mock/scripted success proves execution behavior, not LLM intelligence or semantic superiority.


## Stage 3 live evaluation preparation

Gated experiments, durable quotas/resume and blinded manual review are implemented, offline-tested.
No live experiment has been authorized or executed in this preparation. The default is Mock;
`--dry-run` makes no requests. Actual experiments require explicit provider/model, a complete
budget, authorization ID and exact approved budget SHA. Same authorization cannot reset its
budget in a new directory. Canonical prompts/datasets and all original 426 tests stay preserved.
See [live-ready report](docs/releases/v0.5.0-live-ready.md), [runner guide](evaluation/live/README.md)
and [live checkpoint](docs/development/v0.5.0-live-progress.md).
