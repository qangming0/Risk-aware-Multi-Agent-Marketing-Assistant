# Chương 1. Giới thiệu và bài toán

## 1.1. Bối cảnh

Chủ quán cà phê thường diễn đạt nhu cầu marketing bằng yêu cầu ngắn: viết caption, tìm hiểu thị trường, cân nhắc khuyến mãi hoặc phân bổ ngân sách. Những yêu cầu này có mức độ rủi ro và lượng thông tin cần thiết khác nhau. Một caption có thể chỉ cần brief; một quyết định giảm giá cần giá vốn, biên lợi nhuận và điều kiện áp dụng. Hệ thống tư vấn phải nhận ra khi nào có thể trả lời, khi nào cần hỏi thêm và khi nào chỉ nên đưa ra kết luận có điều kiện.

LLM tạo được văn bản trôi chảy nhưng có thể sinh thông tin lệch với đầu vào hoặc kiến thức có căn cứ [6]. Trong marketing, thông tin bịa về địa chỉ, giờ mở cửa, mức giá hoặc hiệu quả doanh thu có thể khiến một bản nháp trở nên khó sử dụng. Vì thế, mục tiêu của đồ án bao gồm chất lượng quyết định, khả năng truy vết và việc biểu đạt thông tin chưa biết.

## 1.2. Phát biểu bài toán

Đầu vào gồm yêu cầu tiếng Việt, lịch sử hội thoại giới hạn, facts, constraints, ngân sách tùy chọn và evidence. Đầu ra là câu trả lời tư vấn hoặc sản phẩm nháp, trạng thái hoàn thành, những giả định/unknowns có liên quan và execution trace. Hệ thống không đăng bài, chạy quảng cáo, thanh toán hoặc gửi thông điệp ra bên ngoài.

Yêu cầu kỹ thuật là ánh xạ mục tiêu sang công việc phù hợp; giữ dữ kiện người dùng và nguồn gốc evidence; kiểm tra ràng buộc tài chính bằng tính toán xác định; cho phép yêu cầu hỗ trợ hoặc sửa phương án; và dừng trong giới hạn tài nguyên. Không yêu cầu mọi lượt đều dùng đủ năm vai trò.

## 1.3. Mục tiêu và câu hỏi nghiên cứu

Đồ án xây dựng năm logical agents gồm Coordinator, Research, Strategy, Risk & Cost và Creative. Decision Model là logic Python điều phối, không phải agent thứ sáu. Các vai trò có thể dùng cùng một model; việc tách vai trò không bảo đảm lỗi độc lập.

RQ1 hỏi liệu kiến trúc agentic có khác single/static về chất lượng quyết định, grounding và tuân thủ constraints khi dùng cùng trần tài nguyên. RQ2 xem vai trò của support và revision qua ablations. RQ3 xem trade-off giữa chất lượng với requests, tokens, latency và các failure modes. Trả lời RQ1/RQ3 cần live outputs và human review; fixture tests chỉ hỗ trợ kiểm chứng cơ chế cho RQ2.

## 1.4. Đóng góp và phạm vi kết luận

Đầu ra kỹ thuật gồm prototype có typed contracts, bounded orchestration, evidence references, risk/cost review và bộ công cụ đánh giá có nhận diện nguồn dữ liệu. Đầu ra nghiên cứu hiện có là protocol so sánh, rubric, ma trận kiểm chứng offline và phân tích giới hạn của bằng chứng lịch sử. Báo cáo chưa xác lập rằng multi-agent vượt trội single agent hoặc cải thiện doanh thu thực tế.

Phạm vi ứng dụng là tư vấn marketing quán cà phê với tình huống tổng hợp. Nhóm chưa triển khai thực địa hoặc đo doanh thu. Đợt chạy trên Gemini cho phép đối chiếu phản hồi và mức sử dụng tài nguyên. Hai thành viên đã chấm 18 phản hồi của đợt Supervisor v2. Điểm tập trung ở mức tối đa nên khó phân biệt chất lượng giữa các cấu hình.
