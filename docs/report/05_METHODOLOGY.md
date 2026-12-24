# Chương 5. Phương pháp thực nghiệm

## 5.1. Ba loại bằng chứng

Nhóm dùng ba loại bằng chứng và không trộn chúng với nhau:

1. **Kiểm thử phần mềm:** code có chạy đúng như thiết kế không.
2. **Chạy giả lập:** các cơ chế hỗ trợ, sửa và dừng có hoạt động không. Phần này dùng câu trả lời soạn sẵn, không gọi mô hình.
3. **Chạy với mô hình thật và người chấm:** câu trả lời thật có tốt không.

Số bài kiểm thử đạt không phải là điểm chất lượng của agent.

Nhóm đã chạy hai đợt so sánh trên Gemini với cùng sáu tình huống. Đợt đầu dùng cách điều phối cũ (`role-decision-v1`). Đợt hai, ngày 16/12/2026, dùng cách điều phối mới (Supervisor v2) trên mã nguồn `9061450`. Đợt hai là kết quả chính của báo cáo.

## 5.2. Dữ liệu và ba cấu hình

Bộ dữ liệu có 16 tình huống tiếng Việt do nhóm soạn: 12 tình huống dùng khi phát triển và 4 tình huống để riêng. Các tình huống gồm viết caption, nghiên cứu, lập kế hoạch, kiểm tra chi phí, hỏi lại, trò chuyện nhiều lượt và hết tài nguyên.

**Bảng 5.1. Ba cấu hình được so sánh.**

| Cấu hình | Cách làm | Xin hỗ trợ và sửa chéo |
|---|---|---|
| Single | Một agent làm tất cả | Không |
| Static | Nhiều agent, kế hoạch cố định từ đầu | Không |
| Agentic | Nhiều agent, có thể thay đổi theo kết quả | Có, trong giới hạn |

Cả ba nhận cùng thông tin và cùng nguồn. Các luật an toàn cũng áp dụng cho cả ba, để Single và Static không bị thiệt vì lý do khác.

## 5.3. Cách chạy

**Chạy giả lập.** Nhóm chạy ba cấu hình với hai kiểu giới hạn: giới hạn bằng nhau và giới hạn mặc định. Nhóm chạy thêm ba lần Agentic, mỗi lần tắt một cơ chế: xin hỗ trợ, góp ý chéo hoặc tìm kiếm bổ sung. Tổng cộng có 9 lần chạy, mỗi lần 16 tình huống, tức 144 lượt.

**Chạy thật.** Kế hoạch ban đầu là 42 lượt trên 14 tình huống bằng Groq. Do hạn mức của Groq, nhóm thu gọn còn 18 lượt trên 6 tình huống và chuyển sang Gemini 3.1 Flash-Lite. Sáu tình huống là:

- SYS02: viết caption.
- SYS05: dùng kết quả của một khảo sát nhỏ.
- SYS07: hai nguồn nói ngược nhau.
- SYS09: chia ngân sách.
- SYS11: lập kế hoạch khi thiếu báo giá.
- SYS16: đổi ngân sách giữa cuộc trò chuyện.

Mỗi cấu hình chạy mỗi tình huống một lần, theo thứ tự Single, Static, Agentic. Mỗi cấu hình được gửi tối đa 8 yêu cầu và suy luận 6 lần cho một tình huống. Các yêu cầu cách nhau ít nhất 21 giây.

Cách chạy này có hai điểm yếu. Vì chỉ chạy một lần, nhóm không biết kết quả dao động bao nhiêu. Vì thứ tự cố định và ba cấu hình dùng chung hạn mức token, cấu hình chạy sau có thể bị thiệt.

## 5.4. Cách đánh giá

Nhóm ghi lại trạng thái cuối, số yêu cầu, số lần sửa, số token và thời gian gọi API. "Chạy xong" nghĩa là quy trình không bị dừng giữa chừng. "COMPLETE" nghĩa là yêu cầu được giải quyết trọn vẹn. Một lượt có thể chạy xong nhưng chỉ đạt PARTIAL.

**Điểm AI ở đợt đầu.** Codex chấm 18 câu trả lời theo 11 tiêu chí, mỗi tiêu chí 0, 1 hoặc 2 điểm. Nhóm chỉ xem điểm này để tham khảo và không trộn với điểm của người.

**Người chấm vòng một.** Hai thành viên chấm riêng 18 câu trả lời của đợt Supervisor v2 theo 11 tiêu chí. Tên cấu hình được ẩn và thứ tự được xáo. Tuy vậy, hai người đã biết một phần kết quả dự án nên vẫn có thể bị ảnh hưởng.

**Người chấm vòng hai.** Hai người chấm lại ba tiêu chí chính: căn cứ dữ kiện, chất lượng quyết định và tuân thủ ràng buộc. Phiếu chỉ hiện câu trả lời, không hiện nhật ký xử lý. Nhóm thống nhất chấm câu chỉ báo lỗi là 0/0/0 và câu hỏi lại vì thiếu dữ kiện là 2/1/2.

Nhóm đo mức đồng ý giữa hai người bằng tỷ lệ trùng điểm và hệ số Cohen's κ. Hệ số này trừ đi phần trùng do ngẫu nhiên. Các cặp có N/A được bỏ ra khi tính.

## 5.5. Lưu kết quả và xử lý lỗi

Mỗi lần chạy lưu cấu hình, kết quả từng tình huống và số liệu tổng hợp. Các lượt lỗi vẫn được giữ và tính vào kết quả. Khi chạy thật bị lỗi, nhóm không thay bằng Mock và không đổi sang mô hình khác. Vì dữ liệu ít, nhóm chỉ thống kê mô tả, không kiểm định thống kê.

## 5.6. Giới hạn của đợt Supervisor v2

Mỗi tình huống có trần chung 24 yêu cầu, 18 lần suy luận và 12 lần sửa. Yêu cầu bị lỗi mạng không được tự gửi lại. Mỗi lần sửa đều tính vào giới hạn. Nguồn tham khảo là nguồn giả lập, nên thực nghiệm này không đo khả năng tìm thông tin trên web.

## 5.7. Kiểm thử phần mềm

Nhóm viết kiểm thử cho các phần: kiểm tra mẫu dữ liệu, thứ tự chạy, giới hạn, ngân sách, giao diện và xử lý lỗi. Khi chạy kiểm thử, kết nối ra mạng ngoài bị chặn. Kết quả nằm ở mục 6.13.
