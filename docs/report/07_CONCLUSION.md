# Chương 7. Kết luận và hướng phát triển

## 7.1. Hạn chế

**Về thực nghiệm.** Mỗi cấu hình chỉ có sáu tình huống và mỗi tình huống chỉ chạy một lần, theo thứ tự cố định. Dữ liệu do nhóm tự soạn, nguồn tham khảo là giả lập. Người soạn cũng biết trước tình huống, kể cả bốn tình huống để riêng.

**Về chấm điểm.** Chỉ có hai người chấm và cả hai đều là thành viên nhóm. Vòng đầu cho điểm quá cao, kể cả với câu báo lỗi. Vòng sau có κ từ 0,42 đến 0,67, nhưng giảm rõ khi bỏ các câu dễ chấm. Nhóm chưa thống nhất các điểm lệch và chưa chấm lại tám tiêu chí phụ.

**Về hệ thống.** Kết quả đúng mẫu và đúng ngân sách vẫn có thể là lời khuyên kém. Các agent dùng chung mô hình nên có thể cùng sai. Nhóm chưa có chủ quán nào dùng thử và chưa đo hiệu quả kinh doanh.

## 7.2. Bản demo hiện tại

Bản demo dùng mã nguồn `522a513`. Ngày 23/12/2026, nhóm chạy thử với `gpt-oss-120b` trên Groq và Tavily. Đây là quan sát nhỏ, không thuộc thực nghiệm ở Chương 6.

- **Một kịch bản cần đủ năm agent:** cả 3 lượt đều chạy đủ năm agent, nhưng cả 3 đều dừng ở PARTIAL, chủ yếu vì Research chỉ tìm được một phần thông tin.
- **Năm yêu cầu khác nhau:** 4/5 yêu cầu qua hết kiểm tra tự động, gồm viết caption, kế hoạch 0 đồng, đánh giá việc thuê KOL và hỏi lại khi thiếu số liệu. Yêu cầu về quán trà sữa nhiều bước chưa đạt.
- **Thử sửa yêu cầu trà sữa:** bản sửa bỏ được vài lỗi, nhưng lượt cuối của cả hai cuộc trò chuyện lại thành PARTIAL. Theo quy tắc đặt trước, nhóm bỏ bản sửa này.

Các lỗi còn lại khi chạy với AI thật:

- Có lúc hỏi lại giá vốn, giá bán dù người dùng đã cho.
- Có lúc cộng một khoản chi hai lần rồi báo vượt ngân sách sai.
- Caption có thể lộ giá vốn hoặc ngân sách của quán.
- Khi giảm ngân sách, mô hình có thể ghi các khoản phải trả tiền thành 0 đ.
- Phần rủi ro đôi khi chung chung hoặc gợi ý trái với điều người dùng đã nói, ví dụ gợi ý thêm nhân viên khi ngân sách là 0 đồng.
- Research thường chỉ xong một phần, và Creative có thể bị từ chối vì dùng thông tin chưa có nguồn.
- Khi chạy Mock bằng dòng lệnh, lượt đổi ngân sách còn 2 triệu vẫn tạo ảnh dù không được yêu cầu. Giao diện web không bị lỗi này.

Danh sách đầy đủ nằm trong `docs/final-integration/KNOWN_ISSUES.md`.

## 7.3. Hướng phát triển

- Thống nhất các điểm chấm lệch, chốt quy tắc trước khi chấm và chấm nốt tám tiêu chí phụ. Nên có thêm người chấm ngoài nhóm.
- Chạy mỗi tình huống nhiều lần và đổi thứ tự ba cấu hình.
- Soạn sẵn câu trả lời cho các câu hỏi lại, để đo chi phí đến khi có đề xuất cuối cùng.
- Kiểm tra vòng hỗ trợ và vòng sửa với mô hình thật. Chạy lại SYS09 và lưu nội dung lỗi.
- Sửa các lỗi của bản demo ở mục 7.2, trước hết là lỗi hỏi lại và lỗi cộng hai lần.
- Cho một vài chủ quán dùng thử và góp ý.

## 7.4. Kết luận

Nhóm đã xây dựng được một trợ lý marketing gồm năm agent cho quán cà phê nhỏ. Hệ thống biết chọn agent theo yêu cầu, tách việc đề xuất khỏi việc kiểm tra, tính tiền bằng Python và dừng trong giới hạn. Khi có lỗi, hệ thống ghi là chưa hoàn thành thay vì giấu đi.

Trong môi trường giả lập, các cơ chế hỗ trợ và sửa kế hoạch hoạt động đúng thiết kế. Khi chạy với mô hình thật, 9 trong 16 lần sửa thành công, 7 lượt vẫn dừng sớm và chỉ 2 trên 18 câu trả lời hoàn thành trọn vẹn. Nhóm chưa có đủ bằng chứng để nói Agentic tốt hơn Single hay Static.

Bài học lớn nhất của nhóm là thêm agent không tự làm kết quả tốt hơn. Phần khó nằm ở việc bàn giao giữa các agent, kiểm tra kết quả và cách chấm điểm. Đây là những phần nhóm sẽ ưu tiên nếu làm tiếp.
