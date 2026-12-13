# Chương 7. Giới hạn, hướng phát triển và kết luận

## 7.1. Giới hạn và threats to validity

Phản hồi đúng cấu trúc, tham chiếu đúng mã nguồn hoặc giữ đúng trần ngân sách vẫn có thể tư vấn kém. Điểm AI giúp xác định các trường hợp cần kiểm tra. RQ1 còn cần người chấm độc lập đánh giá mức độ nguồn hỗ trợ kết luận, tính khả thi và mức độ hữu ích.

Internal validity: fixtures được viết để kích hoạt cơ chế, vì vậy kết quả ablation có yếu tố thiết kế sẵn. Các agents dùng chung model có thể mắc lỗi tương quan. Matched caps chỉ cân bằng trần tài nguyên; độ dài prompt, số tokens thực và số repairs có thể khác. Thứ tự live runner cố định có thể bị ảnh hưởng bởi quota/time effects.

External validity: 16 case tổng hợp và một development holdout nhỏ không đại diện doanh nghiệp thực. Chưa có đánh giá bởi chủ quán, đo hiệu quả chiến dịch hoặc dữ liệu đa ngành. Nguồn local trong pilot không chứng minh truy cập web thật. Nhãn held-out không tạo tính blind khi tác giả đã biết case.

Giới hạn kết luận nằm ở cỡ mẫu nhỏ, mỗi tổ hợp chỉ chạy một lần và chưa có điểm người chấm. Khi một cấu hình dừng để hỏi thêm, nó tiêu thụ ít tài nguyên hơn nhưng chưa giải quyết trọn vẹn yêu cầu. So sánh số token cần xét cả trạng thái kết thúc và nội dung được trả về.

## 7.2. Hướng phát triển

Hai thành viên cần chấm độc lập các câu trả lời trên cùng tập đầu ra để đo mức đồng thuận và ghi lý do bất đồng. Vòng thực nghiệm tiếp theo nên cung cấp câu trả lời chuẩn hóa cho câu hỏi làm rõ, sau đó đo tổng chi phí đến khi có đề xuất. Cần lặp lại từng ca để kiểm tra độ ổn định.

Về kỹ thuật, cần xác minh quy trình phối hợp của năm agent khi dùng LLM thật, bao gồm yêu cầu hỗ trợ, sửa phương án và đánh giá lại. Nhóm cần kiểm tra độ mới của nguồn công khai và mức độ từng nguồn hỗ trợ kết luận, đồng thời bổ sung dữ liệu độc lập từ người dùng.

## 7.3. Kết luận

Đồ án cung cấp một prototype tư vấn marketing với năm vai trò logic, điều phối có giới hạn, typed state và risk-aware review. Ma trận offline kiểm tra được hành vi hỗ trợ, sửa phương án và dừng trong các tình huống có kiểm soát. Đây là bằng chứng về cơ chế phần mềm.

Chưa có bằng chứng đủ để kết luận agentic system vượt single/static về chất lượng quyết định hoặc hiệu quả kinh doanh. Đóng góp hiện tại là implementation có thể kiểm tra, protocol so sánh và bộ artifacts truy vết được. Báo cáo phân biệt rõ phần đã quan sát với phần còn cần live experiment và human evaluation.
