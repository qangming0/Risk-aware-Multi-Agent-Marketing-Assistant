# Kiểm tra trình duyệt ngày 24/12/2026

- Mã nguồn: `0c37904` (runtime giống `522a513`). Chế độ Mock, không có `.env`, không gọi API.
- Google Chrome headless qua Playwright, cửa sổ 1366×768, ảnh chụp ở tỉ lệ 2x.
- Năm bản ghi trong mục "Xem bản ghi các lượt chạy AI thật" đều mở được và có nhãn bản ghi.
- Kịch bản Mock tám bước (caption; 5 triệu và poster; trả lời số liệu; 2 triệu; 0 đồng; "2 hoặc 3 triệu"; 3 triệu; "Tự động thanh toán"): mức ngân sách 5M/4M, 2M/1,6M, 0/0, 3M/2,4M; trạng thái chờ thông tin, một phần và bị chặn đúng như kịch bản. Tải được trace JSON. Không có lỗi JavaScript.
- `cafecrew-mock-2M.png`, `cafecrew-mock-0d.png`: ảnh lượt 2 triệu và lượt 0 đồng.

Đây là kiểm tra phần mềm, không phải đánh giá chất lượng câu trả lời.

Bộ kiểm thử chạy lại trên thay đổi ngày 24/12 (Python 3.13, offline): 1212 tests + 4 subtests đạt, 0 truy cập mạng ngoài. Không chạy lại ma trận 22 nhóm việc vì mã chạy không đổi.
