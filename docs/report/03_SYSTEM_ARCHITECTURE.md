# Chương 3. Kiến trúc hệ thống

## 3.1. Mục tiêu kiến trúc

Risk-aware Multi-Agent Marketing Assistant nghiên cứu cách tổ chức các AI Agent để chuyển yêu cầu marketing diễn đạt bằng ngôn ngữ tự nhiên thành quá trình phân tích, lựa chọn công việc và tạo khuyến nghị có kiểm soát. Miền ứng dụng là hoạt động marketing của quán cà phê và cơ sở F&B nhỏ. Trọng tâm kiến trúc nằm ở việc phân chia quyết định, trao đổi thông tin và kiểm soát thực thi; hệ thống không tự đăng nội dung, chạy quảng cáo, thanh toán hoặc giao tiếp với khách hàng.

Một yêu cầu có thể chỉ cần bản nháp nội dung, trong khi yêu cầu khác cần nghiên cứu, xây dựng phương án và đánh giá ngân sách. Vì vậy, kiến trúc sử dụng nhiều vai trò chuyên môn với cơ chế ủy nhiệm phụ thuộc ngữ cảnh, thay vì một chuỗi tác vụ cố định cho mọi đầu vào. Coordinator xác định nhu cầu ở mức ngữ nghĩa; các chuyên gia xử lý phần việc được giao và phản hồi khi thiếu thông tin hoặc cần sửa phương án. Việc tách vai trò tạo điều kiện quan sát quyết định và phản hồi theo từng chức năng. Nó không tự chứng minh các vai trò có nhận thức độc lập hoặc đưa ra kết quả tốt hơn một mô hình đơn.

Các mục tiêu kiến trúc gồm bảo toàn nguồn gốc thông tin, phân biệt dữ kiện với giả định, đưa rủi ro và giới hạn ngân sách vào quá trình tư vấn, và giới hạn quyền tự chủ bằng hợp đồng dữ liệu cùng chính sách thực thi. Evidence-grounded decision-making được hỗ trợ bằng evidence records và kiểm tra tham chiếu, nhưng mức hỗ trợ này chưa bao hàm kiểm chứng ngữ nghĩa mọi phát biểu. Traceability và reproducibility được hỗ trợ qua trạng thái có kiểu, sự kiện thực thi, nhận diện prompt/dataset/configuration và hạ tầng đánh giá. Đây là các cơ chế kiến trúc có thể kiểm tra; hiệu quả của chúng đối với chất lượng quyết định cần bằng chứng thực nghiệm riêng.

## 3.2. Kiến trúc tổng thể

Hệ thống được tổ chức thành lớp giao diện, lớp suy luận theo vai trò, lớp điều phối và trạng thái, lớp tích hợp provider/công cụ, cùng hạ tầng đánh giá. `cli.py` cung cấp giao diện dòng lệnh; `app_supervisor.py` tái sử dụng `app.py` và `ui/` để cung cấp hội thoại Streamlit với supervisor-v2, trình bày kết quả, báo cáo và trace. Các entry points cùng sử dụng `Engine` trong `marketing_team/engine.py`, tránh duy trì hai cơ chế điều phối khác nhau.

Bản tích hợp cuối sử dụng Lightweight Supervisor-based Multi-Agent System with Bounded Collaboration. Coordinator sinh `CoordinatorDecisionV2` với mục tiêu và các công việc được chọn. Bộ chuyển đổi Python tạo canonical `Analysis` và quan hệ vai trò hữu hạn; LLM không sinh đồ thị dependency. Bốn chuyên gia gồm Research, Strategy, Risk & Cost và Creative nhận sản phẩm thực tế qua Shared State, chạy tuần tự trong cùng tiến trình. `app.py` và đường Coordinator Analysis cũ được giữ riêng để tái lập baseline.

![Hình 3.1 — Kiến trúc tổng thể](figures/figure-3-1-system-architecture.svg)

**Hình 3.1. Kiến trúc tổng thể của hệ thống.** Mũi tên thể hiện quan hệ gọi hoặc chuyển dữ liệu; các chuyên gia được lựa chọn có điều kiện, không bắt buộc đều chạy trong một yêu cầu. Provider layer là adapter dùng chung; công cụ bên ngoài chỉ được gọi qua quyền và chính sách của runtime.

`marketing_team/providers.py` cung cấp MockProvider và live adapters OpenAI, Groq và Gemini (`LLM_PROVIDER=mock|openai|groq|gemini`); `policy.py`, `runtime.py`, `resources.py` thực thi allowlist, giới hạn và accounting. Trong application, Research có thể sử dụng public search và Creative có thể yêu cầu ảnh nháp nếu được cho phép. Hạ tầng `evaluation/` bao quanh application để chạy fixture hoặc experiment, thu kết quả và cung cấp công cụ review. SQLite quota ledger của experiment không đóng vai trò cơ sở dữ liệu hội thoại của ứng dụng.

## 3.3. Kiến trúc năm Agent

Năm Agent là năm vai trò logic được biểu diễn bằng instructions, ngữ cảnh đầu vào, typed output và cơ chế xử lý tương ứng. Chúng có thể sử dụng cùng một provider và cùng một model. Kiến trúc hiện tại không yêu cầu năm mô hình độc lập, năm process hoặc năm endpoint riêng.

**Bảng 3.1. Vai trò và quan hệ thông tin của năm Agent.**

| Agent | Trách nhiệm kiến trúc | Đầu vào chính | Đầu ra và phụ thuộc |
|---|---|---|---|
| Coordinator | Diễn giải mục tiêu, chọn công việc và nhu cầu thông tin | Query, lịch sử giới hạn, previous brief, facts/constraints | `CoordinatorDecisionV2`; Python chuyển sang canonical Analysis; DIRECT/CLARIFY không là specialist task |
| Research | Lập kế hoạch thông tin, truy vấn, chọn evidence, tổng hợp và đánh giá mức đầy đủ | Task, information needs, constraints, evidence hiện có, support context | `ResearchPlan`, `ResearchReport`, evidence và handoff cho downstream |
| Strategy | Sinh phương án, lựa chọn hoặc trì hoãn lựa chọn, xác định nhu cầu hỗ trợ | Tasks, budget, facts/evidence, prior results và feedback | `StrategyReport`, selected option, costs, support request hoặc kết quả có điều kiện |
| Risk & Cost | Review proposal theo rủi ro và chi phí, đề nghị sửa khi cần | Proposal/results, evidence, financial context tính bởi Python, proposal identity | `ReviewReport`, verdict, issues, correction và revision target |
| Creative | Lập brief và tạo nội dung/image prompt theo task được giao | Facts, evidence, Strategy/Review có liên quan, constraints và feedback | `CreativeReport`, bản nháp, declared claims, placeholders và self-assessment |

Risk và cost là hai nhu cầu nhưng thuộc cùng một vai trò; tương tự, content và image thuộc Creative. Điều này cho phép gộp công việc cùng vai trò khi các dependencies tương đương. Quan hệ thông tin có tính điều kiện: Creative có thể chạy trực tiếp cho caption đơn giản, hoặc nhận phương án và review upstream trong yêu cầu phức tạp. Research không phải bước tiền xử lý bắt buộc cho mọi nội dung.

Phạm vi chương này là cấu trúc và các interface giữa vai trò. Chi tiết prompt design, quá trình ra quyết định của từng Agent và phân tích collaboration theo tình huống được trình bày trong [Chương 4 — Thiết kế Agent và cộng tác](04_AGENT_DESIGN_AND_COLLABORATION.md).

## 3.4. Decision Model và điều phối

Wire contract hiện hành là `CoordinatorDecisionV2`: goal, scope, mode, tasks, budget_vnd, constraints, facts, assumptions, missing_information và question. Scope gồm IN_SCOPE/MIXED/OUT_OF_SCOPE; mode gồm DIRECT/DELEGATE/CLARIFY/BLOCKED. Mỗi task chỉ có task, objective, input_source và needs_evidence; loại task là research/strategy/review/content/image. Missing information có impact BLOCKING/CONDITIONAL/OPTIONAL; facts chỉ có nguồn user/context. Contract không chứa dependencies hoặc tám inactive boxes. Canonical Analysis bên trong vẫn có tám Requirement Boxes để dùng lại scheduler và historical interfaces.

LLM chọn công việc theo ngữ nghĩa; adapter kiểm role-compatible inputs và producer, tạo Strategy → Risk & Cost khi có ngân sách. Runtime cũng yêu cầu review khi sản phẩm phát sinh financial exposure/material risk. Risk & Cost đánh giá phương án hiện tại, không phân bổ ngân sách thay Strategy. Creative nhận user brief hoặc đúng proposal/review tương ứng. DIRECT chứa chi phí chưa được review được giữ PARTIAL, không tự kích hoạt specialist. Trong supervisor mode không có dependency promotion do finalization; cơ chế normalize cũ chỉ dùng cho historical path.

Decision Model là thành phần điều phối xác định trong Python, **không phải AI Agent thứ sáu**. Engine lựa chọn các task `PENDING` có dependencies sẵn sàng, ưu tiên theo mức necessity và thứ tự cố định Research, Strategy, Risk, Cost, Content, Image. Các box cùng role và cùng tập dependencies có thể tạo thành một invocation. Một Research `PARTIAL` chỉ cho downstream đi tiếp khi report xác nhận `downstream_may_proceed`; trạng thái partial thông thường không tự thỏa dependency.

Supervisor cho phép tối đa một support round có yêu cầu Research actionable. Specialist nhận evidence/handoff và kết quả trước khi tiếp tục; không có recursive delegation hoặc arbitrary reassessment. Khi reviewer yêu cầu sửa, runtime lưu proposal và feedback, cho tối đa một revision cùng một re-review trên phiên bản mới. Review cũ không được chuyển sang proposal mới hoặc lượt đổi budget. Với nhiều đối tượng review, MVP chỉ xử lý một mục tiêu chính và ghi rõ các mục tiêu deferred, không tuyên bố đã duyệt toàn bộ.

Vòng điều phối dừng khi không còn pending work, có clarification blocking, không còn task sẵn sàng, hoặc chạm giới hạn thực thi. Vì counter, retry và revision đều có trần, workflow không cho phép vòng support/revision vô hạn trong cấu hình được cài đặt. Deadline vẫn là cooperative; điều này không tương đương khả năng ngắt cứng một HTTP request đang chờ.

![Hình 3.2 — Luồng thực thi](figures/figure-3-2-execution-flow.svg)

**Hình 3.2. Vòng đời baseline lịch sử, giữ để đối chiếu.** Nhãn eight requirement boxes/normalize thuộc historical interface; supervisor hiện hành dùng compact decision và adapter ở Hình 3.7. Các nhánh clarification và policy block có thể kết thúc sớm. Feedback hợp lệ quay về bước lên lịch; feedback không hợp lệ hoặc hết giới hạn được phản ánh trong trạng thái chưa hoàn thành. Review được kích hoạt theo nhu cầu và policy, không áp đặt cho mọi caption.

## 3.5. Kiến trúc dữ liệu và Shared State

Pydantic contracts trong `marketing_team/models.py` là ranh giới trao đổi dữ liệu giữa model và chương trình. `Contract` từ chối field ngoài schema; khi validation có ngữ cảnh LLM, các field phải xuất hiện tường minh thay vì được ngầm điền default. Schema validation kiểm hình dạng, enum và quan hệ dữ liệu; các guards ở specialist modules kiểm quan hệ với runtime context.

**Bảng 3.2. Các nhóm dữ liệu dùng trong quá trình thực thi.**

| Nhóm | Đối tượng và thông tin đại diện | Vai trò |
|---|---|---|
| Yêu cầu và ngữ cảnh | Query, `ExecutionContext`, `Analysis`, `Requirement`, `Information` | Goal, facts, constraints, assumptions, necessity, thông tin thiếu |
| Kết quả Agent | `AgentResult`, `ResearchReport`, `StrategyReport`, `ReviewReport`, `CreativeReport` | Typed handoff, lựa chọn, verdict, draft và limitations |
| Evidence | `ResearchEvidence`, findings, assessments, `evidence`, `evidence_provenance` | IDs, URL, excerpt, query, ngày, relevance và nguồn gốc |
| Ngân sách | `Cost`, `BudgetAssessment`, `CostAssessment` | Cap, số tiền biết/ước tính, khoản chưa biết, feasibility |
| Feedback | `SupportRequest`, `FeedbackRecord`, support/revision contexts | Yêu cầu bổ sung, target, previous result/review và correction |
| Thực thi | `statuses`, `counters`, `Event`, telemetry, termination reason | Tiến độ từng box, giới hạn, trace và kết quả toàn lượt |

![Hình 3.3 — Luồng dữ liệu và Shared State](figures/figure-3-3-shared-state.svg)

**Hình 3.3. Trao đổi dữ liệu thông qua Shared State.** Engine dựng ngữ cảnh riêng cho task từ dữ liệu chung và những kết quả có liên quan. Specialist trả đối tượng có cấu trúc; Python kiểm hợp lệ trước khi ghi vào state. Feedback được lưu thành context phục vụ lần thực thi kế tiếp.

`State.results` ánh xạ box tới kết quả; một kết quả có thể phục vụ nhiều box được gộp. Engine tạo payload gồm tasks, constraints, information, budget, prior results có liên quan và evidence. Review nhận thêm financial context/proposal identity; Creative nhận identity của Strategy và Review. Các định danh dựa trên hash giúp phát hiện review hoặc draft gắn với upstream đã cũ, nhưng không chứng minh nội dung proposal đúng về ngữ nghĩa.

`Information` phân biệt origin và verification, chẳng hạn dữ kiện do người dùng cung cấp khác với giả định chưa kiểm chứng. `Cost` phân biệt `USER_STATED`, `ESTIMATE`, `UNKNOWN`; số tiền chưa biết được biểu diễn bằng `null`. Ngân sách bằng không là giá trị hợp lệ, khác với không có ngân sách. Phần mềm không được thay unknown thành zero để suy luận phương án đủ tiền.

Persistence của ứng dụng giới hạn ở bộ nhớ phiên. Mỗi lượt tạo State mới, có thể giữ session ID, previous Analysis và tối đa bốn cặp query/response trước đó. Evidence từ lượt trước chỉ được carry trong giới hạn mặc định sáu records/6.000 ký tự và ghi rõ relevance/freshness chưa xác minh. Streamlit dùng `session_state`, CLI truyền previous State trong vòng hội thoại. Không có durable task checkpoint để phục hồi sau restart. Experiment resume và SQLite ledger là persistence của quá trình đánh giá, không bổ sung long-term memory cho Agents.

## 3.6. Luồng điều khiển và vòng đời thực thi

Đầu vào được redaction và kiểm phạm vi advisory-only trước khi phân tích. Yêu cầu chỉ chứa hành động ngoài phạm vi có thể bị chặn; yêu cầu hỗn hợp chỉ giữ phần tư vấn được phép. Đây là lexical prototype guard, không phải bộ phân loại an toàn ngữ nghĩa tổng quát. Với đầu vào hợp lệ, Coordinator tạo CoordinatorDecisionV2; adapter kiểm user context và tạo canonical Analysis, Engine kiểm kế hoạch. Historical interface vẫn tạo Analysis trực tiếp và dùng normalize cũ. Nếu phân tích thất bại sau các cơ chế validation/repair hiện có, lượt trả `PARTIAL` thay vì giả định đã hiểu yêu cầu.

Luồng tổng quát được thể hiện tại Hình 3.2.

Engine đánh giá mức ảnh hưởng của thông tin thiếu theo task. Thông tin blocking tạo câu hỏi và outcome `WAITING`; thiếu thông tin có thể xử lý có điều kiện được giữ thành conditional reasons. Khi đủ điều kiện thực thi, scheduler chọn nhóm task sẵn sàng, chuyển trạng thái sang `RUNNING`, gọi specialist và ghi sự kiện. Kết quả được kiểm schema, evidence references và guards của vai trò, sau đó cập nhật State.

Support có thể bổ sung công việc và dependencies; revision có thể vô hiệu hóa proposal và kết quả downstream. Risk & Cost kết hợp đánh giá do LLM sinh với financial checks xác định. Các lỗi specialist được lưu bằng failure status/events; ảnh lỗi có thể giữ lại text draft dưới dạng partial. Vì task selection và feedback thay đổi theo đầu vào/đầu ra, vòng đời không phải pipeline cố định năm bước.

Finalization tổng hợp kết quả, assumptions, evidence và phần chưa hoàn thành. Outcome toàn lượt gồm `COMPLETE`, `PARTIAL`, `WAITING`, `BLOCKED`, khác trạng thái từng box. Lượt có tài chính dùng tổng hợp số liệu bằng Python; không có bước LLM viết lại số tiền không kiểm soát. Các lượt live đủ điều kiện khác có thể dùng Coordinator synthesis, với fallback giữ specialist findings nếu synthesis lỗi. Direct response cũng có guard để không đưa ra kết luận rủi ro/chi phí chưa review. `COMPLETE` diễn tả hoàn thành theo điều kiện runtime, không phải phê duyệt triển khai chiến dịch hoặc chứng nhận factuality.

## 3.7. LLM providers và công cụ bên ngoài

Provider layer tách structured generation khỏi điều phối. MockProvider trả fixture/rule outputs và ảnh Pillow có nhãn Mock, không sử dụng LLM. Ở live, adapter gửi HTTP JSON tới provider được chọn, yêu cầu structured output và kiểm JSON/Pydantic cùng các semantic/context guards có sẵn. OpenAI có tùy chọn legacy JSON mode khi operator chủ động tắt schema enforcement; Groq dùng schema modes theo cấu hình, trong đó `shared-best-effort` là chế độ experiment opt-in cho các schemas được hỗ trợ. Gemini đi qua endpoint OpenAI-compatible của Google, model mặc định `gemini-3.1-flash-lite` (đổi được bằng `GEMINI_MODEL`). Vì nested role schemas có ràng buộc nằm ngoài tập JSON Schema mà Gemini hỗ trợ, adapter luôn gửi `json_object`, đưa toàn bộ schema vào instructions rồi kiểm JSON/Pydantic tại máy; telemetry ghi `schema_mode=json-object-local-validation` cùng hash của schema. Đây là provider của hai đợt thực nghiệm live ở Chương 5–6, nhưng không phải lựa chọn mặc định: khi chạy live mà chưa đặt `LLM_PROVIDER`, `create_provider` chọn `openai`. Các khác biệt này không tạo cơ chế tự động chuyển sang provider hoặc schema mode khác sau lỗi.

Một structured invocation có tối đa một repair cho output không hợp lệ nếu còn budget; transport/authentication/refusal không được xử lý như lỗi JSON cần repair. Repair không phải self-learning. `role-decision-v1` là interface opt-in cho Strategy, Risk & Cost, Creative: model sinh semantic decision fields, adapter dựng canonical `AgentResult` và bind runtime IDs. Adapter không tự chọn strategy option hoặc nâng mức tin cậy của evidence. Coordinator, Research, direct response và synthesis vẫn dùng contracts riêng hiện hữu. Mặc định ứng dụng còn là `legacy`; không được mô tả decision interface như default của mọi đường chạy.

Research lập query và đánh giá evidence bằng LLM ở live; Engine thực thi `search` qua allowlist. Adapter application sử dụng Tavily, nhận snippets có giới hạn thay vì đọc toàn bộ trang. ExperimentProvider mặc định dùng local evidence trừ khi external search được cấp phép riêng; do đó live LLM research không đồng nghĩa live Internet research. Creative chỉ được gọi image tool khi có image task active và kết quả đủ điều kiện. OpenAI adapter có đường tạo ảnh; Groq và Gemini không hỗ trợ và báo capability failure (`unsupported_capability`), không tự dùng key/provider khác. Text hợp lệ có thể được giữ với `PARTIAL` khi ảnh lỗi.

Những năng lực được mô tả ở đây là đường tích hợp trong source. Historical artifacts chưa chứng minh đầy đủ live public market search, image generation hay workflow cả năm Agent. Defaults model trong code là cấu hình kỹ thuật, không phải xác nhận model availability, giá hoặc quota hiện tại của nhà cung cấp.

## 3.8. Quản lý tài nguyên và độ tin cậy

Hệ thống kiểm giới hạn ở nhiều tầng: logical invocation, physical provider request, số lần gọi specialist, search/image attempts, repair, support, revision và độ lớn context. `ResourceLedger` kiểm payload size trước invocation và phản ánh telemetry mà không tự tạo token usage khi provider không báo. Unknown usage/API cost được giữ `null`. Context quá lớn bị từ chối; constraints không bị cắt ngầm để vừa giới hạn.

**Bảng 3.3. Một số giới hạn mặc định của application tại baseline.**

| Cơ chế | Giá trị và phạm vi |
|---|---|
| Toàn lượt | 32 logical LLM invocations; 48 provider requests; 8 agent invocations; 20 scheduling decisions |
| Feedback/review | 3 support updates; 2 cross-agent revisions; 1 Coordinator reassessment; 3 review invocations |
| Specialist refinement | Strategy: 2, Creative: 1, Risk & Cost: 0; còn chịu counters dùng chung với revision tương ứng |
| Công cụ toàn lượt | Search: 5; image: 2; retry tool dùng chung: 1 |
| Research mỗi task | 3 search attempts, 3 results/query, 6 evidence records, 2 iterations, 6 LLM attempts gồm repair |
| Context/output | Payload tối đa 48.000 ký tự; completion cap 4.000 tokens; Research excerpts tổng 6.000, mỗi excerpt 1.200 ký tự |
| Thời gian | Deadline cooperative 180 giây; HTTP transport timeout 45 giây |

Các trần trên thuộc `policy.py` và `ExecutionControls`, có thể được cấu hình trong giới hạn contract; experiment budget có cơ chế reservation/quota riêng. Logical calls khác physical attempts vì repair, transport failure và pretransport quota rejection. Không suy billed calls chỉ từ số lần delegation hoặc logical counter.

Độ tin cậy được hỗ trợ bởi explicit schema, kiểm ID/reference, financial invariants, last-valid-draft recovery, partial outcomes và giới hạn vòng thực thi. Chi phí chiến dịch tính bằng VND trong proposal là dữ liệu tư vấn. Nó **khác chi phí API** và không giới hạn hóa đơn provider. Tính tổng đúng hoặc nằm dưới cap chỉ xác nhận arithmetic theo inputs; không xác nhận giá thị trường, lợi nhuận hay hiệu quả chiến dịch. Runtime giữ unknown/conflicting costs để tránh kết luận affordability từ tổng chưa đầy đủ.

## 3.9. Ranh giới giữa intelligence của Agent và điều khiển xác định

Trong kiến trúc này, “Agent quyết định” được hiểu là model sinh lựa chọn có ý nghĩa ngữ cảnh trong phạm vi contract và quyền được cấp. Việc Python kiểm, bác bỏ hoặc thực thi lựa chọn là cơ chế phần mềm xác định. Bảng 3.4 phân loại theo đường live; Mock và scripted fixtures không có semantic intelligence tương ứng.

**Bảng 3.4. Phân biệt semantic decisions và deterministic control.**

| Hoạt động | Phần LLM-driven | Phần deterministic và nguồn kiểm chứng |
|---|---|---|
| Hiểu intent và nhu cầu | Diễn giải goal/scope, selected tasks, thông tin thiếu qua CoordinatorDecisionV2 | supervisor.py kiểm contract/context; adapter tạo Analysis/role policies; historical Analysis path được giữ riêng |
| Research planning/query | Lập information needs, quyết search, tạo queries | `research.py` dedup, tool authorization, query/evidence/iteration caps |
| Evidence sufficiency | Đánh giá relevance, confidence, coverage có ý nghĩa và nhu cầu refinement | `validate_references` kiểm IDs/need coverage; không thực hiện entailment assessment |
| Strategy generation/selection | Sinh alternatives, trade-offs, chọn option hoặc chưa chọn | `strategy.py` kiểm selected ID, costs/refs agreement, feasibility invariants; adapter không chọn thay |
| Risk assessment | Đánh giá rủi ro, verdict, correction và revision owner đề xuất | `review.py` kiểm proposal hash/issue IDs/ownership và financial agreement; Engine có thể ép NEED_REVISION khi vượt cap |
| Support/revision request | Xác định thiếu evidence hoặc yêu cầu sửa; supervisor không arbitrary reassessment | `apply_support`, `invalidate`, revision guards kiểm target/DAG/counters và chuyển trạng thái |
| Creative planning/generation | Chọn brief, tone, content, image prompt, declared claims | `creative.py` kiểm upstream IDs, active image task, claim refs/user facts; không tự thẩm định mọi câu trong prose |
| Self-assessment | Báo sufficiency/alignment/issues, confidence và lý do cần refine | `specialists.refine`, `research.py` kiểm điều kiện và giới hạn; self-report không là chứng nhận chất lượng |
| Dependency và scheduling | Chọn task/input source; không sinh graph trong supervisor-v2 | Adapter tạo graph hữu hạn; Python kiểm chu trình, readiness, thứ tự và grouping |
| Schema và identifiers | Sinh fields/IDs được yêu cầu | Pydantic, contextual guards và runtime hash binding kiểm tính nhất quán |
| Budget arithmetic | Đề xuất cost items/assumptions và nhận định domain | `cost_items`, `financial_assessment`, `sum_budget` tính tổng, kiểm cap/unknown/conflicts |
| Policy và tool authorization | Có thể nhận diện scope/material risk ở mức ngữ nghĩa | Lexical precheck, allowlist và active task guard quyết định quyền thực thi; không có arbitrary tool execution |
| Resource/retry/state | Không được tự mở rộng budget | Ledger/counters, một repair mỗi logical call, zero transport retry ở supervisor, statuses và termination do Python thực thi |

![Hình 3.4 — Ranh giới quyết định và điều khiển](figures/figure-3-4-control-boundary.svg)

**Hình 3.4. Ranh giới giữa semantic decisions và deterministic control.** LLM chỉ đề xuất dữ liệu/quyết định có cấu trúc. Python kiểm, có thể yêu cầu repair trong giới hạn, sau đó cập nhật state và cho phép thực thi công cụ. Policy/resource checks tiếp tục áp dụng ở mỗi lượt; tool observations quay lại dưới dạng dữ liệu.

Sự phân tách này giúp xác định đúng đối tượng đánh giá. Dependency graph không có chu trình là thuộc tính phần mềm; không thể từ đó kết luận model phân công đúng việc. Tương tự, verdict có schema hợp lệ và số tiền khớp không xác nhận reviewer đã phát hiện đủ rủi ro. Các test/fixtures có thể kiểm quyền, arithmetic và state transition; đánh giá ngữ nghĩa của intent, evidence sufficiency, selection, critique và self-assessment cần dữ liệu live cùng human review phù hợp.

## 3.10. Giới hạn kiến trúc

Thứ nhất, hệ thống có execution tuần tự và các Agent cùng process. Cách tổ chức này làm rõ việc quan sát và kiểm soát nhưng không cung cấp parallel execution, distributed fault isolation hoặc durable multi-agent messaging. Các vai trò có thể chia sẻ model/provider nên lỗi có khả năng tương quan; role separation không tương đương independent cognition. Quyền tự chủ bị giới hạn trong tasks, contracts, allowlist và budget đã định nghĩa; không có autonomous learning hoặc mục tiêu tự sinh.

Thứ hai, bộ nhớ hội thoại chỉ là state phiên và evidence cache ngắn hạn, không phải long-term knowledge store. API provider và external tools là dependencies bên ngoài; schema support, structured generation, context và quota có thể gây failure/partial. Deadline cooperative không bảo đảm wall-clock hard timeout cho toàn lượt. Đây là các ranh giới thiết kế/cấu hình của prototype.

Thứ ba, grounding chủ yếu dựa trên provenance và structural consistency. Research sử dụng snippets; valid evidence ID không chứng minh phát biểu được nguồn hỗ trợ. Creative kiểm declared claims nhưng chưa kiểm bao phủ toàn bộ prose, nên nội dung có thể chứa business facts không được khai báo. Confidence và self-assessment chưa được calibration. Các giới hạn này cần được công bố khi diễn giải kết quả, không được suy rằng schema enforcement loại bỏ hallucination.

Cần phân biệt các ranh giới trên với lỗi thực thi đang ghi nhận. Historical SYS09 gần nhất thất bại tại Coordinator semantic validation trước delegation; các experiments khác có schema incompatibility hoặc input/token budget stop. Đây là trạng thái của implementation/provider/configuration tại thời điểm lưu artifact, không phải bằng chứng rằng mọi workflow đều không thể hoạt động. Ngược lại, SYS02 caption COMPLETE chỉ phản ánh Coordinator → Creative trong một trường hợp, không xác minh toàn chuỗi năm Agent hoặc vòng support/revision live. Chương này không sửa các lỗi đó và không đưa ra kết luận về superiority hay chất lượng hợp tác.

## 3.11. Tổng kết chương

Kiến trúc sử dụng năm vai trò logic, typed Shared State và Decision Model xác định để kết hợp quyết định ngữ nghĩa với kiểm soát thực thi. Việc phân tích nhu cầu trước delegation cho phép chọn công việc theo yêu cầu; support, revision và review gates tạo đường phản hồi có giới hạn; evidence, provenance và telemetry cung cấp dấu vết phục vụ đánh giá. Các cơ chế này tạo nền tảng nghiên cứu AI Agent có bounded autonomy trong miền tư vấn hẹp. Mức đúng đắn ngữ nghĩa và lợi ích của multi-agent collaboration phải được xác lập bằng phương pháp và bằng chứng thực nghiệm ở các chương tiếp theo.

---

## 3.12. Sơ đồ của supervisor hiện hành

Các hình sau mô tả implementation Option B. Hình role inventory không phải thứ tự bắt buộc; chỉ những chuyên gia cần thiết được chạy.

![Hình 3.5 — Kiến trúc supervisor hiện hành](figures/final/01-architecture.png)

![Hình 3.6 — Ranh giới trách nhiệm năm vai trò](figures/final/02-role-boundaries.png)

![Hình 3.7 — Compact Coordinator đến canonical scheduler](figures/final/03-coordinator-flow.png)

## 3.13. Phiên bản demo CaféCrew

Bản dùng để trình diễn là CaféCrew, runtime `522a513` (đầu nhánh `feature/final-integration`). Commit này hoàn tác bản vá thử `b165fa1`, nên cây mã giống hệt `684f011`, tức bản lần 9 (`7f0b12c`) cộng bốn bản ghi ví dụ. Đây không phải runtime đã đo ở Chương 6: thực nghiệm C chạy trên `9061450`, gate finalization chạy trên `4e9be3b`. Nó cũng khác `303e64a`, bản dùng cho quan sát live chiều 23/12/2026. Mọi số liệu thực nghiệm, bảng và điểm chấm của người vẫn thuộc các runtime đó.

- **Giao diện:** CaféCrew chỉ đổi phần hiển thị (tên, màu, font Be Vietnam Pro, minh họa năm vai trò; xem `docs/ui/DESIGN_SYSTEM.md`). Vai trò, contract và cách điều phối của năm agent không đổi.
- **Provider live:** chữ dùng Groq (`openai/gpt-oss-120b`), Research tìm kiếm qua Tavily. Mô hình này được giữ sau khi so với `qwen/qwen3.8-27b` trên năm yêu cầu khác nhau, theo một quy tắc đặt trước khi đọc câu trả lời (gpt-oss-120b đạt mọi kiểm tra tự động ở 4/5 yêu cầu, Qwen 2/5). Đây là quan sát để chọn mô hình, không phải benchmark (`docs/final-integration/evidence-final/live-queries/README.md`). Ảnh poster đi theo `IMAGE_PROVIDER` trong `.env.example` (`none`, `gemini` hoặc `openai`), độc lập với provider chữ. Không có cơ chế tự chuyển provider khi lỗi.
- **Product rules (opt-in):** chỉ bật cho `app_supervisor.py` (`Engine(product_rules=True)`); CLI và các bộ đánh giá vẫn chạy không có luật này. Luật này hỏi lại tối đa một lượt khi thiếu giá vốn, giá bán hoặc số khách hiện nay. Trong lúc chờ, ứng dụng hiện bản nháp kế hoạch chưa duyệt và chỉ tạo poster sau khi người dùng trả lời. Các dự báo chưa ai biết trước được ghi thành việc cần đo khi chạy thử.
- **Số tiền:** model chỉ đưa số lượng, đơn vị, đơn giá, phần trăm giảm và số ngày; `plan_numbers` tính từng khoản, tổng, lãi gộp mỗi ly và số ly cần bán thêm bằng Python. Kế hoạch vượt ngân sách bị trả lại để sửa một lần. Từ `7f0b12c`: kế hoạch ngân sách 0 đồng không được giữ khoản giảm giá hay quà tặng "miễn phí"; nếu model vẫn giữ sau một lần sửa, phần đó bị bỏ và câu trả lời ghi rõ. Các con số lãi, lỗ, hòa vốn trong nhận xét rủi ro được đối chiếu với phép tính của Python; số không khớp bị thay bằng câu "chưa tính được" (`tests/test_answer_logic.py`).
- **Chi phí API:** mỗi lượt Live hiện chi phí dự kiến, chi phí tối đa và chi phí đã dùng. Phiên có giới hạn chi tiêu API riêng (`CAFECREW_SESSION_LIMIT_VND`, mặc định 50.000 đ), tách khỏi ngân sách marketing của quán. Lượt nào có thể vượt giới hạn thì không được gửi.
- **Bản ghi các lượt Live:** mục "Xem bản ghi các lượt chạy AI thật" trong ứng dụng mở lại các trace đã lưu trong `evidence-final/live-cafecrew-20261223/` và `evidence-final/live-queries/` (`ui/recordings.py`). Mỗi bản ghi có nhãn "Bản ghi một lượt chạy AI thật" và không gọi API lúc mở. Đây là phương án dự phòng khi trình diễn.
- **Mock:** là chế độ kỹ thuật offline để kiểm thử và là phương án cuối cùng khi cả Live lẫn bản ghi đều không dùng được. Mock không phải bằng chứng về cách agent suy luận: các câu nhận xét là câu mẫu có nhãn `[Mock]`, chỉ phép tính lãi gộp, hòa vốn và tổng chi được tính từ số liệu người dùng nhập (`marketing_team/mock_demo.py`).

Quan sát live ngày 23/12/2026 nằm ở `docs/final-integration/evidence-final/live-cafecrew-20261223/` (một kịch bản, lần 6–7) và `docs/final-integration/evidence-final/live-queries/` (năm yêu cầu, lần 8–10, kèm bốn câu trả lời thật được chọn làm ví dụ minh họa). Đó là quan sát nhỏ, không thuộc kết quả thực nghiệm (mục 7.4).

## Ghi chú tích hợp dành cho Member 2 và Member 3

Baseline source/packaging: **`431e525159e81fa58028674c3c359eeb856232f9`**, gồm implementation checkpoint `1196515d5a5bdcde1ef61fc134ed48cc546ba16a` và các frozen validator/test assets; application logic giống checkpoint implementation. A01 documentation/evidence commit cuối: `7fd7d2bcca27e15d7bca3db4fcf1042b8979c488` (initial curated evidence: `caf7214277c8aef09158fc88267fe41a224fa00a`). Source paths trong chương được đọc trực tiếp; báo cáo `docs/PROJECT_STATUS_REPORT.md`, release/development notes và execution artifacts chỉ bổ trợ lịch sử, không thay code làm nguồn chân thực. Đây là tài liệu nội bộ của dự án, không phải tài liệu tham khảo học thuật được bịa thêm.

Phần tương đối ổn định là phân tầng, năm logical roles, distinction Decision Model/Agent, typed data exchange và advisory-only boundary. Sau công việc kỹ thuật, Member 2/3 cần đối chiếu lại contracts, default interface/schema modes, limits, feedback/review gates, persistence và grounding guards nếu code thay đổi; đồng thời cập nhật hình/bảng liên quan. Member 1 không có nghĩa vụ tự động viết lại chương trong các đợt phát triển tiếp theo.

Member 3 cung cấp methodology, human semantic ratings, kết quả comparative/live, độ tin cậy của thực nghiệm và mọi tuyên bố hiệu quả. Không đưa số lượng test pass hoặc fixtures thành semantic performance. Khi ghép vào báo cáo, giữ chương này ở vị trí Chương 3, dùng cross-reference tự động theo template chính thức, chuẩn hóa caption/font và kiểm tính đọc được ở độ rộng trang cuối cùng. Chưa có template/rubric trường trong repository nên chưa chứng nhận compliance về hình thức.

Bốn hình có nguồn editable `.mmd`, bản SVG vector và PNG preview trong `docs/report/figures/`: `figure-3-1-system-architecture`, `figure-3-2-execution-flow`, `figure-3-3-shared-state`, `figure-3-4-control-boundary`. Xem `figures/README.md` về cách chỉnh và tái xuất. SVG là bản tích hợp ưu tiên; Mermaid và SVG biểu diễn cùng quan hệ nhưng có layout độc lập. Không tạo final academic PDF trong phạm vi chương này.
