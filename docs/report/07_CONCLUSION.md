# Chương 7. Kết luận và hướng phát triển

## 7.1. Hạn chế

**Về thực nghiệm chính.** Thực nghiệm chỉ có 8 tình huống do nhóm soạn, một mô hình và một người chấm trong nhóm. Mỗi lỗi tính 1 điểm bất kể nặng nhẹ. Khi AI chấm lại, tổng lỗi gần giống nhưng chỉ 63,6% số mục trùng với người chấm, nên điểm từng mục chưa ổn định. Tìm kiếm web bị tắt nên Research gần như không tham gia. Hai lỗi của cách năm agent được sửa sau khi chạy thử, trước khi khóa đề.

**Về các đợt thử ban đầu.** Mỗi cấu hình chỉ có sáu tình huống, chạy một lần, theo thứ tự cố định, với nguồn tham khảo giả lập. Hai người chấm đều là thành viên nhóm. Vòng đầu cho điểm quá cao, kể cả với câu báo lỗi. Vòng sau có κ từ 0,42 đến 0,67, nhưng giảm rõ khi bỏ các câu dễ chấm. Nhóm không dùng các đợt này để xếp hạng.

**Về hệ thống.** Kết quả đúng mẫu và đúng ngân sách vẫn có thể là lời khuyên kém. Các agent dùng chung mô hình nên có thể cùng sai. Nhóm chưa có chủ quán nào dùng thử và chưa đo hiệu quả kinh doanh.

## 7.2. Bản demo hiện tại

Bản demo dùng mã nguồn `522a513`. Ngày 23/12/2026, nhóm chạy thử với `gpt-oss-120b` trên Groq và Tavily. Đây là quan sát nhỏ, không thuộc thực nghiệm ở Chương 6. Bản này chưa có hai sửa lỗi của nhánh thực nghiệm (mục 5.2).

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

- Sửa các lỗi làm mất câu trả lời: ghi rõ lý do khi bộ kiểm tra từ chối, và vẫn đưa cho người dùng phần đã làm được.
- Sửa cách Coordinator giao việc, để yêu cầu cần so sánh phương án luôn có Strategy tham gia.
- Thử cách kết hợp: việc đơn giản dùng một agent, việc nhiều phần mới dùng nhiều agent.
- Đưa hai sửa lỗi của nhánh thực nghiệm vào bản demo và sửa các lỗi ở mục 7.2.
- Chạy lại với tình huống mới, có bật tìm kiếm web, thêm người chấm ngoài nhóm và phân biệt lỗi nặng với lỗi nhẹ.
- Cho một vài chủ quán dùng thử và góp ý.

## 7.4. Kết luận

Nhóm đã xây dựng được một trợ lý marketing gồm năm agent cho quán cà phê nhỏ. Hệ thống biết chọn agent theo yêu cầu, tách việc đề xuất khỏi việc kiểm tra, tính tiền bằng Python và dừng trong giới hạn. Khi có lỗi, hệ thống ghi là chưa hoàn thành thay vì giấu đi.

Khi chạy giả lập, các cơ chế hỗ trợ và sửa kế hoạch hoạt động đúng thiết kế. Khi chạy với AI thật trên 8 tình huống, năm agent mắc 66 lỗi, một agent mắc 37 lỗi, và năm agent tốn gấp khoảng ba lần. Trong phạm vi này, một agent là lựa chọn tốt hơn.

Bài học lớn nhất của nhóm là thêm agent không tự làm kết quả tốt hơn. Mỗi agent thêm vào là thêm một lần bàn giao và một chỗ có thể hỏng. Muốn nhiều agent có ích thì phải làm tốt việc giao việc, kiểm tra kết quả và xử lý khi một bước bị lỗi. Đây là những phần nhóm sẽ ưu tiên nếu làm tiếp.
