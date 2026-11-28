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

Có thể thay model bằng `OPENAI_MODEL` và `OPENAI_IMAGE_MODEL`. Mặc định cấu hình `gpt-4o-mini`, `gpt-image-1`; tài khoản cần có quyền truy cập model tương ứng. Live dùng OpenAI Chat Completions (JSON mode + Pydantic validation), Tavily Search và OpenAI Images qua HTTPS. API có thể phát sinh phí sử dụng dịch vụ AI, khác với ngân sách marketing của người dùng. Chỉ cần Tavily key khi nghiên cứu. Nếu sử dụng UI, đặt biến trước khi chạy Streamlit rồi chọn Live.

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
- Live research uses the task objective and up to four search results. References are validated for membership, not factual entailment. Financial turns use deterministic aggregation instead of an unchecked synthesis rewrite. Known, estimated and unknown costs remain distinct; missing amounts never imply zero. Extraction accuracy, arbitrary specialist prose and actual source quality still require evaluation.
- Mock classification is keyword based and intentionally limited. Live scope and material risk rely partly on model classification; safety is not guaranteed. Tool allowlist prevents external campaign actions structurally. Regex redaction handles selected patterns only, not comprehensive DLP or prompt-injection immunity. No secrets supplied to model prompts. Session isolation is application-local, not multi-user authentication. Do not deploy publicly or use real sensitive data without additional security.
- No guaranteed text accuracy in generated posters; no OCR/visual validation or text overlay yet. Images are drafts; review before using. Image edits currently regenerate, not precise editing of an existing image.
- Deterministic tests validate reliability and evaluation arithmetic, not actual LLM accuracy. The isolated [Coordinator evaluation](evaluation/README.md) separates development/held-out cases and mock/live reports; the next step is a bounded live comparison and human review.
