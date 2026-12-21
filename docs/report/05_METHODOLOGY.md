# Chương 5. Phương pháp thực nghiệm

## 5.1. Phân biệt các lớp bằng chứng

Báo cáo dùng ba lớp: regression tests kiểm tính đúng đắn phần mềm; scripted system matrix kiểm hành vi cơ chế; live evaluation đo đầu ra của model thật. Human review là lớp ngữ nghĩa bổ sung cho live outputs. Một test có live adapter stub vẫn thuộc offline. Pilot lịch sử không phải đợt chính thức matched comparison.

Ma trận mô phỏng dùng bản tích hợp A/B tại ba356af. Hai đợt gọi Gemini dùng cùng sáu tình huống nhưng khác phiên bản điều phối. Đợt đầu dùng role-decision-v1. Đợt ngày 16/12/2026 dùng mã thực thi của bản tích hợp 9061450 trên nhánh Task C tại 10b077f. Nhóm đối chiếu mã băm của mã nguồn, đầu vào, hướng dẫn cho mô hình và ngân sách với tệp candidate.json trước khi chạy từng ca.

## 5.2. Dữ liệu và cấu hình

System dataset có 16 case tổng hợp tiếng Việt, gồm 12 development và 4 held-out. Có yêu cầu caption, research, lập kế hoạch, risk/cost, clarification, hội thoại và giới hạn tài nguyên. Danh mục nguyên văn ở case-catalog.csv. Evaluator giữ fixture selector, expected labels và rubric bên ngoài runtime input.

Single thực hiện toàn bộ nhiệm vụ bằng một logical role; static lập graph ban đầu nhưng không dynamic support/cross-agent revision/research refinement; agentic sử dụng cơ chế production. Cùng facts và evidence được cấp cho mọi cấu hình. Safety gates vẫn áp dụng cho static, tránh tạo baseline cố ý yếu về an toàn.

Matched offline đặt trần 32 logical decisions, 5 searches, 2 images và 8 specialist invocations; natural dùng giới hạn mặc định của workflow. Resource limits riêng của case vẫn có thể giảm trần. Các trần này không ép mọi cấu hình tiêu thụ tài nguyên bằng nhau. Offline không đo physical HTTP requests hay tokens model.

## 5.3. Thiết kế chạy và ablation

Ma trận gồm 6 jobs (3 cấu hình x 2 protocols) và 3 agentic matched ablations. Mỗi job chạy đủ 16 case, tổng 144 case-runs. Mỗi ablation tắt đúng một cơ chế: dynamic support, cross-agent feedback hoặc research refinement. Không thay source/prompt/dataset giữa jobs. Network guard chặn truy cập mạng ngoài; output mới được tạo cho từng run, không ghi đè lịch sử.

Kế hoạch ban đầu gồm 42 lượt trên 14 ca. Sau hai đợt thử với Groq, nhóm thu gọn phép so sánh còn 18 lượt trên 6 ca có bằng chứng mô phỏng cố định. SYS02 kiểm tra nội dung, SYS05 kiểm tra cách sử dụng mẫu khảo sát nhỏ, SYS07 đặt hai quan sát mâu thuẫn cạnh nhau. SYS09, SYS11 và SYS16 lần lượt kiểm tra phân bổ ngân sách, xử lý thiếu báo giá và thay đổi ngân sách trong hội thoại. Việc chọn ca có chủ đích và biết trước kết quả thử làm giảm khả năng khái quát hóa.

Do hạn mức Groq, nhóm mở đợt so sánh riêng trên Gemini 3.1 Flash-Lite. Cả ba cấu hình nhận cùng dữ liệu, theo thứ tự Single, Static và Agentic. Mỗi cấu hình có tối đa 8 yêu cầu HTTP và 6 lần suy luận logic. Ba cấu hình chia sẻ trần 440.000 token mỗi ca. Trình chạy cách các lần gửi ít nhất 21 giây, yêu cầu phản hồi JSON và kiểm tra cấu trúc tại máy. Mỗi yêu cầu cho phép tối đa 4.000 token đầu ra.

Trần chung và thứ tự cố định có thể khiến cấu hình cuối thiếu tài nguyên. Nhóm ghi riêng các lượt chưa chạy. Tìm kiếm chỉ trả lại bằng chứng mô phỏng của từng ca. Thực nghiệm không đo độ mới của nguồn web. Mỗi ca chỉ chạy một lần cho từng cấu hình nên chưa đo được mức biến thiên giữa các lần sinh.

## 5.4. Chỉ số và đánh giá độc lập

Fixture expectation pass được tính theo outcome cho phép của từng case. COMPLETE/PARTIAL/WAITING/BLOCKED là trạng thái task, khác với việc một experiment unit chạy xong. Bảng common checks có mẫu số evaluated riêng; null không phải pass hoặc fail. Calls, delegations, support và revisions là diagnostics cơ chế, không phải điểm intelligence.

Ở đợt đầu, Codex chấm 18 phản hồi theo 11 tiêu chí. Mỗi tiêu chí nhận 0, 1 hoặc 2 điểm. Mục không áp dụng hoặc thiếu căn cứ được ghi lý do và loại khỏi trung bình. Ba tiêu chí chính gồm chất lượng quyết định, căn cứ dữ kiện và tuân thủ ràng buộc. Khi so sánh trực tiếp, nhóm chỉ dùng các ca mà cả ba cấu hình có điểm cho cùng tiêu chí.

Đợt Supervisor v2 dùng phiếu riêng. Mỗi tình huống có tối đa ba phản hồi, được xáo thứ tự và ẩn tên cấu hình. Người chấm đọc yêu cầu, lịch sử hội thoại, bằng chứng giả lập và phản hồi trước khi xem nhật ký phối hợp. Phiếu bao gồm cả phản hồi chưa hoàn chỉnh. Giọng văn và chi tiết chẩn đoán có thể làm lộ cấu hình.

Hai thành viên chấm riêng cùng 18 phản hồi. Mỗi người chọn nhận định tương ứng với 0, 1, 2 hoặc N/A. Biểu mẫu ghép các nhận định đã chọn thành nhận xét. Nhóm dùng hai phiếu trắc nghiệm mới nhất, loại hai bản trước khi đổi biểu mẫu và tách riêng điểm AI của đợt đầu. Người chấm đã có thể tiếp cận một số kết quả dự án trước khi chấm, nên việc ẩn tên cấu hình chỉ giảm một phần nguy cơ thiên lệch.

Một cặp điểm gồm hai đánh giá cho cùng phản hồi và tiêu chí. Nhóm loại cặp có N/A khi tính tỷ lệ trùng điểm và độ lệch tuyệt đối trung bình. Khi so sánh ba cấu hình, nhóm chỉ lấy tình huống có đủ điểm từ cả hai người cho cả ba cấu hình theo từng tiêu chí. Hai điểm gốc được giữ riêng khi có bất đồng.

Vòng chấm lại (primary2) dùng phiếu chỉ hiển thị phản hồi và chỉ xét ba tiêu chí chính. Ngoài tỷ lệ trùng điểm, nhóm tính Cohen's κ và κ trọng số bậc hai trên ba mức 0, 1, 2, loại cặp có N/A theo từng tiêu chí. Phản hồi chỉ báo lỗi được chấm 0/0/0. Phản hồi hỏi lại người dùng vì thiếu dữ kiện được chấm 2/1/2. Nhóm báo cáo thêm κ khi bỏ các phản hồi áp dụng quy tắc này để thấy mức ảnh hưởng của chúng.

## 5.5. Tái lập và xử lý thất bại

Mỗi job xuất run_config.json, cases.jsonl, metrics.json và report.md. Task C bổ sung summary.csv, summary.json, execution.json và protocol lock. Lệnh tái lập dùng Python UTF-8 trên Windows để đọc fixtures tiếng Việt. Không sửa frozen hashes để làm đẹp kết quả. Các lỗi schema, transport, quota, timeout, not-started được giữ và phân loại; không tự fallback model hoặc mock khi live lỗi.

Với tập nhỏ tự biên soạn, nhóm chỉ thống kê mô tả. Thời gian chạy offline chỉ phản ánh thực thi trên máy. Nhóm dùng số token mà từng nhà cung cấp trả về và ghi riêng yêu cầu thiếu số liệu. Các đợt thử Groq không tham gia phép so sánh trên Gemini.

## 5.6. Thiết kế đợt Supervisor v2

Single tiếp tục dùng SingleDecision. Static và Agentic nhận quyết định điều phối qua CoordinatorDecisionV2. Trình thực thi chuyển quyết định sang kế hoạch dùng chung, kiểm tra dữ liệu bàn giao và ràng buộc từng vai trò. Các chương 3 và 4 mô tả kiến trúc nền. Phân tích đợt mới xét thêm bước điều phối này.

Nhóm giữ cùng mô hình, bằng chứng và giới hạn ở mục 5.3. Mỗi ca có trần 24 yêu cầu, 18 lần suy luận và 12 lần sửa. Không tự động thử lại lỗi truyền tải. Mọi lần sửa đều tiêu tốn ngân sách. Một lượt có thể có phản hồi để chấm dù quy trình không hoàn tất. Do đó, nhóm báo cáo riêng số lượt thực thi hoàn tất và số yêu cầu người dùng được giải quyết trọn vẹn.


## 5.7. Kiểm chứng release candidate cuối

Bản hợp nhất A/B/C được kiểm tại commit `7d4d2b32350801a505007f6dc2ce6b25b175e7eb`, gồm sửa DIRECT và evidence-review sau 9061450. Canonical offline matrix chạy một lần: 971 tests và 4 subtests đạt, 22/22 jobs đạt, không có external network và protected assets khớp manifest. Tám kịch bản acceptance Mock/structured-stub đạt; UI dùng AppTest, không phải manual browser acceptance. Các kết quả này kiểm implementation, không là một lần thực nghiệm LLM mới. Đợt Supervisor v2 của C vẫn dùng runtime 9061450; không gán kết quả live cũ cho source release candidate.


## 5.8. Đối chiếu cấu hình và audit đánh giá

![Hình 5.1 — Single, Static và Agentic trong đợt C](figures/final/05-configurations.png)

Matched comparison có sáu mẫu mỗi cấu hình, một lần chạy mỗi mẫu; cùng trần không có nghĩa cùng chi phí thực. Đợt này giữ local simulated evidence, không đo chất lượng web mới. File human-summary.json loại N/A theo từng dimension: paired scores có 195 cặp, còn common-case denominator giữa ba cấu hình là 4 cho intent, 5 cho feasibility và 6 cho các dimension khác. Không dùng mọi 18 phản hồi làm mẫu số chất lượng chung.

Audit cuối giữ nguyên 391 điểm tối đa và ba output chỉ báo lỗi. Nhóm đã chuẩn bị phiếu response-only mới, hướng dẫn 0/N/A và calibration; chưa có đánh giá lại của con người. Phiếu không bao gồm cấu hình/trace/điểm cũ nhưng nội dung vẫn có thể làm lộ vai trò. Không tạo điểm AI thay thế.
