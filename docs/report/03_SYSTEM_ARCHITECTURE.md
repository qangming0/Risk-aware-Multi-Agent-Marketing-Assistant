# Chương 3. Kiến trúc hệ thống

## 3.1. Ý tưởng thiết kế

Có yêu cầu chỉ cần một caption, có yêu cầu cần tìm hiểu thị trường, lập kế hoạch và kiểm tra chi phí. Nếu cho mọi yêu cầu chạy qua cùng một chuỗi bước thì vừa chậm vừa tốn tiền. Vì vậy nhóm để Coordinator đọc yêu cầu và chọn việc cần làm, sau đó chỉ gọi các agent liên quan.

Nhóm theo ba nguyên tắc:

- **Việc cần hiểu ngôn ngữ thì giao cho LLM**, ví dụ hiểu ý người dùng, nghĩ phương án, viết nội dung.
- **Việc cần chính xác thì để Python làm**, ví dụ cộng tiền, kiểm tra ngân sách, quyết định khi nào dừng.
- **Không giấu lỗi.** Việc nào chưa xong thì câu trả lời phải ghi là chưa xong.

## 3.2. Kiến trúc tổng thể

![Hình 3.1 — Kiến trúc tổng thể](figures/figure-3-1-system-architecture.png)

Người dùng nhập yêu cầu qua giao diện web (`app_supervisor.py`, viết bằng Streamlit) hoặc dòng lệnh (`cli.py`). Cả hai dùng chung một Engine trong `marketing_team/engine.py`.

Coordinator trả về danh sách việc cần làm theo một mẫu cố định tên là `CoordinatorDecisionV2`. Python kiểm tra danh sách này rồi sắp thứ tự. Các agent chuyên môn chạy lần lượt và ghi kết quả vào vùng dữ liệu chung (Shared State). Cuối cùng Engine tổng hợp câu trả lời.

Các agent gọi mô hình qua một lớp chung trong `marketing_team/providers.py`. Lớp này hỗ trợ Groq, Gemini, OpenAI và một chế độ giả lập tên là Mock để kiểm thử không cần mạng.

## 3.3. Năm agent

**Bảng 3.1. Vai trò của năm agent.**

| Agent | Nhiệm vụ | Nhận vào | Trả ra |
|---|---|---|---|
| Coordinator | Hiểu yêu cầu, chọn việc, phát hiện thông tin còn thiếu | Câu hỏi, lịch sử ngắn, thông tin quán | Danh sách việc hoặc câu hỏi lại |
| Research | Lập câu tìm kiếm, chọn nguồn, tóm tắt | Điều cần tìm, nguồn đã có | Báo cáo tìm hiểu kèm mã nguồn |
| Strategy | Đề xuất phương án và chia ngân sách | Ngân sách, thông tin quán, kết quả Research | Kế hoạch và các khoản chi |
| Risk & Cost | Kiểm tra rủi ro và chi phí của kế hoạch | Kế hoạch, các phép tính của Python | Nhận xét, kết luận, yêu cầu sửa nếu cần |
| Creative | Viết nội dung, gợi ý ảnh | Yêu cầu hoặc kế hoạch đã được kiểm tra | Bản nháp, chỗ cần quán điền thêm |

Đây là năm vai trò, không phải năm mô hình hay năm chương trình riêng. Mỗi vai trò có prompt, dữ liệu đầu vào và mẫu kết quả riêng. Nhóm tách Strategy và Risk & Cost để người đề xuất không tự duyệt kế hoạch của mình.

## 3.4. Cách điều phối

Mỗi việc Coordinator giao chỉ gồm loại việc, mục tiêu, nguồn dữ liệu và có cần tìm thông tin hay không. Coordinator không tự vẽ sơ đồ phụ thuộc giữa các việc. Trong lần thử trước, mô hình đã sắp sai thứ tự kiểm tra, nên nhóm chuyển phần này sang Python.

Engine chọn việc đã đủ điều kiện chạy theo thứ tự: Research, Strategy, Risk, Cost, Content, Image. Khi kế hoạch có ngân sách, Risk & Cost luôn phải kiểm tra sau Strategy.

Trong một lượt, hệ thống cho phép tối đa một lần xin Research hỗ trợ thêm, và tối đa một lần sửa kế hoạch cùng một lần kiểm tra lại. Nhận xét của kế hoạch cũ không được dùng cho kế hoạch mới. Nhờ các giới hạn này, các agent không thể sửa đi sửa lại mãi.

Engine dừng khi đã hết việc, khi cần hỏi người dùng, khi không còn việc nào chạy được, hoặc khi chạm giới hạn.

## 3.5. Dữ liệu dùng chung

Các agent không nhắn tin trực tiếp cho nhau. Mỗi agent trả kết quả theo mẫu định nghĩa bằng Pydantic trong `marketing_team/models.py`. Python kiểm tra xong mới ghi vào dữ liệu chung.

![Hình 3.2 — Dữ liệu đi qua vùng dùng chung](figures/figure-3-3-shared-state.png)

**Bảng 3.2. Các nhóm dữ liệu chính.**

| Nhóm | Nội dung |
|---|---|
| Yêu cầu | Câu hỏi, mục tiêu, thông tin quán, ràng buộc, thông tin còn thiếu |
| Kết quả agent | Báo cáo của Research, Strategy, Risk & Cost và Creative |
| Nguồn tham khảo | Mã nguồn, đường dẫn, đoạn trích, ngày |
| Ngân sách | Mức trần, từng khoản chi, khoản chưa biết |
| Góp ý | Yêu cầu hỗ trợ, yêu cầu sửa, kết quả trước khi sửa |
| Nhật ký | Trạng thái từng việc, số lần gọi, lý do dừng |

Có hai điểm nhóm chú ý khi xử lý tiền. Thứ nhất, chi phí chưa biết được lưu là `null` chứ không phải 0, để hệ thống không kết luận nhầm là đủ tiền. Thứ hai, ngân sách 0 đồng là một giá trị hợp lệ, khác với việc người dùng không nói ngân sách.

Hệ thống chỉ nhớ trong một phiên làm việc: tối đa bốn cặp hỏi đáp trước đó và một số nguồn đã tìm. Khi khởi động lại ứng dụng thì cuộc trò chuyện mất.

## 3.6. Một lượt xử lý diễn ra thế nào

![Hình 3.3 — Các bước của một lượt xử lý](figures/figure-3-2-execution-flow.png)

Trước tiên hệ thống che thông tin nhạy cảm và chặn các yêu cầu ngoài phạm vi, ví dụ "tự động thanh toán". Bộ chặn này dựa trên từ khóa nên chưa bắt được mọi cách nói. Sau đó Coordinator phân tích yêu cầu. Nếu thiếu thông tin quan trọng, hệ thống hỏi lại. Nếu đủ, Engine gọi từng agent, kiểm tra kết quả rồi tổng hợp.

Mỗi lượt kết thúc bằng một trong bốn trạng thái:

- **COMPLETE:** đã làm xong các bước cần thiết.
- **PARTIAL:** mới xong một phần, chưa được xem là đã duyệt.
- **WAITING:** đang chờ người dùng bổ sung thông tin.
- **BLOCKED:** yêu cầu nằm ngoài phạm vi.

COMPLETE chỉ có nghĩa là hệ thống chạy xong. Nó không bảo đảm kế hoạch sẽ hiệu quả ngoài thực tế.

## 3.7. Mô hình và công cụ

Nhóm dùng hai dịch vụ mô hình khi chạy thật. Thực nghiệm chính ở Chương 6 và bản demo dùng `openai/gpt-oss-120b` trên Groq. Các đợt so sánh ban đầu dùng Gemini 3.1 Flash-Lite. Khi một dịch vụ bị lỗi, hệ thống báo lỗi chứ không tự chuyển sang dịch vụ khác.

Mô hình phải trả kết quả đúng mẫu JSON. Nếu sai mẫu, hệ thống cho sửa tối đa một lần. Lỗi mạng hoặc lỗi key thì không sửa kiểu này.

Research tìm thông tin qua Tavily và chỉ đọc các đoạn trích ngắn, không đọc cả trang web. Trong các đợt so sánh ban đầu, nhóm dùng nguồn giả lập có sẵn để ba cấu hình nhận cùng dữ liệu. Trong thực nghiệm chính, nhóm tắt tìm kiếm web. Việc tạo ảnh là tùy chọn; nếu tạo ảnh lỗi thì hệ thống vẫn giữ phần chữ.

Chế độ Mock trả về câu mẫu theo luật có sẵn và không gọi mô hình. Mock giúp kiểm tra phần mềm, không cho biết agent suy luận tốt hay dở.

## 3.8. Giới hạn tài nguyên

Mỗi lần gọi mô hình đều tốn tiền và thời gian, nên nhóm đặt giới hạn cho từng lượt.

**Bảng 3.3. Một số giới hạn mặc định cho một lượt.**

| Nội dung | Giới hạn |
|---|---|
| Lần suy luận / yêu cầu gửi đến dịch vụ | 32 / 48 |
| Lần gọi agent chuyên môn | 8 |
| Hỗ trợ, sửa kế hoạch (cấu hình chung) | 3 lần hỗ trợ, 2 lần sửa, 3 lần kiểm tra |
| Hỗ trợ, sửa kế hoạch (chế độ Supervisor đang dùng) | 1 lần hỗ trợ, 1 lần sửa và 1 lần kiểm tra lại |
| Tự cải thiện bản nháp | Strategy 2, Creative 1, Risk & Cost 0 |
| Công cụ | 5 lần tìm kiếm, 2 lần tạo ảnh |
| Độ dài | 48.000 ký tự đầu vào, 4.000 token đầu ra |
| Thời gian | 180 giây mỗi lượt, 45 giây mỗi yêu cầu HTTP |

Mốc 180 giây được kiểm tra giữa các bước, nên một yêu cầu đang chờ có thể làm lượt kéo dài hơn một chút. Chi phí gọi API và ngân sách marketing của quán là hai con số riêng, không trộn vào nhau.

## 3.9. Phần nào do LLM, phần nào do Python

**Bảng 3.4. Phân chia công việc giữa LLM và Python.**

| Công việc | LLM | Python |
|---|---|---|
| Hiểu yêu cầu | Xác định mục tiêu, chọn việc | Kiểm tra mẫu, chặn việc ngoài phạm vi |
| Tìm thông tin | Đặt câu tìm kiếm, đánh giá nguồn | Gọi công cụ, giới hạn số lần, kiểm tra mã nguồn |
| Lập kế hoạch | Nghĩ phương án, đề xuất khoản chi | Tính tổng, so với ngân sách |
| Kiểm tra rủi ro | Nêu rủi ro, kết luận, đề nghị sửa | Bắt buộc sửa khi vượt ngân sách |
| Viết nội dung | Viết bản nháp, gợi ý ảnh | Thay thông tin chưa rõ bằng chỗ trống |
| Điều phối | Không | Sắp thứ tự, đếm số lần, quyết định dừng |

Python chỉ bảo đảm phép tính và quy trình đúng. Nó không biết một rủi ro có bị bỏ sót hay một ý tưởng có hay không. Phần đó vẫn cần người đọc và chấm.

## 3.10. Hạn chế của kiến trúc

- Các agent chạy lần lượt, chưa chạy song song.
- Các agent dùng chung mô hình nên có thể cùng mắc một lỗi.
- Hệ thống chưa có bộ nhớ lâu dài.
- Có mã nguồn hợp lệ không có nghĩa là nguồn đó ủng hộ điều được viết ra.
- Creative tự khai báo các thông tin đã dùng, nên vẫn có thể sót thông tin chưa kiểm chứng trong câu chữ.

## 3.11. Bản demo CaféCrew

CaféCrew là tên giao diện của bản demo. Mỗi agent có một nhân vật và tên tiếng Việt dễ hiểu, ví dụ Risk & Cost là "Thủ quỹ". Tên và hình chỉ thay đổi cách hiển thị, không đổi cách các agent làm việc.

![Hình 3.4 — Kế hoạch 2 triệu đồng trên CaféCrew (chế độ Mock)](figures/cafecrew-plan-2M.png)

Các điểm chính của bản demo:

- **Hỏi lại khi thiếu số liệu.** Nếu chưa có giá vốn, giá bán hoặc số khách, ứng dụng hỏi lại tối đa một lượt. Trong lúc chờ, nó hiện bản nháp ghi rõ là chưa duyệt.
- **Tính tiền bằng Python.** Mô hình chỉ đưa số lượng và đơn giá. Python tính từng khoản, tổng chi, lãi gộp mỗi ly và số ly cần bán thêm. Kế hoạch 0 đồng không được chứa khoản giảm giá hay quà tặng.
- **Hiện chi phí API.** Mỗi phiên có giới hạn mặc định 50.000 đ. Lượt nào có thể vượt giới hạn thì không được gửi.
- **Có bản ghi dự phòng.** Ứng dụng mở lại được năm lượt chạy AI thật đã lưu mà không gọi API, và ghi rõ đó là bản ghi.

Nhóm chọn `gpt-oss-120b` sau khi thử cùng `qwen/qwen3.8-27b` trên năm yêu cầu. Kiểm tra tự động cho kết quả 4/5 so với 2/5. Đây chỉ là phép thử nhỏ để chọn mô hình.

Bản demo dùng mã nguồn `522a513`. Thực nghiệm chính chạy trên bản `83cd552`, tức là bản demo cộng thêm phần chạy thực nghiệm và hai sửa lỗi (mục 5.2). Các đợt thử ban đầu chạy trên bản cũ hơn (`9061450`). Vì khác mã nguồn nên số liệu ở Chương 6 không phải là điểm của bản demo.
