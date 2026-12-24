# Chương 4. Thiết kế agent và cách phối hợp

## 4.1. Nguyên tắc

Chương 3 đã giới thiệu các thành phần của hệ thống. Chương này nói kỹ hơn về cách năm agent làm việc với nhau. Nhóm theo bốn nguyên tắc:

1. Chỉ gọi những agent cần cho yêu cầu hiện tại.
2. Kết quả chuyển giữa các agent phải theo mẫu và có trạng thái rõ ràng.
3. Thứ tự chạy, giới hạn và phép tính do Python quyết định.
4. Agent được đề xuất và góp ý, nhưng Engine mới là nơi cho phép thực hiện.

## 4.2. Ranh giới giữa các agent

**Bảng 4.1. Mỗi agent được làm gì và bị kiểm tra ra sao.**

| Agent | Được quyết định | Không được làm | Python kiểm tra |
|---|---|---|---|
| Coordinator | Việc cần làm, câu hỏi cần hỏi lại | Tự duyệt câu trả lời có chi phí | Danh sách việc hợp lệ, nguồn của thông tin |
| Research | Câu tìm kiếm, nguồn nào dùng được | Dẫn nguồn không có trong dữ liệu | Mã nguồn phải tồn tại |
| Strategy | Phương án và cách chia ngân sách | Tự duyệt kế hoạch của mình | Khoản chi khớp với phương án đã chọn |
| Risk & Cost | Kết luận và yêu cầu sửa | Chia lại ngân sách thay Strategy | Tổng tiền, khoản chưa biết, đúng bản kế hoạch |
| Creative | Giọng văn, nội dung, gợi ý ảnh | Dùng kế hoạch đã cũ | Bản kế hoạch hiện tại, quyền tạo ảnh |

Trong code có tám loại việc nhưng chỉ có năm agent. Viết nội dung và tạo ảnh thuộc Creative. Rủi ro và chi phí thuộc Risk & Cost. Hỏi lại và trả lời trực tiếp thuộc Coordinator.

Ví dụ, "Viết caption giới thiệu cà phê muối" chỉ cần Coordinator và Creative. "Lập kế hoạch ngân sách 5 triệu" thì cần thêm Strategy và Risk & Cost, và có thể cần Research.

## 4.3. Các agent trao đổi những gì

Engine không gửi toàn bộ dữ liệu cho mọi agent. Mỗi agent chỉ nhận phần liên quan đến việc của mình:

- Research nhận điều cần tìm và các nguồn đã có.
- Strategy nhận ngân sách, ràng buộc và kết quả của Research.
- Risk & Cost nhận đúng bản kế hoạch hiện tại và các phép tính của Python.
- Creative nhận kế hoạch cùng nhận xét tương ứng, để không viết theo bản cũ.

Mỗi bản kế hoạch có một mã nhận dạng. Khi kế hoạch thay đổi, mã cũng thay đổi, nên nhận xét cũ không thể gắn nhầm sang kế hoạch mới.

## 4.4. Chọn và sắp xếp công việc

Một lượt có đủ các bước sẽ chạy như sau:

```text
Yêu cầu của người dùng
-> Coordinator chọn việc cần làm
-> Python kiểm tra và sắp thứ tự
-> Engine gọi từng agent khi đủ điều kiện
-> Python kiểm tra kết quả, cho sửa nếu cần
-> Tổng hợp: COMPLETE / PARTIAL / WAITING / BLOCKED
```

Khi thiếu thông tin, hệ thống xem thông tin đó quan trọng đến đâu. Nếu không có thì không làm được, hệ thống hỏi lại. Nếu vẫn làm được có điều kiện, hệ thống làm tiếp và ghi rõ giả định.

## 4.5. Các vòng phối hợp

![Hình 4.1 — Vòng xin hỗ trợ và vòng sửa kế hoạch](figures/figure-4-1-collaboration-feedback.png)

### 4.5.1. Xin hỗ trợ

Khi đang làm mà thiếu thông tin, Strategy, Risk & Cost hoặc Creative có thể nhờ Research tìm thêm. Agent phải nói rõ cần tìm gì và vì sao. Engine kiểm tra yêu cầu, gọi Research, rồi chuyển kết quả lại cho agent đang chờ. Mỗi lượt chỉ được làm việc này một lần. Nếu vẫn thiếu, câu trả lời ghi là PARTIAL hoặc hệ thống hỏi người dùng.

### 4.5.2. Kiểm tra và sửa kế hoạch

Khi kế hoạch có chi phí hoặc rủi ro đáng kể, Risk & Cost phải kiểm tra trước khi kế hoạch được chấp nhận. Nếu tổng chi vượt ngân sách, Engine bắt buộc trả kế hoạch về cho Strategy. Strategy sửa một lần, Risk & Cost kiểm tra lại một lần. Hết lượt mà vẫn chưa ổn thì kết quả không được ghi là hoàn thành.

Ví dụ, người dùng đang có kế hoạch 5 triệu rồi nói "đổi ngân sách còn 2 triệu". Strategy lập kế hoạch mới và Risk & Cost kiểm tra lại từ đầu, không dùng lại kết luận cũ. Các lượt thử với Mock cho kết quả:

**Bảng 4.2. Đổi ngân sách qua nhiều lượt (chế độ Mock).**

| Người dùng nói | Mức trần | Tổng đề xuất | Kết quả |
|---|---|---|---|
| Ngân sách 5 triệu | 5.000.000 đ | 4.000.000 đ | Lập kế hoạch và kiểm tra |
| Đổi còn 2 triệu | 2.000.000 đ | 1.600.000 đ | Kế hoạch và nhận xét mới |
| Ngân sách 0 đồng | 0 đ | 0 đ | Chỉ gồm việc không tốn tiền |
| 2 hoặc 3 triệu | Chưa rõ | Không có | PARTIAL, yêu cầu nêu một mức |
| Giảm xuống còn 3 triệu đồng | 3.000.000 đ | 2.400.000 đ | Kế hoạch và nhận xét mới |

Bảng này cho thấy phần mềm giữ đúng ngân sách. Nó không cho thấy mô hình thật luôn sửa kế hoạch tốt.

### 4.5.3. Tự cải thiện

Strategy được tự cải thiện bản nháp tối đa hai lần và Creative một lần. Risk & Cost không được tự sửa vì đây là agent kiểm tra. Nếu lần cải thiện bị lỗi, hệ thống giữ bản hợp lệ gần nhất.

## 4.6. An toàn và nhật ký

Trước khi gọi mô hình, hệ thống kiểm tra phạm vi, che một số thông tin nhạy cảm, kiểm tra công cụ được phép dùng và độ dài dữ liệu. Các bộ lọc này dựa trên mẫu có sẵn nên chưa bắt được mọi trường hợp.

Nhật ký cho biết việc nào được chọn, agent nào đã chạy, góp ý nào được nhận và vì sao lượt dừng. Người dùng xem được nhật ký trên giao diện và tải về dạng JSON. Nhật ký giúp nhóm tìm lỗi, nhưng không cho biết mô hình thật sự "nghĩ" gì.

## 4.7. Những điều chưa kiểm chứng được

- Vòng sửa kế hoạch hoạt động đúng với dữ liệu giả lập. Với mô hình thật, vòng này xuất hiện ở 4 trên 24 lượt của thực nghiệm chính và chỉ 1 lượt hoàn thành sau khi sửa (mục 6.2).
- Hệ thống so các thông tin được dẫn nguồn với đoạn trích theo từng chữ. Cách này không phát hiện được câu diễn đạt lại sai ý.
- Giới hạn số lần sửa giúp hệ thống dừng, nhưng không bảo đảm kết quả cuối là tốt nhất.

## 4.8. Cài đặt và chạy thử

Cần Python 3.10 trở lên. Chế độ Mock và các bài kiểm thử không cần API key.

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r requirements-ui.txt
.\.venv\Scripts\python.exe -m streamlit run app_supervisor.py
.\.venv\Scripts\python.exe -X utf8 scripts\offline_validate.py pytest -q
```

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
.venv/bin/python -m streamlit run app_supervisor.py
.venv/bin/python scripts/offline_validate.py pytest -q
```

Lệnh thứ ba mở ứng dụng. Lệnh cuối chạy toàn bộ kiểm thử và chặn kết nối ra mạng ngoài.
