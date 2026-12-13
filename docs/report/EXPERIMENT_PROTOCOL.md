# C01 - Protocol thực nghiệm CS311, phiên bản 1

Ngày cố định kế hoạch: 12/12/2026. Baseline: `ba356af` (task A/B).
Đây là kế hoạch trước thực nghiệm live chính thức; các pilot lịch sử đã được biết trước.
Không gọi bộ dữ liệu hiện tại là benchmark blind độc lập.

## Câu hỏi nghiên cứu

- RQ1: Trong cùng giới hạn tài nguyên, single/static/agentic khác nhau thế nào về decision quality, grounding và tuân thủ constraints?
- RQ2: Dynamic support và cross-agent revision thay đổi kết quả, số bước và nguyên nhân thất bại ra sao?
- RQ3: Lợi ích chất lượng (nếu có) đánh đổi bao nhiêu requests, tokens và latency? Những lỗi nào xảy ra trước khi có câu trả lời?

## Tập dữ liệu và phân tầng

Giữ nguyên `evaluation/system/cases.vi.json`: 16 ca, 12 dev và 4 held-out; không sửa nhãn theo kết quả.
Offline chạy cả 16 để kiểm cơ chế. Live semantic loại SYS12 (fault fixture) và SYS14 (zero-resource stress), còn 14 ca.
Xuất danh mục đầy đủ cùng SHA256 trong `evaluation/task_c/protocol-lock.json` và `case-catalog.csv`.
Tập 40 ca Coordinator chỉ đánh giá phân tích yêu cầu; không gộp vào mẫu số đánh giá end-to-end.
Held-out hiện đã được tác giả biết: chỉ là development holdout, không chứng minh generalization độc lập.

## Thiết kế so sánh

Ba cấu hình dùng cùng runtime facts, evidence, history và constraints. Single là một vai trò logic có thể gọi nhiều request; static giữ graph ban đầu và safety gates nhưng tắt support/revision/refinement; agentic bật cơ chế production.
Offline: matched và natural cho cả ba cấu hình; thêm ba ablations agentic matched, mỗi lần tắt một cơ chế. Một lần/case vì fixtures có chủ đích, không dùng lặp mock để tạo độ tin cậy thống kê.
Live chính: 14 ca x 3 cấu hình x 1 repetition = 42 units. Đây là nghiên cứu mô tả quy mô nhỏ; chưa đủ đánh giá biến thiên stochastic.
Trước live chính chạy pilot dev riêng SYS02/SYS09, không trộn với kết quả chính. Nếu thay prompt/model sau pilot, tạo protocol revision và identity mới trước chạy chính.
Matched live: 12 physical requests và 8 logical calls/unit; completion cap 4.000/request; external search/image tắt, dùng cùng evidence snapshot. Không gọi đây là kiểm chứng tìm kiếm web thật.
Giới hạn tổng đề xuất: 504 requests, 336 logical calls, 168 repairs, 8.000.000 tokens; chỉ là trần phần mềm, không phải quota tài khoản hay dự toán tiền. Phải chọn provider/model và xác minh khả năng đáp ứng trước execution; không tự thay provider.
Giữ nguyên prompts, schema/interface, temperature/seed (nếu được hỗ trợ), model ID và budget trong một đợt. Runner hiện có thứ tự cố định: ghi nhận nguy cơ time/order confounding; không tuyên bố đã randomize execution. Chỉ randomize presentation khi chấm.
Natural live và ablation live là mở rộng riêng sau khi biết quota, không thay thế matched chính nếu đợt chính thất bại.

## Metrics và thất bại

Primary semantic: decision_quality, factual_grounding, constraint_compliance (thang 0-2); báo riêng từng dimension và coverage, không chọn metric thắng sau khi xem kết quả.
Secondary: các dimension còn lại trong rubric, outcomes COMPLETE/PARTIAL/WAITING/BLOCKED, completed execution units, request/repair counts, observed tokens và latency trung vị.
Mẫu số completion = toàn bộ units đã lên kế hoạch; ghi riêng not-started, transport failure, schema/semantic failure, quota stop, timeout và task outcome. WAITING đúng ngữ cảnh có thể là câu trả lời tốt.
Token thiếu telemetry = null, không phải 0; latency mock không đại diện API latency. Evidence-reference integrity không đo entailment; budget arithmetic không đo tính khả thi kinh doanh.
Không bỏ failures khỏi báo cáo. Semantic paired differences chỉ tính cặp case/repetition cùng có đánh giá hợp lệ; luôn công bố số cặp và số bị loại. Giữ tỷ lệ execution failures trên toàn bộ kế hoạch bên cạnh bảng complete-case để tránh survivorship bias.
Không dùng p-value/khẳng định ưu thế với tập nhỏ không độc lập này. Không đồng nhất nhiều delegation với chất lượng cao.

## Thu thập, review và tái lập

Mỗi run giữ source/prompt/dataset/config hashes, Git HEAD/dirty, outputs, events, telemetry và failure reasons. Không ghi keys, private reasoning hoặc raw headers.
Live dùng `evaluation.live` có budget hash, ledger bền vững và opt-in; không reset ledger hoặc đổi identity để retry. Giữ attempts cũ và ghi lý do retry.
Xuất `review.jsonl`/`rubric.md`; mapping giữ riêng trong `artifacts/`, không đưa reviewer xem. Hai reviewer độc lập chấm ít nhất cùng 25% units (làm tròn lên), chọn trải đều ba cấu hình và nhóm case trước khi chấm.
Ghi reviewer, lý do từng điểm thấp và nguồn đối chiếu. Giữ bản chấm gốc; adjudication ở file riêng. Báo exact agreement và mean absolute difference trên cặp điểm không null; null không được tính là đồng thuận.
Không có credentials tại thời điểm lập protocol: C02 NOT_RUN. Chưa có reviewer thật: C03 NOT_EVALUATED. Không thay điểm người bằng điểm do AI tự sinh.
