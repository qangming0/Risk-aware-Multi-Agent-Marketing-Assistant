# Chương 7. Giới hạn, hướng phát triển và kết luận

## 7.1. Giới hạn và threats to validity

Phản hồi đúng cấu trúc, tham chiếu đúng mã nguồn hoặc giữ đúng trần ngân sách vẫn có thể tư vấn kém. Điểm AI giúp xác định các trường hợp cần kiểm tra. Với RQ1, hai người chấm trùng điểm ở 193 trong 195 cặp, nhưng cả hai đều đánh giá cao cả ba thông báo lỗi. Điểm chấm chưa phân biệt được các phản hồi có ích với các lượt thất bại.

Internal validity: fixtures được viết để kích hoạt cơ chế, vì vậy kết quả ablation có yếu tố thiết kế sẵn. Các agents dùng chung model có thể mắc lỗi tương quan. Matched caps chỉ cân bằng trần tài nguyên; độ dài prompt, số tokens thực và số repairs có thể khác. Thứ tự live runner cố định có thể bị ảnh hưởng bởi quota/time effects.

External validity: 16 case tổng hợp và một development holdout nhỏ không đại diện doanh nghiệp thực. Chưa có đánh giá bởi chủ quán, đo hiệu quả chiến dịch hoặc dữ liệu đa ngành. Nguồn local trong pilot không chứng minh truy cập web thật. Nhãn held-out không tạo tính blind khi tác giả đã biết case.

Giới hạn kết luận nằm ở cỡ mẫu nhỏ, mỗi tổ hợp chỉ chạy một lần và điểm chấm tập trung ở mức tối đa. Khi một cấu hình dừng để hỏi thêm, nó tiêu thụ ít tài nguyên hơn nhưng chưa giải quyết trọn vẹn yêu cầu. So sánh số token cần xét cả trạng thái kết thúc và nội dung được trả về.

## 7.2. Hướng phát triển

Hai thành viên nên rà lại ba phản hồi báo lỗi, thống nhất cách dùng mức 0 và N/A, rồi lưu riêng mọi điều chỉnh để đối chiếu với phiếu ban đầu. Vòng thực nghiệm tiếp theo nên cung cấp câu trả lời chuẩn hóa cho câu hỏi làm rõ, sau đó đo tổng chi phí đến khi có đề xuất. Cần lặp lại từng ca để kiểm tra độ ổn định.

Về kỹ thuật, cần xác minh quy trình phối hợp của năm agent khi dùng LLM thật, bao gồm yêu cầu hỗ trợ, sửa phương án và đánh giá lại. Nhóm cần kiểm tra độ mới của nguồn công khai và mức độ từng nguồn hỗ trợ kết luận, đồng thời bổ sung dữ liệu độc lập từ người dùng.

## 7.3. Kết luận

Đồ án cung cấp một prototype tư vấn marketing với năm vai trò logic, điều phối có giới hạn, typed state và risk-aware review. Ma trận offline kiểm tra được hành vi hỗ trợ, sửa phương án và dừng trong các tình huống có kiểm soát. Đây là bằng chứng về cơ chế phần mềm.

Đợt Supervisor v2 cho thấy 9 trong 16 lần sửa giúp phản hồi vượt qua kiểm tra, nhưng 7 lượt vẫn dừng sớm. Nhóm cần ưu tiên phân tích các lỗi ở bước điều phối và bàn giao trước khi tăng ngân sách gọi mô hình. Hai lần chạy trên cùng bộ tình huống dùng mã nguồn khác nhau và không có lần lặp độc lập trong mỗi đợt. Chưa đủ bằng chứng để quy thay đổi cho riêng Supervisor hoặc kết luận kiến trúc nào tạo ra quyết định tốt hơn.


## 7.4. Trạng thái bàn giao release candidate

Tính đến 17/12/2026, runtime của candidate là `4e9be3b`. So với bản dùng cho thực nghiệm live ở Chương 6, candidate bổ sung chặn ngân sách theo literal rõ ràng (`7486671`) và thông báo lỗi Coordinator theo đúng loại lỗi (`4e9be3b`). Gate offline gần nhất chạy lại sau khi chỉ đổi timeout của Streamlit AppTest trong `tests/test_supervisor_ui.py`, không đổi runtime. Kết quả: 1014 tests và 4 subtests đạt, ma trận 22/22 jobs đạt, không có truy cập mạng ngoài, tài sản được bảo vệ khớp hash, Python 3.14.7. Đây là bằng chứng về cơ chế phần mềm ở chế độ Mock, không phải điểm chất lượng tư vấn.

Ở chế độ Mock, ứng dụng đã được diễn tập từ một bản clone mới: cài đặt từ requirements, chạy caption, kế hoạch 5 triệu, đổi còn 2 triệu, ngân sách 0 đồng, tải trace JSON và ảnh PNG trong trình duyệt. Deck đã render bằng LibreOffice Impress 24.2.7 mà không vỡ layout; PowerPoint chưa được kiểm. Kết quả live trong báo cáo vẫn là bằng chứng trên runtime `9061450` với Gemini 3.1 Flash-Lite, khác candidate; nhóm không gọi thêm API ở giai đoạn hoàn thiện.

Các điểm còn mở:

- Gate Mock 17/12 ghi nhận lượt “Đổi ngân sách còn 2 triệu và lập kế hoạch” sinh ảnh do kế thừa yêu cầu poster; ngân sách 2 triệu, phân bổ 1,6 triệu và review mới vẫn đúng. Supervisor Mock cập nhật 19/12 đã sửa trường hợp này với regression/AppTest; nhận diện literal còn giới hạn và không chứng minh hành vi Live.
- SYS09 chưa chạy lại live. Nguyên nhân lỗi HTTP 400 ở bước repair chưa xác định; bản sửa chỉ làm thông báo trung thực hơn, outcome vẫn PARTIAL.
- Cần chấm lại bởi người: 391/393 điểm ở mức tối đa, nên thang điểm hiện tại chưa phân biệt được chất lượng.
- Raw experiment archive gốc của Task C không có trong repository (NOT_AVAILABLE); nhóm không dựng artifacts thay thế.
- Merge vào main và nghiệm thu cuối thuộc về nhóm/người dùng. Không có kết luận Agentic tốt hơn Single/Static.

Vòng chấm lại nên giữ phiếu cũ, tạo phiếu phiên bản mới, yêu cầu người chấm đọc từng output cùng query/context và ghi trích dẫn cho điểm. Hiệu chỉnh trước cách chấm ba output chỉ báo lỗi: mức 0 cho tiêu chí có thể đánh giá nhưng không đáp ứng, N/A khi thực sự không áp dụng/không đủ căn cứ. Hai người chấm độc lập trước khi xem cấu hình/trace, sau đó đối chiếu bất đồng và ghi riêng adjudication. Không thay điểm người bằng điểm Codex.


## 7.5. Quyết định bàn giao bảo thủ

Báo cáo, hình và presentation được hoàn tất trên bằng chứng hiện có. Lỗi budget=0 của Mock browser đã được sửa tối thiểu và xác minh qua natural-language regressions,canonical matrix mới và browser round-trip. Raw archive thiếu và genuine human re-evaluation vẫn mở;người dùng/ChatGPT giữ quyết định nghiệm thu. Không cần gọi thêm model chỉ để cải thiện kết quả. Phân tích causal/quality ranking vẫn cần protocol và human evaluation đáng tin nếu nhóm muốn đưa ra claim mạnh hơn. Có thể dùng tài liệu hiện tại để trình bày nghiên cứu bảo thủ, nhưng chưa tuyên bố human acceptance hay tuân thủ các quy định nộp chưa được cung cấp.
