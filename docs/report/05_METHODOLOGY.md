# Chương 5. Phương pháp thực nghiệm

## 5.1. Phân biệt các lớp bằng chứng

Báo cáo dùng ba lớp: regression tests kiểm tính đúng đắn phần mềm; scripted system matrix kiểm hành vi cơ chế; live evaluation đo đầu ra của model thật. Human review là lớp ngữ nghĩa bổ sung cho live outputs. Một test có live adapter stub vẫn thuộc offline. Pilot lịch sử không phải đợt chính thức matched comparison.

Protocol chi tiết và rubric được lưu riêng trong EXPERIMENT_PROTOCOL.md và HUMAN_EVALUATION.md, cùng protocol-lock.json ghi SHA256 source, prompts và dataset trước khi chạy matrix task C. Baseline sử dụng commit ba356af từ nhánh đã tích hợp A/B. Files task C chưa commit khiến git_dirty=true; source hash giúp định danh chính xác implementation đã chạy.

## 5.2. Dữ liệu và cấu hình

System dataset có 16 case tổng hợp tiếng Việt, gồm 12 development và 4 held-out. Có yêu cầu caption, research, lập kế hoạch, risk/cost, clarification, hội thoại và giới hạn tài nguyên. Danh mục nguyên văn ở case-catalog.csv. Evaluator giữ fixture selector, expected labels và rubric bên ngoài runtime input.

Single thực hiện toàn bộ nhiệm vụ bằng một logical role; static lập graph ban đầu nhưng không dynamic support/cross-agent revision/research refinement; agentic sử dụng cơ chế production. Cùng facts và evidence được cấp cho mọi cấu hình. Safety gates vẫn áp dụng cho static, tránh tạo baseline cố ý yếu về an toàn.

Matched offline đặt trần 32 logical decisions, 5 searches, 2 images và 8 specialist invocations; natural dùng giới hạn mặc định của workflow. Resource limits riêng của case vẫn có thể giảm trần. Các trần này không ép mọi cấu hình tiêu thụ tài nguyên bằng nhau. Offline không đo physical HTTP requests hay tokens model.

## 5.3. Thiết kế chạy và ablation

Ma trận gồm 6 jobs (3 cấu hình x 2 protocols) và 3 agentic matched ablations. Mỗi job chạy đủ 16 case, tổng 144 case-runs. Mỗi ablation tắt đúng một cơ chế: dynamic support, cross-agent feedback hoặc research refinement. Không thay source/prompt/dataset giữa jobs. Network guard chặn truy cập mạng ngoài; output mới được tạo cho từng run, không ghi đè lịch sử.

Kế hoạch ban đầu gồm 42 lượt trên 14 ca. Sau hai đợt thử với Groq, nhóm thu gọn phép so sánh còn 18 lượt trên 6 ca có bằng chứng mô phỏng cố định. SYS02 kiểm tra nội dung, SYS05 kiểm tra cách sử dụng mẫu khảo sát nhỏ, SYS07 đặt hai quan sát mâu thuẫn cạnh nhau. SYS09, SYS11 và SYS16 lần lượt kiểm tra phân bổ ngân sách, xử lý thiếu báo giá và thay đổi ngân sách trong hội thoại. Việc chọn ca có chủ đích và biết trước kết quả thử làm giảm khả năng khái quát hóa.

Do hạn mức Groq, nhóm mở đợt so sánh riêng trên Gemini 3.1 Flash-Lite. Cả ba cấu hình nhận cùng dữ liệu, theo thứ tự Single, Static và Agentic. Mỗi cấu hình có tối đa 8 yêu cầu HTTP và 6 lần suy luận logic. Ba cấu hình chia sẻ trần 440.000 token mỗi ca. Trình chạy cách các lần gửi ít nhất 21 giây, yêu cầu phản hồi JSON và kiểm tra cấu trúc tại máy. Mỗi yêu cầu cho phép tối đa 4.000 token đầu ra.

Trần chung và thứ tự cố định có thể khiến cấu hình cuối thiếu tài nguyên. Nhóm ghi riêng các lượt chưa chạy. Tìm kiếm chỉ trả lại bằng chứng mô phỏng của từng ca. Thực nghiệm không đo độ mới của nguồn web. Mỗi ca chỉ chạy một lần cho từng cấu hình nên chưa đo được mức biến thiên giữa các lần sinh.

## 5.4. Chỉ số và human evaluation

Fixture expectation pass được tính theo outcome cho phép của từng case. COMPLETE/PARTIAL/WAITING/BLOCKED là trạng thái task, khác với việc một experiment unit chạy xong. Bảng common checks có mẫu số evaluated riêng; null không phải pass hoặc fail. Calls, delegations, support và revisions là diagnostics cơ chế, không phải điểm intelligence.

Trong đợt này, Codex chấm 18 phản hồi theo 11 tiêu chí. Mỗi tiêu chí nhận 0, 1 hoặc 2 điểm. Nếu thiếu căn cứ hoặc tiêu chí không áp dụng, AI ghi lý do và để trống điểm. Ba tiêu chí chính gồm chất lượng quyết định, căn cứ dữ kiện và tuân thủ ràng buộc. Khi so sánh trực tiếp, nhóm chỉ dùng các ca mà cả ba cấu hình có điểm cho cùng tiêu chí.

Kế hoạch ban đầu dự kiến hai người chấm độc lập với ít nhất 25% phản hồi trùng nhau. Nhóm chưa thực hiện bước này. Kết quả hiện tại chỉ phản ánh nhận xét của một AI nên không có số liệu về mức đồng thuận giữa người chấm.

## 5.5. Tái lập và xử lý thất bại

Mỗi job xuất run_config.json, cases.jsonl, metrics.json và report.md. Task C bổ sung summary.csv, summary.json, execution.json và protocol lock. Lệnh tái lập dùng Python UTF-8 trên Windows để đọc fixtures tiếng Việt. Không sửa frozen hashes để làm đẹp kết quả. Các lỗi schema, transport, quota, timeout, not-started được giữ và phân loại; không tự fallback model hoặc mock khi live lỗi.

Với tập nhỏ tự biên soạn, nhóm chỉ thống kê mô tả. Thời gian chạy offline chỉ phản ánh thực thi trên máy. Nhóm dùng số token mà từng nhà cung cấp trả về và ghi riêng yêu cầu thiếu số liệu. Các đợt thử Groq không tham gia phép so sánh trên Gemini.
