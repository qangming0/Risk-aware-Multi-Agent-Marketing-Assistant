# Chương 4. Thiết kế Agent và cơ chế cộng tác

## 4.1. Mục tiêu và nguyên tắc thiết kế

Chương này mô tả cách năm vai trò Agent xử lý yêu cầu marketing và cách Engine kiểm soát việc chuyển giao công việc. Mô hình được thiết kế cho tư vấn/dự thảo trong miền quán cà phê và F&B nhỏ; đầu ra không tự đăng bài, chạy quảng cáo, thanh toán hoặc liên hệ khách hàng. Đây là mô tả implementation trong repository, không phải kết luận rằng cấu trúc nhiều Agent có chất lượng cao hơn một mô hình đơn.

Thiết kế giữ bốn nguyên tắc:

1. **Phân nhiệm theo mục tiêu:** chỉ kích hoạt những vai trò cần thiết cho yêu cầu hiện tại.
2. **Handoff có cấu trúc:** dữ liệu chuyển giữa các vai trò được biểu diễn bằng Pydantic contracts và kết quả có trạng thái rõ ràng.
3. **Điều phối xác định:** dependency, giới hạn, tính toán ngân sách và điều kiện chấp nhận được kiểm bằng Python.
4. **Tự chủ có giới hạn:** model đề xuất phân tích và nội dung; Engine kiểm tra quyền, feedback, resource caps và hoàn tất lượt.

Năm Agent là năm vai trò logic, không phải năm dịch vụ, process hay model độc lập. Trong một lượt, Engine gọi các vai trò tuần tự trong cùng Python process. Decision Model là thuật toán điều phối của Engine, không phải Agent thứ sáu. Việc dùng prompt/context riêng không đảm bảo tính độc lập về thống kê; nếu các vai trò dùng cùng provider/model, lỗi có thể tương quan.

## 4.2. Vai trò và ranh giới trách nhiệm

| Vai trò | Quyết định hoặc công việc | Handoff điển hình | Guard phần mềm |
|---|---|---|---|
| Coordinator | Diễn giải mục tiêu, chọn task, facts/assumptions và information needs | `CoordinatorDecisionV2` sang adapter; DIRECT/CLARIFY/BLOCKED được xử lý riêng | Compact contract, role-compatible input, user provenance và scope; Python tạo canonical plan |
| Research | Lập research plan, xác định information needs, thực hiện search được cấp quyền, chọn evidence và tổng hợp findings/limitations | `ResearchReport`, evidence IDs và thông tin cho Strategy/Risk/Creative | Reference phải trỏ tới evidence có sẵn; giới hạn query/result/refinement; downstream chỉ đi tiếp theo cờ handoff hợp lệ |
| Strategy | Xây dựng phương án, trade-off, điều kiện lựa chọn hoặc nhu cầu hỗ trợ | `StrategyReport`, proposal, chi phí và decision rationale cho Risk & Cost/Creative | Context chứa constraints/budget; option selection và proposal context được kiểm nhất quán |
| Risk & Cost | Đánh giá proposal về rủi ro/chi phí, unknowns, điều kiện và correction cần thiết | `ReviewReport`, verdict, issues và `NEED_REVISION` target | Financial totals do Python tính; unknown không được đổi thành zero; review gắn với proposal identity |
| Creative | Lập brief và tạo content/image prompt hoặc bản nháp theo facts/constraints liên quan | `CreativeReport`, draft, placeholders và các claim do model khai báo | Hạn chế nội dung ngoài phạm vi; upstream IDs phát hiện context cũ; ảnh chỉ gọi khi task/policy cho phép |

Tám Requirement Boxes không tương ứng tám Agent. `content` và `image` được gộp vào Creative; `risk` và `cost` vào Risk & Cost; `clarification` và `direct_response` thuộc Coordinator. Vì vậy, một caption đơn giản có thể chỉ gọi Creative; một kế hoạch có ngân sách có thể kéo theo Strategy, Risk & Cost và hỗ trợ Research. Quyết định phân nhiệm là theo yêu cầu và dependency chứ không chạy cố định cả năm vai trò.

## 4.3. Contracts và ngữ cảnh được chia sẻ

Coordinator trả `CoordinatorDecisionV2` theo Chương 3. Adapter tạo canonical Analysis với tám Requirement để dùng scheduler hiện có. Mỗi task trên wire chỉ chứa task/objective/input_source/needs_evidence; không có dependency graph. Necessity trong state khác với execution status; inactive tasks không được promote vì finalization. Historical Analysis path và frozen baseline vẫn được giữ để tái lập kết quả cũ.

Các vai trò chuyên môn trả `AgentResult`, có thể bao gồm typed `ResearchReport`, `StrategyReport`, `ReviewReport` hoặc `CreativeReport`, costs, risks, evidence references, feedback, revision target, placeholders và artifact metadata. Hợp đồng kiểm hình dạng; các validators theo vai trò kiểm thêm quan hệ với context. Ví dụ, review phải gắn với proposal hiện tại, Creative nhận upstream identity của Strategy/Review, và evidence reference phải tồn tại trong state.

Engine là trung gian trao đổi duy nhất. Nó tạo payload theo task thay vì phát toàn bộ state cho mọi vai trò:

- Các specialist nhận objective/task, constraints, information, assumptions, budget, kết quả trước có liên quan và feedback.
- Research nhận evidence cần thiết cho truy vấn/tổng hợp.
- Risk & Cost nhận financial assessment được dựng bằng code và proposal identity.
- Creative nhận IDs của Strategy/Review để tránh sử dụng draft dựa trên phiên bản upstream đã cũ.
- Support/revision context được giới hạn vào box bị ảnh hưởng; các kết quả downstream có thể bị vô hiệu hóa và tính lại.

Đây là typed shared state trong cùng lượt chạy, không phải message broker, peer-to-peer chat hoặc durable memory. Chat history của ứng dụng bị giới hạn; experiment ledger/resume thuộc riêng hạ tầng đánh giá, không tạo khả năng phục hồi tác vụ dài hạn cho người dùng.

## 4.4. Điều phối và lựa chọn công việc

Luồng thực thi cấp cao:

```text
Query + context
    -> Coordinator chọn semantic tasks qua CoordinatorDecisionV2
    -> Python adapter tạo canonical Analysis và role policies
    -> Python kiểm contracts, scope, dependency DAG và policy
    -> Engine chọn task PENDING có dependencies sẵn sàng
    -> Agent xử lý nhóm task cùng role/dependencies
    -> Python kiểm result, resource limits, evidence và review gates
    -> COMPLETE / PARTIAL / WAITING / BLOCKED / FAILED
```

Adapter và runtime sở hữu role policies: Strategy tạo proposal/allocation; Risk & Cost review độc lập sau proposal có budget hoặc exposure; review user proposal không ép Strategy; Creative chỉ nhận đúng nguồn được chọn và matching review. Scheduler tiếp tục dùng thứ tự ổn định Research → Strategy → Risk → Cost → Content → Image khi dependencies sẵn sàng. Model quyết định nội dung chuyên môn, Python kiểm relationships, tài nguyên, số học và acceptance. DIRECT/finalization không promote optional work. Historical normalization được cô lập khỏi supervisor mode.

Khi có task thiếu thông tin, `information_decision` xem xét mức ảnh hưởng theo task. Thiếu thông tin blocking có thể kết thúc lượt ở `WAITING` để hỏi người dùng; thiếu thông tin có thể xử lý có điều kiện được phản ánh trong kết quả; thông tin không thiết yếu không nhất thiết chặn toàn workflow. `COMPLETE` có nghĩa các điều kiện runtime của lượt được đáp ứng, không phải phê duyệt triển khai hoặc chứng nhận mọi phát biểu là đúng.

## 4.5. Cộng tác qua support, review và revision

![Hình 4.1 — Vòng phản hồi support, review và revision](figures/figure-4-1-collaboration-feedback.svg)

**Hình 4.1.** Support được xác thực trước khi chạy Research; review/revision chỉ diễn ra khi cần. Mỗi proposal được review theo identity hiện tại. Revision hợp lệ làm vô hiệu kết quả downstream cũ; request sai hoặc hết giới hạn không được coi là hoàn tất.

### 4.5.1. Dynamic support

Trong supervisor mode, Strategy/Risk/Creative có thể yêu cầu Research hỗ trợ với objective, reason và affected task cụ thể. Runtime cho tối đa một support round mỗi turn, kiểm candidate Analysis rồi chuyển evidence/report/limitations thực tế vào payload khi tiếp tục. Không có recursive support hoặc arbitrary Coordinator reassessment. Khi thiếu dữ liệu sau hỗ trợ, kết quả giữ PARTIAL/conditional hoặc hỏi user nếu genuinely blocking.

```text
Strategy/Risk/Creative -> NEED_SUPPORT(Research, mục tiêu và lý do)
Engine            -> validate target + candidate dependency graph
Research          -> evidence/report/limitations
Engine            -> reroute task phụ thuộc với support context
Strategy/Creative -> tiếp tục hoặc trả PARTIAL
```

Đường này không bảo đảm Research tìm được nguồn phù hợp hoặc thông tin mới giải quyết được vấn đề. Search ngoài chỉ chạy nếu provider/tool policy và quyền cho phép; nhiều bài test dùng evidence fixtures/local.

### 4.5.2. Review gate và revision chéo Agent

Risk & Cost là vai trò review riêng với proposer. Khi có rủi ro/chi phí đáng kể, Engine có thể yêu cầu review trước khi chấp nhận proposal. Python tính các tổng số đã biết; cost unknown giữ `null`, và khi còn unknown phù hợp thì không thể khẳng định proposal nằm trong ngân sách. Nếu tổng đã biết vượt cap, Engine có thể tạo `NEED_REVISION` hướng về Strategy. Review được gắn với proposal identity để kết quả cũ không được dùng như review của proposal mới.

```text
Strategy -> proposal + costs/assumptions
Risk & Cost -> verdict + issues/correction hoặc NEED_REVISION(Strategy)
Engine -> lưu revision context; invalidate proposal/dependents
Strategy -> sửa proposal
Risk & Cost -> review lại phiên bản hiện tại
```

Supervisor giới hạn một revision và một re-review mỗi turn. Proposal đã hợp lệ không bị cố tình làm sai để kích hoạt sửa. Follow-up 5M → 2M tạo review trên proposal mới; chi phí unknown không trở thành zero. Nhiều review targets được ghi deferred nếu chưa hỗ trợ an toàn. Structured repair có tối đa một lần mỗi logical call; không transport retry/fallback. Những trace dùng Mock/stub chứng minh đường đi phần mềm, không chứng minh model thật cộng tác thành công.

Revision chỉ được nhận khi target đã có kết quả, không nằm trong group hiện hành, còn quota và role-specific limits hợp lệ. Invalidation lan xuống các task phụ thuộc; output downstream cũ không được coi là output của proposal đã sửa. Engine giữ previous result/review và feedback giới hạn trong revision context để Agent biết lý do sửa.

### 4.5.3. Self-refinement và phục hồi

Strategy, Risk & Cost và Creative có đường refinement theo cấu hình/context, nhưng số lần bị giới hạn. Refinement không phải tự huấn luyện và không chứng minh lần sau tốt hơn. Khi lỗi ảnh xảy ra, bản nháp văn bản hợp lệ có thể được giữ lại với `PARTIAL`; khi lỗi/feedback không thể khắc phục, Engine biểu diễn status và event thay vì tự chuyển sang provider khác. In-flight HTTP request không bị hủy cứng chỉ vì cooperative deadline đã hết.

## 4.6. Guardrails, tài nguyên và khả năng quan sát

Trước khi gọi provider, Engine áp dụng advisory-only policy, redaction chọn lọc, tool allowlist, kiểm tra resource accounting và context limits. Provider errors, invalid output, feedback rejection và giới hạn kết thúc được ghi dưới dạng event/termination reason. Một structured response có thể được repair tối đa một lần theo cấu hình còn budget; transport/authentication/refusal không được giả dạng thành lỗi schema. Mặc định ứng dụng là Mock; live execution và live evaluation là các đường chạy riêng với điều kiện/ủy quyền khác nhau.

Các cap cụ thể thay đổi theo entry point và cấu hình. Engine dùng giới hạn application-level cho logical calls, provider attempts, specialist calls, support, revision, tools, payload size và deadline; live experiment runner có quota ledger/approval riêng. Không nên lấy một cap từ một runner và khẳng định áp dụng cho toàn hệ thống. Resource accounting cũng không thể bảo đảm tổng tiền API khi vendor pricing/usage chưa được quan sát hoặc xác nhận.

Trace/events cho biết box nào được lập lịch, Agent nào được gọi, feedback nào được nhận/từ chối và vì sao lượt dừng. Telemetry hỗ trợ tái dựng execution path; nó không cung cấp chain-of-thought, không chứng minh model đã suy luận đúng và không thay thế đánh giá độc lập.

## 4.7. Bằng chứng kiểm thử và giới hạn kết luận

Mốc lịch sử follow-up trên Windows (không phải candidate cuối), offline suite chạy bằng:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\offline_validate.py pytest -q
```

Kết quả quan sát được: **709 passed, 0 failed/skipped**, protected assets verified và **0 external network attempts**. Bộ test bao gồm contracts, routing, feedback/revision, budgets, Windows/POSIX locking, integrity, UI AppTest và network guard. Đây là bằng chứng regression/software behavior trên fixtures và stub providers; nó không đo accuracy, entailment, factuality, usefulness hoặc superiority của LLM.

Live provider/model compatibility, live market search/image, full successful five-role workflow, human semantic ratings và so sánh chất lượng single/static/agentic cần bằng chứng riêng. Các artifact live có sẵn là lịch sử của từng lần chạy, có cả lỗi/partial; không thay thế một pilot được cấp phép và review. B09 cross-evaluation cũng không thể tạo ratings trung thực khi chưa có rubric và output được cung cấp từ người phụ trách đánh giá.

Một số giới hạn đã xác định:

- Role separation không chứng minh independence; cùng model/provider có thể tạo lỗi tương quan.
- Evidence IDs/URL hợp lệ không chứng minh snippet entail claim, còn mới hoặc đáng tin.
- Creative đối chiếu EXTERNAL claims với literal text trong snippet được dẫn và thay một số mẫu business claim đã biết bằng placeholder. Đây là bộ lọc heuristic có phạm vi hẹp, không phải entailment/factuality checker; phát biểu ngoài các mẫu nhận diện vẫn cần review.
- Mock/fixture và authored evaluation cases chỉ kiểm đường thực thi, không đại diện live distribution.
- Redaction theo pattern không phải DLP đầy đủ; prompt injection, authentication và public deployment hardening nằm ngoài bảo đảm này.
- Revision/support caps giới hạn vòng lặp nhưng không đảm bảo kết quả cuối đúng hoặc tối ưu.

## 4.8. Tổng kết

Cộng tác giữa Agents trong implementation là handoff typed được Engine điều phối trên một shared state có phạm vi, không phải đối thoại tự do giữa các mô hình. Coordinator đề xuất phân nhiệm; Python kiểm graph, policy và invariants; các specialist tạo report/draft; support và review/revision cung cấp vòng phản hồi có giới hạn. Kiến trúc này giúp trace execution và kiểm lỗi định dạng/tài chính ở mức code. Lợi ích về chất lượng và mức độ an toàn ngữ nghĩa vẫn là giả thuyết cần đánh giá live/human, không phải kết quả đã được chứng minh.

## 4.9. Phụ lục — Cài đặt, chạy Mock và kiểm thử offline

Các lệnh sau chạy từ thư mục gốc repository. Python 3.10+ được khai báo; môi trường phải cài được các dependency từ `requirements-dev.txt` và `requirements-ui.txt`. Không cần API key cho Mock hay offline tests.

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r requirements-ui.txt
.\.venv\Scripts\python.exe -X utf8 scripts\offline_validate.py module cli "Viết caption giới thiệu cà phê" --json
.\.venv\Scripts\python.exe -X utf8 scripts\offline_validate.py pytest -q
```

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
.venv/bin/python scripts/offline_validate.py module cli "Viết caption giới thiệu cà phê" --json
.venv/bin/python scripts/offline_validate.py pytest -q
```

Lệnh cuối chạy toàn bộ offline tests qua network guard; kết quả hợp lệ phải báo `external_network_attempts=0` và `protected_assets_verified=true`. Không đổi sang live mode trong quy trình này. Live provider/model, tool budgets và authorization là các điều kiện riêng; dry-run không thực hiện request trả phí và không thay thế phê duyệt live.


## 4.10. Sequence giới hạn và follow-up

![Hình 4.2 — Một revision và một re-review khi cần](figures/final/04-revision-sequence.png)

Hình 4.2 mô tả đường đi được kiểm bằng stub, không khẳng định đã có live trace hoàn tất vòng sửa.

![Hình 4.3 — Đổi ngân sách và review identity](figures/final/11-budget-followup.png)

Browser trước bugfix tại 0ba602f giữ 5M → 2M nhưng yêu cầu 0 đồng sau lịch sử trả về 5M/COMPLETE. Regression qua câu tiếng Việt xác nhận lỗi lấy budget từ historical Mock classifier. Bản sửa Supervisor ràng buộc literal budget hiện tại, giữ zero và từ chối amounts mơ hồ; browser sau sửa xác nhận 5M → 2M → 0, allocations4M → 1.6M → 0 và ba review identities khác nhau. Historical trace thất bại được bảo toàn.
