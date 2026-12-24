# Chương 1. Giới thiệu đề tài

## 1.1. Lý do chọn đề tài

Chủ quán cà phê nhỏ thường tự làm marketing. Họ hay cần những việc như viết caption, tìm hiểu khách quanh quán, quyết định có nên giảm giá không, hoặc chia một khoản ngân sách vài triệu đồng. Các việc này không giống nhau về độ khó và độ rủi ro. Viết sai một caption thì sửa lại được, còn chia sai ngân sách hoặc giảm giá quá tay thì quán mất tiền thật.

Các mô hình ngôn ngữ lớn (LLM) viết tiếng Việt khá tốt, nhưng có thể bịa thông tin [6]. Với quán cà phê, thông tin bịa có thể là địa chỉ, giờ mở cửa, giá bán hoặc hiệu quả quảng cáo. Vì vậy nhóm muốn làm một trợ lý biết khi nào trả lời được, khi nào phải hỏi lại, và nói rõ điều gì chưa biết.

## 1.2. Bài toán

**Đầu vào** là một yêu cầu bằng tiếng Việt, có thể kèm vài lượt trò chuyện trước, thông tin về quán, ngân sách và các nguồn tham khảo.

**Đầu ra** là câu trả lời hoặc bản nháp, kèm trạng thái của lượt xử lý, các giả định, những điều chưa biết và nhật ký các bước hệ thống đã làm.

Hệ thống cần làm được bốn việc:

- Chọn đúng việc cần làm, không bắt mọi yêu cầu đi qua đủ năm agent.
- Giữ đúng thông tin người dùng đã cho và ghi lại nguồn của thông tin tìm được.
- Tính tiền bằng code Python, không để mô hình tự cộng.
- Cho phép sửa phương án khi có vấn đề, nhưng phải dừng sau một số lần nhất định.

Hệ thống chỉ tư vấn và tạo bản nháp. Nó không tự đăng bài, chạy quảng cáo, thanh toán hay nhắn tin cho khách.

## 1.3. Mục tiêu và câu hỏi nghiên cứu

Mục tiêu chính của đồ án là tìm hiểu cách nhiều AI agent phối hợp với nhau. Marketing cho quán cà phê là bài toán để áp dụng. Nhóm xây dựng năm agent: Coordinator, Research, Strategy, Risk & Cost và Creative. Phần điều phối (Engine) viết bằng Python, không phải là agent thứ sáu. Năm agent có thể dùng chung một mô hình, nên chúng vẫn có thể mắc lỗi giống nhau.

Nhóm đặt ra ba câu hỏi:

- **RQ1:** Cách làm nhiều agent (Agentic) có cho câu trả lời khác gì so với một agent (Single) và quy trình cố định (Static), khi cả ba có cùng giới hạn tài nguyên?
- **RQ2:** Việc xin hỗ trợ và sửa phương án giữa các agent có tác dụng gì? Nhóm thử tắt từng cơ chế để xem.
- **RQ3:** Đổi lại, Agentic tốn thêm bao nhiêu lần gọi mô hình, token và thời gian, và hay gặp lỗi gì?

Để trả lời RQ1 và RQ3 cần chạy với mô hình thật và có người chấm. Các bài kiểm thử với dữ liệu giả lập chỉ giúp trả lời một phần RQ2.

## 1.4. Kết quả đạt được và phạm vi

Nhóm đã xây dựng được một ứng dụng gồm năm agent biết chia việc, hỏi lại khi thiếu thông tin và kiểm tra ngân sách. Khi chạy giả lập, tắt từng cơ chế hỗ trợ, góp ý hoặc tìm bổ sung đều làm giảm số tình huống hoàn thành, từ 10 xuống còn 8 hoặc 9 trên 16.

Với AI thật, nhóm so sánh một agent và năm agent trên 8 tình huống, mỗi tình huống chạy 3 lần. Khoảng hai phần ba số câu có trả lời (30/44) chỉ mắc từ 0 đến 2 lỗi trên 5 mục. Tuy vậy, năm agent mắc nhiều lỗi hơn một agent (66 so với 37), một phần đáng kể do 4 lượt không ra được câu trả lời. Theo luật chấm đã chốt trước khi chạy, một agent làm tốt hơn trong 8 tình huống này. Năm agent cũng tốn tiền và thời gian gấp khoảng ba lần.

Kết quả này không như nhóm mong đợi, nhưng nó cho thấy khi thêm agent thì lỗi phát sinh ở đâu. Mục 6.2 và 6.4 trình bày phần này.

Đồ án chỉ xét quán cà phê nhỏ, với các tình huống do nhóm tự soạn. Nhóm chưa thử tại quán thật nên chưa đo được hiệu quả kinh doanh.
