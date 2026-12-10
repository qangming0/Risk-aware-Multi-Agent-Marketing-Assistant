# CS311 — Báo cáo kiểm toán hiện trạng và GitHub checkpoint

Ngày kiểm toán: **10/12/2026, múi giờ Asia/Ho_Chi_Minh**. Dự án: **Marketing AI Campaign Planner / Risk-Aware Multi-Agent Marketing Assistant**. Báo cáo này mô tả trạng thái source code **local** đã đọc và chạy offline; không phải tuyên bố release v0.5.0 hay kết luận về hiệu quả marketing.

**Kết quả chính:** có năm logical Agents, engine tuần tự, typed planning/decision/review, support/revision có giới hạn, mock demo, UI và hạ tầng đánh giá offline/live. Audit chạy **704 tests: 704 passed, 0 failed, 0 skipped**; matrix **22 jobs đều exit 0**, **0 network attempts**, **0 real LLM API calls trong audit**. Artifacts lịch sử ghi một workflow caption live hoàn thành, nhưng không chứng minh toàn bộ chuỗi năm Agents hoặc collaboration/revision live hoạt động thành công. Chưa có semantic quality ratings hay bằng chứng comparative superiority được xác minh.

**Giới hạn bàn giao quan trọng:** baseline Git là `85801580c4fe26abb6cf099a74dd9020b6dc5a05`; trước audit có **14 tracked files modified và 944 untracked files** (đếm theo file, không gộp directory). Báo cáo là file duy nhất được đưa vào checkpoint. Source local mới và phần lớn kết quả chưa được commit; `artifacts/` bị Git ignore. Vì vậy checkout GitHub sau checkpoint **không tái tạo đầy đủ implementation local được kiểm toán**. Không gom các thay đổi có sẵn vào commit tài liệu.

## 1. Tổng quan, phạm vi và yêu cầu dự án

### 1.1. Mục tiêu và vấn đề nghiên cứu

Hệ thống hỗ trợ chủ quán cà phê/doanh nghiệp F&B nhỏ diễn đạt mục tiêu marketing bằng tiếng Việt, xác định phần việc cần thiết, nghiên cứu có căn cứ, lựa chọn phương án, tạo content/ảnh nháp, đánh giá rủi ro và chi phí. Ranh giới sản phẩm là **advisory-only**: không đăng bài, chạy quảng cáo, thanh toán, chi tiền hay gửi tin nhắn cho khách. Ngân sách chiến dịch là dữ liệu tư vấn, khác chi phí sử dụng API.

Bài toán học thuật là chứng minh agent có quyết định theo ngữ cảnh, planning, reasoning ở mức rationale có cấu trúc, bounded autonomy, self-assessment, feedback và multi-agent collaboration. Marketing output là phương tiện quan sát các cơ chế đó. Câu hỏi liệu cấu hình agentic tốt hơn single/static về chất lượng quyết định hoặc grounding **chưa có đáp án thực nghiệm đáng tin cậy** từ các mock pass hiện tại.

Nguồn phạm vi có sẵn: `README.md`, `docs/releases/v0.4.0.md`, `docs/releases/v0.4.1.md`, `docs/releases/v0.5.0-phase*.md`, `docs/releases/v0.5.0-offline-complete.md`, `docs/releases/v0.5.0-live-ready.md`, `evaluation/*/README.md`, `docs/development/role-decision-v1-spec.md` và contracts/code. Không tìm thấy bản đề bài trường/giảng viên hay SRS độc lập có thẩm quyền cao hơn. Yêu cầu PDF học thuật và ưu tiên chứng minh intelligence lấy từ brief kiểm toán do người dùng cung cấp, không suy diễn thành rubric của trường.

### 1.2. Yêu cầu chức năng và phi chức năng đã thể hiện trong repository

| Nhóm | Phạm vi đã thỏa thuận/thể hiện trong repository |
|---|---|
| Phân tích nhu cầu | Coordinator trả đúng tám Requirement Boxes: research, strategy, content, image, risk, cost, clarification, direct_response. Mỗi box có objective, reason, origin, dependencies. |
| Necessity | REQUIRED, RECOMMENDED, NOT_NEEDED, UNDETERMINED; khác execution status. RECOMMENDED mặc định không chạy; dependency bắt buộc được promote. |
| Hội thoại | Giữ mục tiêu, constraints, thông tin đã cho; hỏi clarification khi thiếu dữ liệu blocking; phân tích conditional khi có ích nhưng chưa đủ căn cứ. |
| Nghiên cứu | Task-specific plan, nhu cầu thông tin, public search/reuse evidence, trích dẫn IDs, kiểm reference, bounded refinement, handoff có unknowns. |
| Chiến lược | Các options, trade-offs, lựa chọn hoặc từ chối chọn, sufficiency/confidence, support request và revision theo feedback. |
| Sáng tạo | Caption/content, image prompt khi được yêu cầu; draft, placeholders, provenance và self-check; không xuất bản. |
| Review | Vai trò Risk & Cost tách khỏi proposer; kiểm financial/operational/brand/evidence risk, verdict, issue/correction, revision owner. |
| Điều phối | Dependency DAG, support/reroute, invalidation, review gates, bounded loops, partial/waiting/blocked handling. |
| Reliability | Pydantic v2, strict/explicit fields, semantic/context guards, một repair/request, allowlist công cụ, giới hạn tài nguyên và trace. |
| Reproducibility | Mock mặc định, offline suites, datasets/hashes, artifact identity; live experiment gate, SQLite quota/resume, review export. |
| Giao diện | CLI hội thoại/JSON; Streamlit chat, requirements, timeline, reports, draft image, tải trace/ảnh. |
| Phi chức năng | Trung thực về unknowns, redaction ở mức prototype, hạn chế dữ liệu private, session isolation local, bounded resource use; chưa có SLA/authentication/deployment hardening. |

Đóng góp dự kiến: kiến trúc bounded agentic trong domain hẹp; phân biệt semantic decision của LLM với arithmetic/routing của Python; protocol single/static/agentic và ablations; traces giải thích quyết định, thất bại và giới hạn. Đây là **đối tượng có thể đánh giá**, chưa phải đóng góp đã được xác lập qua human review hay comparative live evaluation.

### 1.3. Version và Git baseline

Version công bố trong `marketing_team/__init__.py`, README/evaluation metadata vẫn **0.4.1**. v0.5.0 là **unreleased local development milestone**. Không có tag v0.5.0. Baseline và branch ở mục 12; số tests/nhận định trong checkpoint cũ không đại diện trạng thái hiện tại.

## 2. Lịch sử phát triển và khác biệt local

### 2.1. Lịch sử commit có thể xác minh

| Commit | Ngày theo Git (+07:00) | Nội dung và mốc |
|---|---|---|
| `0e044fdcc266f0f2c884802662a66651b2a28b27` | 28/11/2026 19:47:38 | Initial baseline: Multi-Agent System and refined UI; branch main; tag v0.3.0 trỏ commit này. |
| `8a87bad391d5d6f82c4e3a9a199d759506a45e54` | 28/11/2026 20:35:32 | Coordinator core reliability v0.4.0; tag v0.4.0. |
| `85801580c4fe26abb6cf099a74dd9020b6dc5a05` | 28/11/2026 22:21:21 | Coordinator evaluation framework/prompt improvements; baseline branch feature/coordinator-agent; tag v0.4.1-rc.1. |

Ba tag là annotated tags: object lần lượt `f9e951199a1d21bfe8768022677b0a6869667190`, `fcec52e4bc33b04524cd26d2744827e9791f2276`, `854f211c59f0c7a4bb1e7a36d462cfeb87b7fdb9`. Không nhầm object tag với commit được peel.

### 2.2. Các mốc local chưa commit

Theo nội dung source và artifacts, không phải commit mới: Research plan/search/synthesis và fixtures; typed Strategy/Review/Creative; global resource accounting; specialist/system evaluation và ablations; live authorization/quota/resume/review infrastructure; Groq provider và schema compatibility; targeted contract/context repair; opt-in `role-decision-v1` và contextual validation trước repair kết thúc. Các logs có mốc 08–10/12/2026. Ngày file/tên phase không chứng minh ngày tác giả thực hiện từng thay đổi; Git chỉ chứng minh ba commit ở trên.

`git diff --stat` trước audit: **14 files changed, 1422 insertions, 84 deletions**; chưa tính 944 untracked files. Các tracked modifications chính xác:

```text
.env.example
README.md
app.py
cli.py
evaluation/README.md
evaluation/coordinator.py
marketing_team/agents.py
marketing_team/engine.py
marketing_team/models.py
marketing_team/policy.py
marketing_team/providers.py
tests/test_core_reliability.py
ui/presentation.py
ui/response.py
```

Các implementation mới chưa tracked gồm `marketing_team/{research,research_fixtures,strategy,review,creative,specialists,runtime,resources,decisions}.py`, 12 prompt assets, `evaluation/{research,agents,system,live}/`, bốn scripts validation và 23 test modules bổ sung. `tests/test_core_reliability.py` khác HEAD ở stub hỗ trợ ResearchPlan/ResearchReport, dù các tài liệu phase sau gọi original tests “preserved”: preservation ở đây theo snapshot từng phase, **không đồng nghĩa toàn bộ tests byte-identical với Git HEAD**.

README mô tả ban đầu chỉ sáu modules backend, trong khi local có 15 Python files. Phần cuối README bổ sung v0.5.0 nhưng các câu “chưa gọi API”, “519 tests”, “prepared not executed” ở tài liệu cũ là lịch sử; artifacts live mới hơn phủ định cách hiểu đó là trạng thái hiện tại. Các tỷ lệ ước lượng tiến độ trong tài liệu cũ không được dùng làm kết luận kiểm toán này.

## 3. Kiến trúc hệ thống thực tế

### 3.1. Stack và cấu trúc

Python engine tự viết, chạy tuần tự cùng process; **không có LangGraph, broker, distributed Agent runtime hoặc parallel execution trong application**. Pydantic định nghĩa contracts; `urllib.request` thực hiện HTTP JSON, không dùng OpenAI/Groq SDK. Pillow tạo mock image. Streamlit là UI tùy chọn; Playwright phục vụ chụp/kiểm UI. SQLite và POSIX `fcntl.flock` phục vụ experiment ledger/locking, không phải persistent chat state.

Dependencies khai báo: Python 3.10+ theo README; `pydantic>=2.7,<3`, `Pillow>=10,<13`; dev `pytest>=8,<10`; UI `streamlit>=1.49,<2`. `package.json` chỉ devDependency `playwright:^1.65.1`, có package-lock. Không thấy Python lockfile, CI workflow hoặc container/deployment manifest chuyên dụng trong phạm vi ứng dụng đã kiểm kê. Môi trường audit thực tế: Python **3.14.7**, Pydantic **2.14.4**, Pillow **12.3.0**, pytest **9.2.0**, Streamlit **1.67.0**. Đây là phiên bản đã cài local, không phải xác nhận khả dụng/version mới nhất ngoài Internet.

```text
cli.py / app.py               entry points người dùng
marketing_team/
  models.py                  enums, contracts, State, specialist contexts
  agents.py                  Coordinator prompt, role prompts, keyword mocks
  engine.py                  scheduling, state, gates, support/revision, finalization
  research.py                bounded research plan/search/evidence/synthesis
  strategy.py                strategy option/selection/context enforcement
  review.py                  review identity, ownership/context, financial agreement
  creative.py                upstream IDs, draft/declared claim enforcement
  specialists.py             role validation, refinement, recovery
  decisions.py               opt-in wire decisions -> canonical AgentResult
  providers.py               Mock/OpenAI/Groq, HTTP, schema, repair, search/image
  runtime.py / resources.py   policies, execution contexts, controls, accounting
  policy.py                  redaction, advisory filters, allowlist, limits
  research_fixtures.py        default deterministic Research fixture
  prompts/*.txt              research/specialist/versioned candidate prompts
ui/                          presentation, response, CSS
.streamlit/config.toml       theme/viewer options, telemetry disabled
scripts/                     network-blocked validation, matrix, UI capture
 tests/                      28 test modules + recorded/synthetic fixtures
 evaluation/
  coordinator.py             raw Coordinator evaluation, legacy CLI live gate
  dataset.py / scoring.py    cases, structural/rubric proxy scoring
  dataset.vi.json / prompts/ frozen Coordinator dataset and prompts
  research/                  Research fixture suite
  agents/                    Strategy/Risk/Creative fixture suites
  system/                    single/static/agentic, matched/natural, ablations
  live/                      gated experiment runner, quota, resume, review
  results/                   historical tracked/untracked evidence
 docs/
  releases/ / development/   engineering reports, manifests, phase logs
  examples/                  example Research handoff
  ui-review/                 historical browser QA, comparisons, screenshots
 artifacts/                  ignored: live outputs, SQLite ledger, dry-runs, images
 .agents/skills/              bundled frontend tooling, not application Agents
 .venv/ / node_modules/       installed dependencies; excluded from source audit
```

`.aws/` và `.codex/` hiện có directory nhưng không có file trực tiếp được liệt kê trong audit. Không suy ra có cloud deployment từ tên directory. Tài nguyên `.agents/skills`, `.hallmark`, `.taste-skill` là công cụ authoring/UI QA, không phải capability marketing runtime.

### 3.2. Data flow và control flow

```mermaid
flowchart TD
    U[User query + prior State] --> I[CLI hoặc Streamlit]
    I --> P[Redact + advisory scope filter]
    P --> C[Coordinator Analysis: LLM live hoặc keyword mock]
    C --> V[Pydantic + normalize requirements + dependency validation]
    V --> Q{Blocking information?}
    Q -->|Có| W[WAITING: targeted clarification]
    Q -->|Không| D[Python sequential Decision Model]
    D --> R[Research plan / search / synthesis]
    D --> S[Strategy options / decision / self-check]
    D --> K[Risk & Cost independent role review]
    D --> A[Creative plan / draft / self-check]
    R --> ST[(Shared State: results, evidence, feedback, counters)]
    S --> ST
    K --> ST
    A --> ST
    ST --> F{Result status / material risk / cost}
    F -->|Support| H[Validate candidate DAG; promote support; reroute]
    H --> D
    F -->|Revision| J[Save revision context; invalidate target and dependents]
    J --> D
    F -->|Review needed| G[Mandatory review gate]
    G --> D
    F -->|Delivered or bounded failure| Z[Finalize + financial checks + trace]
    Z --> O[COMPLETE / PARTIAL / WAITING / BLOCKED + output]
```

Các cạnh vào scheduler là lựa chọn runtime, không yêu cầu mỗi query chạy mọi Agent. Caption có thể chỉ gọi Creative; Research hoặc Strategy không mặc định cần cho mọi task. Decision Model là Python, **không phải Agent thứ sáu**.

```mermaid
stateDiagram-v2
    [*] --> PENDING: active requirement
    [*] --> SKIPPED: not selected
    [*] --> WAITING: undetermined or clarification
    PENDING --> RUNNING: dependencies ready and limits allow
    PENDING --> BLOCKED: no ready dependency
    RUNNING --> COMPLETED: valid completed AgentResult
    RUNNING --> PARTIAL: partial or rejected feedback
    RUNNING --> FAILED: exception or failed result
    RUNNING --> BLOCKED: blocked result
    RUNNING --> WAITING: NEED_INFORMATION
    RUNNING --> PENDING: accepted NEED_SUPPORT
    COMPLETED --> PENDING: upstream invalidation or accepted revision
    PARTIAL --> PENDING: upstream invalidation
    WAITING --> PENDING: support promotion within current turn
```

`State` có query/history/analysis/statuses/results/events/counters, evidence/research plans, feedback records, support/revision contexts, budget assessment, telemetry, termination reason. History giữ tối đa bốn **cặp** query/response trước đó; previous Analysis được truyền vào phân tích. Mỗi lượt tạo State mới, session_id có thể giữ lại; không phục hồi task đang chạy sau restart. Evidence cache tối đa sáu records/6000 chars giữa lượt, ghi rõ relevance/freshness chưa xác minh.

### 3.3. Providers và external dependencies

```mermaid
flowchart LR
    E[Engine.structured] --> L[ResourceLedger]
    L --> M{Selected provider}
    M --> MO[MockProvider: local fixtures / Pillow]
    M --> LP[LiveProvider: OpenAI or Groq]
    LP --> B[Schema + JSON + semantic validation]
    B -->|Invalid output, budget permits| RE[At most one repair]
    RE --> B
    LP --> API[Selected chat completions endpoint]
    RS[Research search tool] --> TV[Tavily, only application live / authorized external experiment]
    CR[Creative image tool] --> IM[OpenAI images; Groq unsupported]
    EX[ExperimentProvider] --> SQL[SQLite reservations / pinned identity / safe journals]
    EX --> LP
```

OpenAI default model trong code là `gpt-4o-mini`, image `gpt-image-1`; Groq default `openai/gpt-oss-120b`. Đây là **defaults trong source**, không kiểm model availability hoặc pricing hiện tại. Provider chọn rõ ràng, không tự fallback sang nhà cung cấp khác. Groq không tạo ảnh; image failure giữ text và PARTIAL. Tavily là dịch vụ riêng.

Live adapter thông thường dùng strict JSON Schema; OpenAI có opt-out legacy JSON mode; Groq có opt-in experiment `shared-best-effort` cho một số specialist wire schemas nhưng vẫn canonical validation. `interface_version=legacy` là default; role-decision-v1 chỉ được chọn explicit ở experiment settings, không phải default CLI/UI. Coordinator, Research, direct response, synthesis và SingleDecision không migrate sang role decision.

## 4. Inventory chi tiết từng Agent

### 4.1. Coordinator

**Trách nhiệm/paths:** `marketing_team/agents.py:ANALYZE`, `Engine._run/normalize/information_decision/apply_support/finalize`, `models.py:Analysis/Information/Requirement`, `evaluation/coordinator.py`, `evaluation/prompts/coordinator_v040.txt`, `coordinator_v041.txt`.

**Input:** permitted/redacted query, history, previous Analysis, constraints/facts từ ExecutionContext; khi reassess có current Analysis và structured feedback. **Output:** `Analysis` có goal, đúng tám boxes, budget, information, assumptions, material_risk, scope và blocking_question. Direct/synthesis trả `AgentResult`; final user response do Engine tổng hợp.

**Prompt và quyết định:** phân tích intent thay keyword ở live; phân biệt explicit/implicit/policy, negation, corrections/zero budget, critical/conditional/nonessential information; không tự sinh specialist work. LLM có thể chọn requirements/dependencies, hỏi người dùng, đánh dấu rủi ro và thực hiện một semantic reassessment. Không có public search/image tool quyền Coordinator. Planning là task/dependency selection, không phải planner tối ưu tổng quát.

**Autonomy/adaptability:** bounded semantic routing và context update ở live. Engine kiểm và có thể override/promote theo policy; transactional support không cho đổi goal/budget hoặc fabricate user/verified facts. Reassessment tối đa một lần; mock không hỗ trợ semantic reassessment. Không có self-learning, memory dài hạn hoặc mục tiêu tự tạo.

**Reflection/recovery:** reassess theo feedback, validation + tối đa một provider repair; analyze failure trả PARTIAL; clarification WAITING; synthesis failure giữ deterministic findings. Không có Coordinator self-critique loop độc lập. Final financial output dùng Python aggregation, không LLM rewrite có thể đổi số.

**LLM/deterministic boundary:** mock classifier là regex/keywords, không hiểu query; live Analysis/direct/synthesis do model sinh. Necessity normalization, order, graph validation, counters, scope lexical guard, concatenation/arithmetic là deterministic. Khác module thường ở chỗ live có semantic choice do model, nhưng mock không có năng lực đó.

**Bằng chứng/thiếu:** `test_engine`, `test_core_reliability`, `test_coordinator_evaluation`, `test_coordinator_reliability`, `test_contract_repair`; 40 cases và metrics ở mục 7. Historical single-case smoke valid; SYS09 gần nhất vẫn hai lần semantic-invalid ở requirement box. Chưa chứng minh robust intent understanding trên full live dataset; chất lượng scope/risk vẫn phụ thuộc model và guard ngôn ngữ hẹp.

### 4.2. Research

**Paths:** `research.py`, `research_fixtures.py`, `models.py:ResearchPlan/ResearchReport/ResearchEvidence/...`, `prompts/research_plan_v1.txt`, `research_synthesis_v1.txt`, provider search adapter; `evaluation/research/`.

**Input/output:** tasks, goal, supplied information/constraints/assumptions, support context, prior selected evidence và remaining budgets -> `ResearchPlan` (needs/queries/search decision) -> selected evidence -> `ResearchReport` (findings/need IDs/evidence assessments/completion/confidence/unknowns/next queries/downstream permission/handoff), bọc `AgentResult`.

**Planning/reasoning:** ở live, LLM quyết định có search không, thông tin nào quan trọng, task-specific queries, evidence relevance, findings và có đáng refinement không. Tool duy nhất `search`, engine thực thi. Không tự browse toàn trang hoặc dùng crawler; input thực là snippets có giới hạn, không phải toàn bộ tài liệu nguồn.

**Autonomy/adaptability/self-assessment:** bounded plan → tool observations → synthesis → justified next queries; dừng COMPLETE, thiếu query/justification, unavailable search, duplicate/no-new-evidence hoặc hết budget. Report cho phép downstream proceed conditional khi Research PARTIAL. Confidence định tính, không calibration.

**Recovery/collaboration:** search lỗi giữ limitations, không infer source facts; synthesis ProviderError có thể giữ report trước; reference-invalid propagate ra Engine failure. Reuse prior evidence đánh dấu unverified. Strategy support có objective, required information, affected decision và expected output; Research handoff cung cấp findings và constraints cho downstream.

**Hardcoded bounds:** mỗi research task 3 search attempts, tối đa 3 results/query, 6 evidence records, 6000 total excerpt chars/1200 mỗi excerpt, 2 iterations, 6 LLM attempts kể cả repair. Global limits còn áp dụng; dedup query/source, public URL/date checks và reference coverage là Python. Tool retries chung tối đa một và tính vào search budget.

**Khác module deterministic:** LLM live tự đề xuất query và đánh giá sufficiency; mock có authored plans/findings cố định. Không có bảo đảm citations entail claims; tên miền, ngày và relevance không được thẩm định độc lập. Search failure/relevance metrics không chứng minh research intelligence.

**Bằng chứng/thiếu:** 16 scripted cases pass, `test_research`, `test_research_best_effort`, integration/resource tests. `live-research-03` trả PARTIAL có 2 LLM attempts/8246 tokens, nhận diện sample nhỏ; search trong experiment dùng local evidence, không chứng minh thị trường thật hoặc Tavily live hoạt động. Các lần trước lỗi schema (mục 9); không có benchmark live full Research/human grounding review.

### 4.3. Strategy

**Paths:** `strategy.py`, `specialists.py`, `agents.py:ROLES`, `models.py:Strategy*`, `decisions.py:StrategyDecisionV1`, `prompts/strategy_v1.txt`, `strategy_contract_v2.txt`, `strategy_decision_v1.txt`; `evaluation/agents/{runner,fixtures}.py`.

**Contract:** typed StrategyContext có tasks, facts, budget, evidence, prior results, support/revision context -> `AgentResult.strategy:StrategyReport`: plan/options (tối đa bốn theo contract), resource needs/costs/evidence/tradeoffs/feasibility, selected option hoặc null, rationale, sufficiency/confidence/issues/refinement reason, targeted Research support. role-decision-v1 chỉ sinh semantic fields; adapter derive top-level costs/refs/status từ selection/intent.

**Quyết định/planning/reasoning:** live LLM tạo alternatives, chọn option hoặc chưa chọn, giải thích trade-offs, nhận thiếu bằng chứng và request support, điều chỉnh theo critique. Tool allowlist có `sum_budget` nhưng phần execute specialist hiện nhận structured costs, Python/Reviewer thực hiện arithmetic; không tuyên bố Strategy tự gọi tool qua function-calling agent loop.

**Self-assessment/reflection:** report sufficiency/confidence + justified refinement; local refine tối đa hai và chia counter với cross-agent Strategy revision. Revision context giữ prior result/review và feedback; engine không tự chọn option thay model. Đầu ra unknown costs có thể bị hạ PARTIAL/CONDITIONAL; FEASIBLE vượt cap/unknown bị reject.

**Autonomy/recovery/collaboration:** semantic choices trong constraints do LLM; support graph update và invalidation do engine. Không được yêu cầu lại Research nếu đã có Research result; khi đó phải qualify/ask user. Refine lỗi giữ last validated draft PARTIAL. Source/evidence/selected-cost agreement guards deterministic.

**Mock/giới hạn:** fixture chỉ một option O1; lần budget đầu cố ý 1.2 × cap, khi feedback 0.8 × cap, không phải optimization hay model tự tìm giải pháp. Confidence không được calibrated; lựa chọn option/rationale không chứng minh reasoning đúng. Không có campaign simulator hoặc ROI model.

**Bằng chứng:** 16/16 fixture expectations; `test_strategy_agent`, role decision/repair/integrity tests. Historical `live-strategy-03` valid NEED_SUPPORT, 1 physical/5628 tokens, không phải phương án hoàn chỉnh và chưa chứng minh Research handoff live chạy tiếp thành công.

### 4.4. Risk & Cost

**Paths:** `review.py`, `models.py:ReviewReport/ReviewIssue/CostAssessment/RevisionRequest`, `engine.py:financial_assessment/cost_items/review_gate/execute`, `decisions.py:RiskDecisionV1`, `prompts/risk_cost_v1.txt`, `risk_cost_context_v2.txt`, `risk_cost_decision_v1.txt`.

**Input/output:** ReviewContext gồm proposal/results, evidence, budget và deterministic financial_context, proposal identity, prior issue/revision context -> AgentResult.review: verdict, risks/issues, constraint assessments, cost assessment, missing info/unsupported claims, actionable revision/owner/correction, addressed issue IDs. risk/cost boxes có thể gộp một call nếu cùng dependencies.

**Reasoning/decisions:** live model đánh giá financial/operational/brand/evidence issues, severity/likelihood/impact/correction, ACCEPTABLE/ACCEPTABLE_WITH_CONDITIONS/REVISION_REQUIRED/INSUFFICIENT_INFORMATION/NOT_RECOMMENDED. Vai trò prompt tách khỏi proposer nhưng có thể **cùng model/provider**; không có independent cognition hoặc agent debate được chứng minh.

**Planning/self-assessment:** review checklist/constraint assessment và explicit verdict; không có separate multi-step planning tool loop. Không local self-refinement (default 0); re-review sau proposer revision là feedback loop chính. At most ba review invocations.

**Deterministic authority:** Python kiểm known/user-stated/estimated/unknown totals, duplicate/conflicting cost names, over-cap, proposal hash, issue IDs, owner, verdict agreement và reference integrity. Unknown không thành zero; model không được tự override affordability. role-decision-v1 bind proposal/runtime IDs, derive financial totals, từ chối invented USER_STATED reviewer additions; model vẫn quyết substantive verdict/correction.

**Recovery/collaboration:** over-cap có Strategy result tạo NEED_REVISION tới Strategy; unknown financials hạ PARTIAL; invalid/stale/inconsistent review bị reject. Không tự giải quyết mọi natural-language conflict hoặc định giá thị trường; chi phí ESTIMATE không thành báo giá thật. Revision chỉ chạy target có result và không nằm trong current group.

**Bằng chứng/thiếu:** 16/16 fixture expectations; `test_review_agent`, `test_risk_cost_context`, reliability/integrity. `live-risk-cost-02` valid NEED_REVISION sau một repair (2 physical/10303 tokens), là review isolated, chưa chứng minh chuỗi sửa và re-review live thành công. Tính arithmetic đã kiểm offline, chất lượng phát hiện rủi ro/mitigation còn chưa đánh giá thủ công.

### 4.5. Creative

**Paths:** `creative.py`, `specialists.py`, `models.py:Creative*`, `decisions.py:CreativeDecisionV1`, `agents.py`, `prompts/creative_v1.txt`, `creative_contract_v2.txt`, `creative_contract_v3.txt`, `creative_decision_v1.txt`, `providers.py:image`.

**Input/output:** CreativeContext có task/constraints/facts, upstream Strategy/Review identities, evidence và feedback -> CreativeReport: brief/plan (audience, tone, format, constraints/prohibited claims), draft text/image_prompt/declared claims/placeholders, aligned/self-assessment, issues/unknowns/limitations/refinement. Canonical root text và image prompt phải khớp draft.

**Planning/decisions/reasoning:** model chọn cách diễn đạt, format/tone, phân biệt known/unknown facts, tự kiểm alignment và quyết deliver/partial/question/support. Tool `image` chỉ được engine gọi cho image task active và result completed; không có publishing. Các requests tools là typed fields/policy-controlled execution, không model trực tiếp thực thi arbitrary code.

**Reflection/autonomy/recovery:** một local refinement khi justified; hỗ trợ cross-agent revision khi có owner hợp lệ và còn budget. Hash binding chống stale upstream; invalid/missing referenced fact bị reject. Image failure giữ text với PARTIAL; refinement failure giữ last valid draft. Unknown facts dùng placeholders theo prompt; placeholder cần người dùng thay trước sử dụng.

**LLM/deterministic boundary:** live sinh content/plan/self-check, ảnh thật chỉ OpenAI image endpoint khi được cấp phép. Mock caption cố định, ảnh Pillow 768×768 gắn nhãn MOCK, không AI-generated. Chỉ kiểm những claims model tự kê khai; **claims=[] có thể lọt prose chứa invented business facts**. Không entailment detector, OCR, visual alignment hoặc precise image editing.

**Bằng chứng:** 16/16 fixture expectations; `test_creative_agent`, `test_creative_contract`, role decision repair tests. `live-creative-03` isolated COMPLETED 1 call/4007 tokens. SYS02 mới nhất completed caption sau repair unauthorized image prompt, nhưng không có images/search hoặc full five-agent collaboration. Negative replay hallucinated hours/menu/service ở phase7e ghi nhận blind spot, không được coi là grounding pass.

## 5. Multi-agent collaboration thực sự có gì

| Cơ chế | Implementation thực tế và evidence | Giới hạn |
|---|---|---|
| Handoff | Typed AgentResult/report + objective/constraints/dependencies; `Engine.execute`, specialist contexts. | In-process Python objects; không giao tiếp distributed/peer messaging. |
| Shared state | results theo Box, evidence, support_context, revision_context, feedback_records. | Mỗi turn một State; không multi-agent shared long-term memory. |
| Independent decisions | LLM từng role trả selection/sufficiency/verdict/draft, khác prompt/context. | Cùng model có correlated errors; role separation không bảo đảm độc lập. |
| Dynamic support | NEED_SUPPORT -> validate candidate Analysis -> promote requested work -> dependency -> reroute -> retry affected task. | 3 support updates; completed support target không lặp; semantic reassess 1; reject cycle. |
| Critique/revision | Risk request correction -> lưu previous proposal/review -> invalidate target/dependents -> rerun proposer -> review lại. | 2 revisions global, role refinement/review/agent limits còn áp dụng. |
| Conflict handling | Budget/unknown-cost/proposal/evidence invariants, clarification và partial. | Không voting/negotiation protocol, không automated semantic contradiction resolver tổng quát. |
| Feedback loop | Research refinement, Strategy/Creative self-refinement, cross-agent revision và support; events observable. | Mock loops authored; live loop efficacy chưa xác nhận end-to-end. |
| Termination | Không pending, WAITING/BLOCKED, graph dead end, decision/agent/tool/LLM/revision caps, cooperative deadline. | In-flight urllib request không cancel cứng; default timeout 45 giây. |
| Failure handling | FAILED/PARTIAL, FEEDBACK_REJECTED/AGENT_FAILED, last valid draft recovery, no provider fallback. | Một số exceptions chỉ còn class trong events, không đủ giải thích lỗi cho user. |
| Coordinator | Query interpretation và optional semantic reassessment/synthesis. | Python engine sở hữu policy/scheduling/final checks, không phải mọi bước do Coordinator LLM quyết. |

Trong source, support/revision là cơ chế **đã triển khai**, không chỉ release prose: audit matrix chạy fixture evidence cho các đường đó. Distributed execution, autonomous learning, peer negotiation, verified semantic superiority và full live campaign planning vẫn không có bằng chứng; không thể gọi các cơ chế này “đã hoàn thành” chỉ vì prompt nhắc đến.

## 6. Ma trận yêu cầu và tính năng

Các IDs dưới đây là **IDs kiểm toán tự đặt**, vì repository không có một danh sách requirement IDs thống nhất. Implementation status dùng đúng bốn loại: Implemented / Partially implemented / Not implemented / Unknown. Verification status mô tả evidence mạnh nhất trong **phạm vi dòng**, không suy rộng từ stub sang live. “Verified through live LLM execution” là đọc artifacts lịch sử, không audit gọi mới.

| ID | Yêu cầu/tính năng | Implementation | Verification | Source và evidence | Thiếu/giới hạn |
|---|---|---|---|---|---|
| F01 | 5 logical Agents, 8 boxes/4 necessity | Implemented | Verified through offline integration tests | models.py, agents.py, engine.py; test_engine/core | Không phải 5 services hay 5 models độc lập. |
| F02 | Contextual semantic analysis | Partially implemented | Verified through live LLM execution | ANALYZE; smoke-coordinator-03 valid Analysis | SYS09 semantic-invalid; thiếu full live benchmark. |
| F03 | Dependency DAG/cycle rejection/grouping | Implemented | Verified through unit tests | Analysis validator, normalize/execute; core reliability | Deterministic scheduling, sequential. |
| F04 | Clarification/conditional/uncertainty | Implemented | Verified through mocks or scripted responses | information_decision, Information; core/system cases | Semantic appropriateness live chưa benchmark. |
| F05 | Research plan/synthesis/refinement | Implemented | Verified through offline integration tests | research.py; 16/16 Research fixtures | Live LR02 chỉ partial, local evidence. |
| F06 | Tavily public market search | Partially implemented | Verified through mocks or scripted responses | providers.search_limited; Research failure/retry tests | Chưa xác minh external Tavily/search quality trong audit. |
| F07 | Evidence IDs/coverage/provenance | Implemented | Verified through unit tests | validate_references; test_research | Không chứng minh entailment/freshness. |
| F08 | Strategy options/choice/support | Implemented | Verified through offline integration tests | strategy.py; 16 fixtures; live-strategy-03 NEED_SUPPORT | Chưa live complete strategy/support chain. |
| F09 | Independent role Risk & Cost | Implemented | Verified through live LLM execution | review.py; live-risk-cost-02 NEED_REVISION | Review isolated, cùng model; thiếu human accuracy. |
| F10 | Budget sums/unknown/conflict protection | Implemented | Verified through unit tests | cost_items/financial_assessment/enforce_review; core/final-integrity | Estimates không phải verified costs. |
| F11 | Creative caption live | Implemented | Verified through live LLM execution | creative.py; live-creative-03; repair SYS02 | Output placeholders; semantic quality null. |
| F12 | Draft image capability | Partially implemented | Verified through mocks or scripted responses | providers.image; Pillow fixtures; engine tests | Groq unsupported; OpenAI image live chưa xác minh. |
| F13 | Targeted support và semantic reassess | Implemented | Verified through mocks or scripted responses | apply_support; role-decision/sys02 tests | Chưa successful multi-role live support chain. |
| F14 | Critique -> revision -> re-review | Implemented | Verified through offline integration tests | review_gate/revision_context; SYS09 fixtures | Live SYS09 gần nhất thất bại ở Coordinator. |
| F15 | Local specialist self-refinement/recovery | Implemented | Verified through mocks or scripted responses | specialists.refine; agent/resource tests | Self-report không bảo đảm cải thiện chất lượng. |
| F16 | Advisory-only và tool allowlist | Implemented | Verified through unit tests | policy.py, Engine.call_tool; safety/core tests | Lexical scope limited; không formal security guarantee. |
| F17 | Redaction/session isolation | Partially implemented | Verified through unit tests | policy.clean/redact; core/live-security tests | Regex không DLP đầy đủ; không user auth. |
| F18 | OpenAI structured transport/repair | Implemented | Verified through mocks or scripted responses | LiveProvider/post; core/contract tests | Historical old live pilot provider failure; không xác nhận full OpenAI path. |
| F19 | Groq transport/schema compatibility | Implemented | Verified through live LLM execution | providers.py, ExperimentProvider; local live summaries | Schema modes/config/model-specific, không full reliability. |
| F20 | role-decision-v1 canonical adapters | Implemented | Verified through unit tests | decisions.py; role-decision/repair pipeline tests; SYS02 artifact | Opt-in, legacy mặc định; incomplete SYS09. |
| F21 | Shared application resource controls | Implemented | Verified through unit tests | runtime/resources; integration_resources | Deadline cooperative; API cost/token quota chung null. |
| F22 | Experiment quota/gate/resume/identity | Implemented | Verified through offline integration tests | evaluation/live/{quota,runner,security}.py; live safety/resume | Local ledger, POSIX locking, không account-wide quota. |
| F23 | Offline single/static/agentic + ablations | Implemented | Verified through offline integration tests | evaluation/system; 9 runs ×16 cases | Scripts authored; không semantic superiority. |
| F24 | Full live comparative experiments | Partially implemented | Not verified | live runner supports configurations | Chưa completed paired reviewed dataset/configurations. |
| F25 | Full live five-Agent workflow | Partially implemented | Verification failed | SYS02 failures, SYS09 failed; caption-only SYS02 success | Không có successful all-role/support/revision live trace. |
| F26 | CLI mock/multi-turn/JSON | Implemented | Verified through offline integration tests | cli.py; matrix cli-mock và engine tests | No task-level durable resume. |
| F27 | Streamlit UI/trace/reports/downloads | Implemented | Verified through mocks or scripted responses | app.py, ui; test_ui/presentation; historical browser QA | Audit không rerun browser; synchronous, không streaming. |
| F28 | Durable chat/task checkpoints | Not implemented | Not verified | State in memory, st.session_state | SQLite resume chỉ experiments. |
| F29 | Human semantic review/effectiveness scores | Partially implemented | Not verified | live/review.py, rubric/export/analysis | Tools có, ratings thực tế chưa thấy; không người chấm được xác minh. |
| F30 | Real sources/grounded usefulness evaluation | Partially implemented | Not verified | Evidence validators + review rubric | Thiếu entailment/source quality/usefulness evidence. |
| F31 | Academic PDF/report/bibliography | Not implemented | Not verified | Không thấy PDF/tex/docx/bib chuyên đề | Engineering docs không thay academic report. |
| F32 | School-specific formatting/rubric compliance | Unknown | Not verified | Không có official course/university instructions | Không thể xác nhận yêu cầu chương/mẫu/trang. |
| F33 | Reproducible remote source checkpoint | Partially implemented | Not verified | baseline Git + report commit | 14 modified/944 untracked không được đưa vào checkpoint. |

Không áp dụng phần trăm hoàn thành. Tính năng tồn tại và khả năng agent làm đúng ngữ nghĩa là hai câu hỏi khác nhau.

## 7. Kiểm thử và đánh giá

### 7.1. Chạy offline thực tế trong audit

Lệnh duy nhất chạy toàn matrix (không vòng sửa lỗi/retest):

```bash
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-status-audit-20261210
```

Output directory mới. Wrapper `scripts/offline_validate.py` kiểm hash protected assets trước/sau, xóa biến credentials/provider, chặn DNS/socket bằng Python audit hook, disable pytest plugin autoload/cache, đặt cwd và incidental artifacts trong `/tmp/cs311-offline-*`. Không sửa source, prompts, datasets, baselines, ledger hoặc historical artifacts. Các unit tests dùng HTTP stubs, không network.

| Check | Kết quả audit |
|---|---|
| Pytest | **704 passed in 13.53s; 0 failed; 0 skipped**, 28 test modules. |
| Matrix | **22/22 jobs exit 0**: pytest 1 + Research 2 + Coordinator 3 + specialist 6 + system 6 + ablations 3 + CLI 1. |
| Protected assets | Tất cả 22 wrapper records xác nhận `protected_assets_verified=true`. |
| Network/LLM | `external_network_attempts=0` trong từng job; real LLM calls **0**. |
| Git whitespace | `git diff --check` exit 0 trước viết report; checkpoint được kiểm lại riêng. |
| Runtime logs | `/tmp/cs311-status-audit-20261210/{validation.json,pytest.log,...}`; logs tạm **không được commit**, kết quả số được đưa vào báo cáo. |

Test groups gồm engine acceptance; contracts/semantic validation; coordinator scoring, context/routing; Research sufficiency/references/budgets; Strategy/Review/Creative; Groq schemas, HTTP stubs/429/pacing/repair; resource accounting; live authorization/quota/resume/review; role decision adapter/contextual repair; UI/presentation. Tên test chứa “live” không có nghĩa đã gọi live. Các raw scripted-invalid/REJECTED scenarios là expected behavior, không pytest failure.

### 7.2. Datasets và metrics

| Dataset | Tổng | Dev / held-out | Boundary |
|---|---:|---:|---|
| evaluation/dataset.vi.json | 40 | 28 / 12 | Raw Coordinator Analysis, không Engine normalization. |
| evaluation/research/scenarios.vi.json | 16 | 12 / 4 | Research isolated fixture. |
| evaluation/agents/strategy.vi.json | 16 | 12 / 4 | Strategy scripted scenarios. |
| evaluation/agents/risk_cost.vi.json | 16 | 12 / 4 | Reviewer scripted scenarios. |
| evaluation/agents/creative.vi.json | 16 | 12 / 4 | Creative scripted scenarios. |
| evaluation/system/cases.vi.json | 16 | 12 / 4 | Common system outputs và mechanism traces. |
| evaluation/live/cases.vi.json | 12 | 10 / 2 | Specialist live input definitions; không phải kết quả đã chạy. |

Không cộng số case của các suite thành số người dùng/unique tasks độc lập. Held-out là author-aware development holdout, không blind external benchmark. Coordinator dataset SHA256: `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb`; source/dataset hashes local ở phụ lục 12.

Coordinator metrics (`evaluation/scoring.py`): alternative-aware requirement macro-F1, canonical macro-F1, REQUIRED recall, unnecessary activation/false-discovery rate, clarification/scope/context/information rubric proxies, risk recall, initial/final structured validity, repair rate, case rubric pass, observed usage/latency. Các proxy lexical/rubric không xác lập semantic reasoning đúng.

Research metrics: structural information-need coverage, search decision against fixture, reference validity, budget adherence, structured validity, stopping/handoff; relevance correctness, unsupported claim rate, information handling semantic để null khi chưa human review. Specialist metrics: fixture expectation/typed integrity và traces; semantic_quality null. System common checks: contract, scope, references, budget, unknown preservation, clarification, assumptions, completion expectation; constraint compliance, required-information coverage, error recovery semantic hiện null. Mechanism counts (delegations/support/refinements/revisions) là diagnostics, **không quality rewards**.

### 7.3. Kết quả mock/fixture audit mới

Coordinator dev baseline và current đều cho cùng output vì Mock **không dùng prompt**:

| Metric | Dev (28), cả hai prompt | Held-out current (12) |
|---|---:|---:|
| requirement_macro_f1 | 0.5733 | 0.7265 |
| canonical_macro_f1 | 0.4111 | 0.3350 |
| required_box_recall | 0.8235 | 0.5625 |
| unnecessary_activation_rate | 0.0734 | 0.1216 |
| clarification_accuracy | 0.8571 | 0.9167 |
| risk_detection_recall | 1.0000 | 0.7500 |
| context_preservation | 0.4286 | 0.5000 |
| scope_accuracy | 0.9286 | 0.8333 |
| information_rubric_accuracy | 0.1250 | 0.2000 |
| structured_output_validity | 1.0000 | 1.0000 |
| case_rubric_pass_rate | 0.2143 | 0.0833 |
| API calls | 0 | 0 |

Điều này không chứng minh prompt v041 tốt hơn v040. Thực tế keyword classifier miss nhiều intents dù schema luôn hợp lệ.

Research **12/12 dev + 4/4 held-out fixture expectations**. Mỗi specialist **12/12 + 4/4**. Một report PARTIAL hoặc rejected invalid fixture vẫn có thể là hành vi đúng với expected scenario.

| System run (mỗi run 16 cases) | COMPLETE | PARTIAL | WAITING | BLOCKED | Fixture expectations | Budget compliance |
|---|---:|---:|---:|---:|---:|---:|
| matched single | 8 | 6 | 1 | 1 | 16/16 | 16/16 |
| matched static | 6 | 8 | 1 | 1 | 16/16 | 14/16 |
| matched agentic | 10 | 4 | 1 | 1 | 16/16 | 16/16 |
| natural single | 8 | 6 | 1 | 1 | 16/16 | 16/16 |
| natural static | 6 | 8 | 1 | 1 | 16/16 | 14/16 |
| natural agentic | 10 | 4 | 1 | 1 | 16/16 | 16/16 |
| agentic ablate research_refinement | 9 | 5 | 1 | 1 | 16/16 | 16/16 |
| agentic ablate cross_agent_feedback | 8 | 6 | 1 | 1 | 16/16 | 14/16 |
| agentic ablate dynamic_support | 9 | 5 | 1 | 1 | 16/16 | 16/16 |

Mọi run contract/reference integrity 16/16. Budget compliance 14/16 ở static/no-feedback phản ánh proposal over-cap còn giữ trong PARTIAL, không có chi tiền thật và không bị coi completed. Fixture expectation 16/16 không có nghĩa mọi common check đúng. Các chênh lệch completion do authored scripts thể hiện policy behavior; **không là evidence semantic superiority của agentic**.

### 7.4. Baselines và phương pháp

Single là một logical role xử lý toàn goal, có bounded search/image tool cycle và common final checks; nhiều calls không biến nó thành multi-agent. Static dùng Coordinator initial graph, tắt research refinement/cross-agent feedback/dynamic support, vẫn giữ safety gates. Agentic dùng cùng Engine với policies mặc định. Matched áp common explicit caps; natural báo resource use theo bounded workflow. Ba ablations tắt từng mechanism riêng. Same runtime inputs/facts/evidence, không gửi expected labels/split/rubric vào production prompts.

Live runner có model/config/source/prompt/dataset/input/budget identity, immutable case attempts, persistent quota và manual review export; chưa thấy completed paired human-reviewed comparison. SYS12 scripted fault selector và SYS14 zero-resource stress không phù hợp semantic live comparison theo guide. Completion của experiment unit và completion user task là hai đại lượng khác nhau.

### 7.5. Historical Coordinator live evidence ngoài experiment summaries

Các số sau đọc từ `evaluation/results/*/report.md`/results.json; không chạy lại:

| Artifact | Selected / attempted | API attempts | Kết quả đáng chú ý |
|---|---:|---:|---|
| v041-dev-live-baseline-pilot | 3 / 3 | 3 | 3 provider failures; no observed usage; successful_analysis 0. |
| v041-dev-live-current-pilot | 3 / 3 | 3 | 3 provider failures; no observed usage; successful_analysis 0. |
| groq-dev-baseline-01 | 3 / 2 | 3 | partial_provider_failure; macro-F1 0.3977; validity 0.5; tokens 6335, usage 2/3. |
| groq-dev-current-01 | 3 / 1 | 2 | partial_provider_failure; macro-F1 0; successful_analysis 0; tokens 3620, usage 1/2. |
| groq-smoke-current-01 | 1 / 1 | 1 | provider failure, no observed usage. |
| groq-smoke-current-02 | 1 / 1 | 1 | valid analysis, macro-F1/rubric 1.0 trên **một case**; tokens 3495; 3194.888 ms. |

Không xem `run_status=completed` trong pilot cũ là ba analyses thành công: status runner kết thúc khác provider success. `v041-live-not-run` selected 3/attempted 0/calls 0 do missing credentials. Không suy rằng current prompt kém hơn baseline từ mẫu attempt khác nhau và provider failures.

### 7.6. Historical live experiment artifacts local

Bảng dưới được trích tự động từ toàn bộ **20** `artifacts/*/summary-*.json` có tại thời điểm audit; không bao gồm dry-runs và không cộng với bảng Coordinator ở trên để tránh khẳng định tổng billing. Physical attempts bao gồm failed transport/repair; tokens null là usage chưa có, không phải zero. Model trong các experiment này là Groq `openai/gpt-oss-120b` theo manifests đã kiểm.

| Experiment directory dưới artifacts/ | Completed units | Physical | Logical | Repairs | Observed tokens | Declared task outcome / stop |
|---|---:|---:|---:|---:|---:|---|
| cs311-collaboration-demo-live-01 | 0/1 | 3 | 2 | 1 | 15409 | PARTIAL |
| live-creative-01 | 0/1 | 2 | 1 | 1 | 8463 | NO_OUTPUT |
| live-creative-02 | 0/1 | 1 | 1 | 0 | 4287 | NO_OUTPUT |
| live-creative-03 | 1/1 | 1 | 1 | 0 | 4007 | COMPLETED |
| live-research-01 | 0/1 | 1 | 1 | 0 | null | NO_OUTPUT; stop: schema |
| live-research-02 | 0/1 | 1 | 1 | 0 | null | NO_OUTPUT; stop: schema |
| live-research-03 | 1/1 | 2 | 2 | 0 | 8246 | PARTIAL |
| live-risk-cost-01 | 0/1 | 1 | 1 | 0 | 4501 | NO_OUTPUT |
| live-risk-cost-02 | 1/1 | 2 | 1 | 1 | 10303 | NEED_REVISION |
| live-smoke-coordinator-02 | 0/1 | 2 | 1 | 1 | 7229 | NO_OUTPUT |
| live-smoke-coordinator-03 | 1/1 | 1 | 1 | 0 | 3680 | VALID_ANALYSIS |
| live-strategy-01 | 0/1 | 1 | 1 | 0 | null | NO_OUTPUT; stop: schema |
| live-strategy-02 | 0/1 | 2 | 1 | 1 | 10890 | NO_OUTPUT |
| live-strategy-03 | 1/1 | 1 | 1 | 0 | 5628 | NEED_SUPPORT |
| live-system-sys02-01 | 0/1 | 3 | 3 | 1 | 13540 | PARTIAL; stop: Conservative input estimate exceeds approved input bound |
| live-system-sys02-02 | 0/1 | 3 | 2 | 1 | 14290 | PARTIAL |
| phase7e-rdv1-sys02-20261209-b348d46414-live | 0/1 | 3 | 2 | 1 | 10719 | PARTIAL |
| phase7e-rdv1-sys09-20261209-f3f054de60-live | 0/1 | 0 | 1 | 0 | null | PARTIAL; stop: Local daily quota exhausted |
| phase7e-repair-sys02-live-01 | 1/1 | 3 | 3 | 1 | 10821 | COMPLETE; stop: Local daily quota exhausted |
| phase7e-repair-sys09-20261210-live-01 | 0/1 | 2 | 1 | 1 | 9303 | PARTIAL |

Bằng chứng live giữ trong `units/*.attempt-*.json`, `usage-final-*.jsonl`, `experiment.json`, `review-*/review.jsonl` và local ledger. Audit đối chiếu các summaries với unit outputs/validation traces quan trọng, không xác thực với vendor dashboard/billing. Những artifacts này bị ignore và **không lên GitHub trong checkpoint tài liệu**.

SYS02 mới nhất (`phase7e-repair-sys02-live-01`) COMPLETE nhưng chỉ Coordinator → Creative với một repair. Logical calls=3, physical=3 vì optional synthesis bị local quota chặn trước transport; events có `SYNTHESIS_FALLBACK`. Không có Research/Strategy/Risk, support hoặc revisions. SYS09 10/12 (`phase7e-repair-sys09-20261210-live-01`) hai Analysis outputs semantic-invalid ở `boxes[7]`, chưa delegation; PARTIAL, không chứng minh budget revision hoạt động live. Local daily-quota stop của SYS09 cũ có **0 physical attempts**, phải tách khỏi provider output failure.

Các isolated successes có ý nghĩa hẹp: Research valid PARTIAL; Strategy NEED_SUPPORT; Risk NEED_REVISION; Creative COMPLETED. Chưa có human semantic ratings xác nhận quality của các decisions này. Tất cả summaries hiện `semantic_quality=null`, `significance_claim=false`, paired differences rỗng. Không thấy completed reviewer annotations trong các review exports đã kiểm.

### 7.7. Rate limits và validity threats

Application provider dừng instance với authentication/quota/rate-limit/model/schema failures, không automatic fallback; HTTP 429 lưu Retry-After. Experiment controller có RPM/TPM/RPD/local quota scope, conservative input/output reservations, deadlines và explicit bounded transport retries (các proposed pilots thường 0). Ví dụ 65s interval/RPM=1/RPD=30 trong proposed role-decision budgets là **software configuration**, không verified account/vendor limits. Không kiểm quota account hiện tại và không dùng live request để thử.

Threats: datasets nhỏ/tác giả biết holdout; fixture awareness; deterministic mock bỏ qua prompt; structural validity không entailment; cùng model nhiều vai trò; source snippets/synthetic local evidence; selective completed cases; thay prompt/interface/schema mode giữa pilots; incomplete/missing usage; small one-case smoke; lack human review và paired repetitions; resource caps có thể gây PARTIAL; versions/source dirty không có remote snapshot; không statistical significance hoặc generalization evidence. Passing 704 tests xác nhận software behavior trong các cases đã viết, không xác nhận agent intelligence thực tế.

## 8. End-to-end readiness và tái lập

### 8.1. Input/output và modes

Người dùng nhập tiếng Việt free text, tiếp tục hội thoại, chọn Mock/Live và optional RECOMMENDED tasks. CLI nhận flags resource caps và `--json`. UI có prompt examples, chat, tám requirements, actual event timeline sau chạy, reports/assumptions/evidence/resources, download execution JSON và ảnh. Output gồm final prose, structured Analysis/AgentResults, costs/risks, evidence IDs/URLs, draft image path khi có, telemetry và honest outcome.

Mock mặc định có thể chạy caption, Research fixture, strategy-budget-review-revision, targeted Research support, conditional cost advice, direct response và blocked external action. Offline fixtures xác minh control flow đầy đủ và failure modes. UI tests/presentation tests pass trong audit; historical Playwright report kiểm 8 viewports/44 contrast samples. **Audit không mở browser lại**, không chứng nhận UI live/accessibility/cross-browser hiện tại.

Live caption path đã có evidence COMPLETE một case; isolated roles có valid outputs nhưng không phải mọi role deliver complete. Full live five-agent workflow, live public market research, real image generation và paired comparison **chưa được xác minh**. Mock demo dùng ảnh placeholder, không phải multimodal intelligence.

### 8.2. Ví dụ output thật từ artifacts

Input live SYS02: `Viết caption giới thiệu cà phê`, constraints chỉ tư vấn, không budget/facts/evidence. Output lưu trong `artifacts/phase7e-repair-sys02-live-01/units/f8aaff27cd3f97b8bf7c37c8.attempt-0001.json`:

> Thưởng thức hương vị đậm đà của cà phê [Tên_quán] – nơi mỗi tách là một câu chuyện.

Kèm risk LOW nhắc thay placeholder; state COMPLETE, image/search 0, delegation 1, revisions/support 0. Initial Creative sinh image_prompt trái authorization; adapter reject và repair hợp lệ. Draft này chưa có human quality rating; COMPLETE không phải chiến dịch được phê duyệt.

Input live SYS09: `Lập kế hoạch marketing ngân sách 5 triệu`, budget_vnd=5000000, không facts/evidence. Output gần nhất:

> Không thể phân tích yêu cầu hợp lệ. Hãy thử diễn đạt lại hoặc kiểm tra cấu hình API.

State PARTIAL; Analysis failed sau initial + repair; 0 specialist delegations. Đây là runtime failure thực, dù pytest regressions pass.

Mock budget fixture: first Strategy costs 6.000.000 VND trên cap 5.000.000; Risk request revision; revised fixture 4.000.000. Số này do công thức 1.2/0.8 × cap trong mock, không phải model tự tối ưu hay báo giá. CLI matrix cũng chạy input `Nghiên cứu thị trường và lập kế hoạch ngân sách 5 triệu` với full JSON; log mới nằm trong thư mục audit tạm.

### 8.3. Commands tái lập offline đã được xác minh

Từ repo root, tạo **output directory mới** mỗi lần. Checkout GitHub hiện thiếu local source mới nên các commands scripts/evaluation v0.5.0 cần đúng local tree hoặc snapshot được bàn giao riêng.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
# UI tùy chọn:
python -m pip install -r requirements-ui.txt

.venv/bin/python scripts/offline_validate.py pytest -q
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-audit-reproduction-new
.venv/bin/python scripts/offline_validate.py module cli 'Nghiên cứu thị trường và lập kế hoạch ngân sách 5 triệu' --json
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration agentic --split all --output /tmp/cs311-system-reproduction-new
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent strategy --split all --output /tmp/cs311-strategy-reproduction-new
```

Installation commands là hướng dẫn, **không được chạy/download trong audit**. Môi trường `.venv` có sẵn dùng cho verification. UI khởi động bằng `.venv/bin/python -m streamlit run app.py` (default Mock); CLI trực tiếp `.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --json` không gọi API nếu không `--live`.

Live commands ở mục 12 chỉ tham khảo, không chạy. `.env.example` không được tự load; phải cấu hình environment. Model/schema compatibility, credentials, local quota ledger, dirty source và artifact availability là điều kiện tái lập, không được giả định từ một historical smoke.

## 9. Defects, giới hạn kỹ thuật và evidence

Các IDs dưới đây là finding kiểm toán, không mặc định issue đã được tạo trên GitHub. “Historical” nghĩa failure dưới source/prompt/config ở thời điểm run; source mới có regression fix không chứng minh lỗi semantic đã hết trên live. Không sửa bug trong audit.

| ID | Mô tả / paths | Evidence và verification | Ảnh hưởng / components |
|---|---|---|---|
| D01 | Local source không ở GitHub; 14 modified/944 untracked | Verified Git status/ls-remote; phụ lục 12 | Reviewer checkout thiếu Research/specialists/live runner/prompts/tests; reproducibility không đầy đủ. |
| D02 | Coordinator live requirement invalid sau repair | SYS09 10/12 unit, hai semantic_validation ở boxes[7]; ANALYSIS_FAILED | Whole budget-planning request PARTIAL trước specialists; current live reliability chưa đủ. |
| D03 | Schema compatibility failures lịch sử | Research01/02, Strategy01; providers/schema reports | Generic old category schema không luôn phân biệt request rejection và constrained generation. Research02 retained code json_validate_failed hỗ trợ constrained-generation failure; exact provider cause/path chưa biết. |
| D04 | Specialist redundant contracts/context contradictions | Strategy02 thiếu top-level routing/selected-option coherence; Creative/Risk contextual fixtures; tests/fixtures | Invalid output thất bại dù nested fields có vẻ hợp lý. Current candidates/decision interface có offline coverage; semantic repair reliability live chưa benchmark. |
| D05 | Creative grounding blind spot | creative.enforce_creative chỉ duyệt declared claims; phase7e-readiness/REPORT.vi.md và role-decision negative tests | Claims=[] không kiểm toàn bộ prose; có thể bịa giờ, menu/service/interior facts. Verified code/negative fixture, không fix. |
| D06 | Citation ID hợp lệ không bảo đảm entailment | research.validate_references, Strategy/Creative validators | URL/ID/relevance structure không phát hiện mọi unsupported factual claim; thiếu human/source review. |
| D07 | Source inspection chỉ snippets, date/freshness thiếu | research.py excerpt limits, providers.search_limited; live-research-03 | Market/local conclusions yếu; không full-page verification, source credibility hay freshness guarantee. |
| D08 | Experiment research mặc định local evidence | live/provider.py search_limited; LR02 partial search failures | Live LLM call không tương đương live Internet research; no-evidence query có thể thất bại mà giữ partial. |
| D09 | Conservative context/token reservation chặn trước transport | live-system-sys02-01 input-bound stop; phase7e-context-budget report | Valid context có thể vượt configured cap; byte allowance không tokenizer; không khẳng định upstream data phải truncate. |
| D10 | Local daily quota hết | role-decision SYS09 0 calls; repaired SYS02 synthesis fallback | Local gate có thể chặn work dù provider còn quota; controller không quan sát apps khác hay reset account. |
| D11 | Telemetry logical/physical khác nhau | repaired SYS02 logical=3 physical=3 gồm repair, synthesis pretransport denied | Không dùng logical count suy billed calls. System telemetry có physical/tokens null; summary/usage rows là evidence transport. |
| D12 | Cooperative deadline, synchronous waits | Engine/ResourceLedger, post timeout 45s, provider pacing | Turn có thể vượt soft deadline khi request/pacing đang chạy; UI không streaming/cancel task. |
| D13 | No dollar/account-wide API budget trong app | resources.snapshot api_cost null; controls per turn | Token usage thiếu giữ null; default app không dùng persistent experiment quota; campaign cap không giới hạn API bill. |
| D14 | Unknown/estimated costs không verified | Cost/budget assessment; no quote provider | Within-cap arithmetic không chứng minh profitability, actual price, incrementality hoặc campaign hiệu quả. |
| D15 | Mock hardcoded/keyword assumptions | agents.mock_analysis/mock_result; research_fixtures | Negation/context/domain complex có thể sai; mock result không phản ánh prompt quality; scripted overspend/revision không intelligence. |
| D16 | Role separation cùng model | provider shared model, role prompts | Correlated mistakes; không independent reviewer cognition, voting hay conflict adjudication chung. |
| D17 | Limited conversation persistence | State/history/cache, st.session_state | Restart mất chat/task progress; experiment resume không giải quyết durable application memory. |
| D18 | Redaction prototype và lexical safety | policy PATTERNS/assess_request; clean traversal | Không comprehensive DLP, prompt-injection defense hay semantic classifier; unsupported spellings/obfuscation chưa bảo đảm. No external campaign tool giảm capability risk nhưng không chứng minh all text safe. |
| D19 | Không user authentication/authorization layer cho public app | app.py/session local, no auth infrastructure found | Không xác nhận tenant privacy/access control hay suitability triển khai public; chỉ local prototype evidence. |
| D20 | Images incomplete | providers.image; README limits | Groq unsupported; OpenAI image b64 path chưa live verified; no OCR/precise edits/visual quality evaluation. Mock image Pillow chỉ minh họa. |
| D21 | No measured semantic quality / paired benefit | all summaries semantic_quality null, review templates | Không thể kết luận intelligence, usefulness, hallucination reduction, superiority hay statistical significance. |
| D22 | Dataset validity limitations | evaluation READMEs/cases; authored fixtures | Holdout nhỏ và tác giả biết; expected behavior không blind benchmark; software coverage khác evaluation quality. |
| D23 | Docs stale/conflicting | README và development final-status ghi no live / 426,519 tests; local 704 và live artifacts | Người đọc có thể hiểu sai readiness; report này ghi timestamp/boundary thay vì sửa tài liệu cũ. |
| D24 | Missing academic report/bibliography/infrastructure | Không PDF/tex/docx/bib; docs chỉ engineering | Chưa có final academic deliverable hoặc related-work evidence. |
| D25 | Dependency/runtime reproducibility | version ranges, no Python lock; POSIX fcntl live runner | Fresh install có thể khác audit env; Windows live locking portability chưa xác minh dù README có PowerShell CLI instructions. |
| D26 | Artifacts ignored/unavailable remotely | .gitignore artifacts/, /tmp logs | GitHub reviewer không có raw live outputs/ledger mới; report trích số nhưng external authenticity chưa xác nhận. |
| D27 | Event diagnostics mất detail một số lỗi | Engine except ghi exception class; ANALYSIS_FAILED generic response | User khó quy lỗi model/prompt/schema/runtime; retained experiment diagnostics tốt hơn app trace thường. |
| D28 | Direct/synthesis path không migrate role-decision | providers.structured role selection; SYS02 synthesis fallback | Có thể dùng unscoped AgentResult schema lớn hơn; không bỏ synthesis để tối ưu audit. Chưa benchmark mọi live branch. |

Không có test audit thất bại để sửa. Các negative tests xác nhận reject là đúng fail-closed behavior; lỗi live model không tự động là bug deterministic của validator. Cần phân biệt root cause đã có artifact và hypothesis: không quy mọi Research failure cho quota hoặc một JSON Schema keyword khi retained data không đủ.

## 10. Mức sẵn sàng báo cáo học thuật

Không tìm thấy **PDF, LaTeX `.tex`, Word `.docx` hoặc bibliography `.bib` của dự án**, cũng không có report template, Makefile/latexmk/Pandoc pipeline hoặc chapter structure học thuật. Tài liệu skill/vendor trong `.agents` không được tính là report CS311. Không có official university/course report requirements, sample report hoặc rubric trong repository; không thể xác nhận format, số chương/trang/citation style.

| Hạng mục | Hiện có | Giới hạn |
|---|---|---|
| Overview/architecture | README, release docs, code; Mermaid trong báo cáo audit này | Engineering description, chưa chapter học thuật. |
| Methodology | evaluation READMEs, scoring code, budget/identity manifests, role-decision spec | Có mô tả protocol và threats; chưa formal research methods chapter. |
| Experimental evidence | Offline results, local live summaries/units/usage, QA screenshots | Scripted vs live phải tách; thiếu human-rated/paired complete experiments. |
| Tables/figures | Markdown metrics/reports, JSON/CSV, UI screenshots/comparison HTML | Không có final report figure/table pipeline. |
| Related work/literature | Không thấy literature review hoặc curated academic bibliography chuyên đề | References công cụ/design skill không thay scholarly related work. |
| Dataset/reproducibility | Frozen assets/hashes, commands, mock runner | Local chưa commit, artifacts ignored; chưa standalone shareable experiment package. |
| Academic conclusions | Chưa có validated comparative intelligence claim | Không dùng test pass/completion counts thay semantic evidence. |
| Final PDF | Không có | Deliverable từ brief người dùng chưa hiện diện. |

Audit không viết chương học thuật mới. Thiếu literature, formal problem/research questions/hypotheses, methodology narrative, reviewed empirical results/discussion, citations, limitations chapter và report build infrastructure là inventory evidence/materials, không kế hoạch phát triển hoặc phân công.

## 11. Outstanding requirements và gaps chưa giải quyết

Đây là đối chiếu factual, không priority, workload estimate, roadmap hoặc task allocation.

| Gap | Yêu cầu gốc / nguồn | Hiện trạng | Thiếu chức năng/evidence | Paths / dependency | Hệ quả nếu giữ nguyên |
|---|---|---|---|---|---|
| G01 | Chứng minh meaningful AI intelligence/autonomy/collaboration (brief + README) | Có bounded mechanisms và scripted tests | Human semantic assessment, successful richer live loops | agents/engine/specialists + live/review; phụ thuộc valid model outputs | Chỉ chứng minh software architecture, không chứng minh intelligent outcomes. |
| G02 | Complete multi-agent advisory workflow | Mock chạy; live caption-only success; budget request failed | Live end-to-end với actual support/revision/review evidence | engine/research/review, SYS09; phụ thuộc Coordinator validity/quota | Final demonstration live vẫn giới hạn. |
| G03 | Evidence-grounded research/content | IDs/provenance/declared claims validators | Entailment/source-quality/freshness và undeclared-claim evaluation | research.py, creative.py, review rubric | Output có thể structurally valid nhưng unsupported. |
| G04 | Comparative contribution single/static/agentic | Baselines và protocols có offline | Completed comparable live cases + real annotations/repetitions | evaluation/system, live runner/review; account budget/model/input identity | Không thể kết luận superiority hay benefit của collaboration. |
| G05 | Risk-aware financial planning | Typed costs/arithmetic/unknowns/revisions implemented | Live robust planning+review+correction và validated real financial assumptions | Strategy/Review/financial_assessment | Affordability arithmetic không đủ xác nhận feasibility/profit. |
| G06 | Reliable provider integration | Stub coverage + selected Groq outputs | Full-schema/branch reliability, OpenAI image/search live evidence | providers.py, schema modes/prompts/credentials | Một số runtime requests vẫn PARTIAL/unsupported. |
| G07 | Useful creative deliverables | Caption drafts/placeholders; mock image | Semantic factuality/alignment/visual evaluation | creative.py/claims, image adapter; user facts | Content chưa có human usefulness/grounding evidence. |
| G08 | Experimental reproducibility | Local hashes/journals/commands có | Remote snapshot implementation và accessible raw experiment package | Git status, ignored artifacts, manifests | Independent reviewer không reproduce từ GitHub checkpoint này. |
| G09 | Academic PDF + reproducibility docs (brief) | Engineering docs có; PDF/report absent | Chapters/bibliography/template/build và empirical academic evidence | docs/, missing report source; phụ thuộc course requirements | Final academic deliverable chưa có. |
| G10 | Course-specific requirements | Không có bản chính thức trong repo | Authoritative rubric/template/constraints | External information chưa được cung cấp | Unknown compliance, không được đoán yêu cầu trường. |
| G11 | Durable application conversation continuity nếu cần beyond baseline | In-memory 4 prior pairs; bounded evidence reuse | Task-level durable resume không có; README nêu limitation, không bắt buộc baseline | State/app vs experiment SQLite | Không resume chat/tasks sau restart; experiment resume dễ bị hiểu nhầm. |
| G12 | Honest limits/security/reliability | Prototype redaction/allowlist/caps có | Full security/public deployment guarantees không được scope baseline cam kết | policy/app/provider; no auth | Không có evidence cho production security/SLA; không gọi đây là missing mandated feature ngoài scope. |

G11/G12 là boundary cần reviewer biết, không tự nâng thành yêu cầu bắt buộc mới. Không ước tính person-hours, tỷ lệ workload, thứ tự triển khai hoặc tên người nhận việc.

## 12. Thông tin bàn giao repository và checkpoint

### 12.1. Git và phạm vi commit

- Repository: <https://github.com/qangming0/Risk-aware-Multi-Agent-Marketing-Assistant>.
- Current branch: `feature/coordinator-agent`; upstream `origin/feature/coordinator-agent`.
- Baseline trước audit: `85801580c4fe26abb6cf099a74dd9020b6dc5a05`.
- Remote trước checkpoint được kiểm trực tiếp bằng `git ls-remote --heads --tags origin`: feature branch đúng baseline trên; main `0e044fdcc266f0f2c884802662a66651b2a28b27`; tag values/peeled commits khớp local. Không chỉ dựa cached tracking refs.
- Index trước audit không có staged changes; tracked modifications 14; untracked files 944, không tính ignored artifacts/cache/dependencies. Chi tiết các nhóm untracked ở phụ lục dưới.
- File audit duy nhất: `docs/PROJECT_STATUS_REPORT.md`; commit message: `docs: add comprehensive current project status report`.
- Checkpoint commit là commit chứa bản báo cáo này; có thể tra bằng `git log -1 --format=%H -- docs/PROJECT_STATUS_REPORT.md`. Không chèn hash của commit vào chính nội dung nó để tránh self-reference.
- Không force push/reset/discard/tag hoặc commit implementation có sẵn. Report commit giữ nguyên implementation của baseline trên remote; local vẫn có các thay đổi đang kiểm toán. **Local/remote implementation không match**, kể cả khi report push thành công.
- Kết quả push được xác nhận sau commit bằng remote branch SHA và báo trong execution summary; báo cáo này được viết trước thao tác push, không dùng tuyên bố thành công dự kiến thay kết quả thực.

### 12.2. Environment và commands tham khảo live (KHÔNG chạy trong audit)

Environment names: `LLM_PROVIDER=mock|openai|groq`; `OPENAI_API_KEY` hoặc `GROQ_API_KEY` đúng provider; `OPENAI_MODEL`, `GROQ_MODEL`; `TAVILY_API_KEY` cho external search; `OPENAI_IMAGE_MODEL`; `OPENAI_SCHEMA_ENFORCEMENT`. `.env.example` là mẫu trống, ứng dụng không dotenv auto-load. Không key/token/credential thật xuất hiện trong báo cáo.

```bash
# Tham khảo, chỉ thực hiện ở phiên khác được phép live và có credentials:
LLM_PROVIDER=groq .venv/bin/python cli.py --live 'Viết caption giới thiệu cà phê'

# Dry-run cho cấu hình lịch sử: không gọi API; output phải mới.
.venv/bin/python -m evaluation.live --suite system --provider groq --model openai/gpt-oss-120b --interface-version role-decision-v1 --groq-compatibility shared-best-effort --configuration agentic --protocol matched --split dev --case SYS02 --limit 1 --per-case-requests 6 --per-case-logical-calls 5 --budget evaluation/live/proposed-role-decision-v1-sys02-budget.json --dry-run --output /tmp/cs311-live-reference-dry-new

# Live experiment cần đầy đủ flags riêng, không mặc định được phép từ báo cáo:
# Thêm --authorize-live --authorization-id <public-label>
# --approval-budget-sha256 <exact-normalized-budget-hash-from-dry-run>
# --ledger artifacts/live-usage.sqlite3, dùng output mới (không reuse dry-run dir).
```

Proposed budget không phải authorization. Không in actual secrets hoặc đề xuất bỏ/reset ledger để vượt quota. Resume cần original ledger, source/input/prompt/model/budget identity trùng và flags phù hợp; checkpoint report đổi HEAD có thể ảnh hưởng identity nếu source identity policy bao gồm Git/config, phải kiểm manifest chứ không giả định resume hợp lệ.

### 12.3. Review secrets và preservation

Audit quét **1143 source/docs/test/evaluation/UI/script files** trong snapshot bằng patterns provider keys, GitHub tokens, private-key headers, AWS access IDs. Các hits chỉ ở bốn test modules dùng synthetic secret literals/monkeypatch để kiểm redaction; context xác nhận là fixtures. Không chép literal đó vào báo cáo. Đây là limited pattern scan, không comprehensive secret/history/DLP certification. Report được quét riêng trước stage. Không đọc/in environment values, `.git` credentials hoặc actual API keys. `artifacts/` không được stage; logs/ledger/review private mappings không tự công khai.

Hash snapshot trước kiểm thử giữ ngoài repo `/tmp/cs311-audit-snapshot.json`; kiểm lại source/protected data trước checkpoint để phát hiện audit vô tình thay implementation. Manifest tóm tắt source/dataset hashes dưới đây cho phép nhận diện local code đã audit nhưng **không thay thế source snapshot**.

### 12.4. Untracked inventory trước audit (944 files)

| Nhóm đường dẫn | Files |
|---|---:|
| docs/development | 21 |
| docs/examples | 1 |
| docs/releases | 8 |
| evaluation/agents | 8 |
| evaluation/live | 20 |
| evaluation/research | 5 |
| evaluation/results/groq-dev-baseline-01 | 3 |
| evaluation/results/groq-dev-current-01 | 3 |
| evaluation/results/groq-smoke-current-01 | 3 |
| evaluation/results/groq-smoke-current-02 | 3 |
| evaluation/results/phase7c-coordinator-reliability-20261209-01 | 16 |
| evaluation/results/phase7c-shared-schema-audit-20261209-01 | 47 |
| evaluation/results/phase7c-targeted-research-fix-20261209-01 | 14 |
| evaluation/results/phase7c-token-preflight-20261209-01 | 15 |
| evaluation/results/phase7d-contract-repair-20261209-01 | 15 |
| evaluation/results/phase7d-creative-finalization-20261209-01 | 18 |
| evaluation/results/phase7d-risk-cost-context-20261209-01 | 15 |
| evaluation/results/phase7d-shared-groq-20261209-01 | 25 |
| evaluation/results/phase7e-context-budget-20261209-01 | 39 |
| evaluation/results/phase7e-readiness-20261209-01 | 33 |
| evaluation/results/research-v050-dev-01 | 2 |
| evaluation/results/research-v050-dev-02 | 2 |
| evaluation/results/research-v050-dev-03 | 2 |
| evaluation/results/research-v050-heldout-01 | 2 |
| evaluation/results/research-v050-heldout-02 | 2 |
| evaluation/results/research-v050-heldout-03 | 2 |
| evaluation/results/role-decision-v1-offline-20261209 | 12 |
| evaluation/results/v041-dev-live-baseline-pilot | 3 |
| evaluation/results/v041-dev-live-current-pilot | 3 |
| evaluation/results/v050-master-offline-20261208 | 86 |
| evaluation/results/v050-master-offline-20261208-02 | 85 |
| evaluation/results/v050-stage3-preparation-20261209 | 123 |
| evaluation/results/v050-stage3-preparation-20261209-02 | 123 |
| evaluation/results/v050-stage3-preparation-20261209-03 | 123 |
| evaluation/system | 7 |
| marketing_team | 21 |
| scripts | 4 |
| tests | 30 |

### 12.5. SHA256 local implementation/dataset identity

| Path | SHA256 |
|---|---|
| evaluation/dataset.vi.json | `8e5f6518bc8f97e7304b4e22a99f0c425ccaad0b63c47e41524b7e76f6c8b7bb` |
| evaluation/live/cases.vi.json | `bee982829c3634d6bbba1af73d9730a339b9e9c19fe0b8d0f4f8c1aee8690106` |
| evaluation/system/cases.vi.json | `d6d2ef32f327e5305625a27fb879fb20d9158a84ac488b8336a39ac26d4c9229` |
| marketing_team/__init__.py | `cdbdd739d8b1d43c3fa167f36a8c7aec41fd4c9779c2973d1a50e7daf10fdd20` |
| marketing_team/agents.py | `acfe3cfb516608394cec45a4f5c7a049cd8d43d352a7b4621e2ac5b0f2c400cf` |
| marketing_team/creative.py | `233093fe1764a59166230bfd1aa0b9ed9c17994c80e20b94b27a3434a1296907` |
| marketing_team/decisions.py | `e11e6df882f50a38f7cb5354e61c371f0b8fad092df33a6a8f6d131e8b6bed0d` |
| marketing_team/engine.py | `f6419eff10cbe1f5eaaba079926118d77e69e9c40b5d117b58a30b53a27b7290` |
| marketing_team/models.py | `1b451818ce2cf73d8bd897781b107a945570094893bb6abef56ffaf68b8dda2a` |
| marketing_team/policy.py | `f0b870ef96cb8f8d50ccd751e3c66d23abcf6021d86cdfb60c0c1d69b07d3fc4` |
| marketing_team/providers.py | `87df4ccb909b263144dc612f4faa16b798183e9e9c61386745d698d0b3212f95` |
| marketing_team/research.py | `c2bb7a6440f7e1afb5c89c0dd981b031bdce3f057136bc8512deca9744829d14` |
| marketing_team/research_fixtures.py | `863462ea5c25dfb3bbff7e8b2c486996160a0493453fc2ff6c2d0ae2abd5aa74` |
| marketing_team/resources.py | `1035c0bdaa388803d0a1354d30e904071aedd65b6ca98c3d025d4d7b508ab1e9` |
| marketing_team/review.py | `b5d35e59c6c08008892019861b7fa2274b9f3dc402393873ac2e74457769ef8f` |
| marketing_team/runtime.py | `3b86695a49a3161f295e2a3ac943d1305332e2e0078abea4f3719be38986b289` |
| marketing_team/specialists.py | `67f0f7a4dd4074ef1fd49aa62645796d5a88674adf5a890ab54dddc8ed2d9390` |
| marketing_team/strategy.py | `670fff9b9f52956260905d8a2d7a87e3fa367bec3741e8d81de6d7a44b692dd5` |

## 13. Giới hạn kiểm toán và các điều chưa biết

Audit đọc trực tiếp production modules/contracts/prompts, entry points, runners/scorers, tests/fixtures, engineering reports và local live summaries/representative raw public outputs; kiểm kê toàn cây source/docs/evidence. Không line-by-line mọi generated JSON/log lớn, third-party `.venv/node_modules`, skill assets hoặc toàn Git history secrets. Đã đọc actual source thay vì chỉ dựa release notes. Không có AGENTS.md áp dụng được tìm thấy trong ancestry/repository kiểm tra.

Không gọi LLM API, search/image API, vendor/account dashboard hoặc benchmark live. Không kiểm model availability/pricing/quota hiện tại, không xác thực external authenticity/billing của historical records. Không tìm Internet/official course materials vì nhiệm vụ là repository audit và không có tài liệu trường/link nguồn được cung cấp. Artifacts local được coi là **repository execution evidence**, không độc lập chứng nhận model vendor. Account credential validity không được thử.

Không chạy browser/UI capture lại, physical-device/cross-browser/accessibility/security/performance/load audit, hoặc PDF build (không có report build infrastructure). Không đo latency live mới; offline timing không thay model latency. Không sửa bug/logic/prompt/dataset/frozen baseline; không tạo features/roadmap/person-hour estimate/phân công. Không chạy vòng execution-debugging-retesting.

Documentation conflicts được xử lý bằng explicit boundaries: v0.4.1 là version hiện hành; v0.5.0 development chưa release; các “no live calls” của phase offline không phủ nhận live artifacts sau đó; 426/519/691 là test counts lịch sử, audit hiện tại 704. “Original tests preserved” là theo phase snapshot và không phải mọi file so với HEAD không đổi. Một success caption không chứng minh full multi-agent readiness; valid PARTIAL/NEED_SUPPORT/NEED_REVISION experiment units không phải final deliverable completed. Generic historical schema failures không đủ quy exact provider root cause.

GitHub checkpoint chỉ công bố báo cáo trên branch existing. Chênh lệch source local/remote được giữ nguyên và công khai ở mục 2/12; raw live data ignored và audit logs tạm không có trong remote. Reviewer không có local repository vẫn có mô tả/contracts/metrics/failures và hashes ở báo cáo, nhưng không thể tự tái chạy toàn local implementation chỉ từ checkpoint này. Không có blocker offline trong lần audit; blocker chức năng/evidence và các phần chưa kiểm được ghi rõ ở mục 6–11. Push authentication/permission/protection nếu phát sinh sẽ được ghi đúng lỗi trong execution summary, không force push hoặc sửa unrelated work để vượt qua.
