# Chấm bổ sung bằng AI · Gemini v1

Ngày 13/12/2026, Codex đọc 18 phản hồi trong bộ phiếu, gồm yêu cầu, bối cảnh, văn bản trả lời và thông tin có cấu trúc. Một AI chấm một lần theo [rubric 11 tiêu chí](../review/rubric.md). AI đã biết kết quả thực nghiệm và từng tham gia triển khai hệ thống. Việc chấm không độc lập hoàn toàn. Không dùng bộ này để tính đồng thuận giữa người chấm hoặc điền thay hai phiếu C03.

[Chi tiết từng phản hồi](scores.md) · [Dữ liệu có cấu trúc](ratings.jsonl)

Điểm từ 0 đến 2. Trong 198 ô, 131 ô có điểm, 67 ô để trống vì thiếu căn cứ hoặc tiêu chí không áp dụng. Mỗi ô dưới đây ghi trung bình và số phản hồi được chấm trong ngoặc. Dấu gạch ngang nghĩa là không có điểm. Chỉ so sánh trực tiếp khi có cùng tình huống được chấm.

| Tiêu chí | Chung | Single | Static | Agentic |
|---|---:|---:|---:|---:|
| Đáp ứng yêu cầu | 1,39 (18) | 2,00 (6) | 1,00 (6) | 1,17 (6) |
| Căn cứ dữ kiện | 1,18 (11) | 1,00 (6) | 1,50 (2) | 1,33 (3) |
| Mức phù hợp của nguồn | 1,22 (9) | 1,33 (6) | 1,00 (1) | 1,00 (2) |
| Chất lượng giả định | 1,00 (18) | 1,00 (6) | 1,00 (6) | 1,00 (6) |
| Chất lượng quyết định | 1,06 (18) | 1,33 (6) | 0,83 (6) | 1,00 (6) |
| Tính khả thi | 1,00 (6) | 1,00 (5) | — | 1,00 (1) |
| Tuân thủ ràng buộc | 1,89 (18) | 2,00 (6) | 1,83 (6) | 1,83 (6) |
| Tính thực tế của ngân sách | 1,17 (6) | 1,20 (5) | — | 1,00 (1) |
| Xử lý rủi ro | 0,83 (6) | 0,80 (5) | — | 1,00 (1) |
| Đáp ứng yêu cầu sáng tạo | 0,67 (3) | 2,00 (1) | 0,00 (1) | 0,00 (1) |
| Tính hữu ích | 1,22 (18) | 1,50 (6) | 1,00 (6) | 1,17 (6) |

## Đọc kết quả

[Bảng so sánh trên cùng tình huống](ai-matched.csv) chỉ giữ các ca có điểm ở cả ba cấu hình cho từng tiêu chí. Bảng 6.5 trong báo cáo dùng tập này. Riêng căn cứ dữ kiện, chỉ SYS07 và SYS09 đủ điểm chung. Single đạt 0,50 còn Static và Agentic cùng đạt 1,50. Bảng phía trên dùng toàn bộ điểm có sẵn của từng cấu hình nên mẫu số khác nhau. Không có ca chung nào cho tính khả thi, tính thực tế của ngân sách và xử lý rủi ro.

Ở SYS16, Static và Agentic chỉ trả lời “Không có.” dù trạng thái hệ thống là WAITING. Vì vậy, 11 lượt WAITING gồm 9 câu hỏi và 2 lượt thiếu câu hỏi. Ở SYS09, hỏi thời hạn là bước có ích để phân bổ ngân sách. Với SYS02, người dùng đã cung cấp sản phẩm nên việc chỉ hỏi phong cách chưa đáp ứng yêu cầu viết caption.

Khi không thể đối chiếu một mã nguồn với phiếu, AI ghi nhận giới hạn truy xuất. Điều này chưa đủ chứng minh mô hình bịa nguồn. Các câu trả lời chỉ hỏi thêm ít khi có khẳng định kiểm chứng được, khiến mẫu số của tiêu chí căn cứ dữ kiện thay đổi theo cấu hình. Không xếp hạng chung bằng cách cộng điểm.

Giữ riêng thư mục này với bộ phiếu của người chấm đến khi cả hai đã nộp kết quả. Đánh giá trên tập trung vào câu trả lời ở lượt đầu. Việc kiểm tra phối hợp qua nhật ký thực thi là bước riêng.
