# Task C · So sánh trên Gemini 3.1 Flash-Lite

Đã chạy đủ 18 lượt ngày 13/12/2026. [Bảng kết quả](results/comparison.csv) ghi 7 PARTIAL, 11 WAITING và 0 COMPLETE. [Nhật ký tổng hợp](results/metrics.json) ghi 39 yêu cầu, gồm 3 lần sửa, tổng cộng 104.513 token. [Bộ chấm độc lập](review/README.md) có 18 phản hồi chưa chấm. Hai người chấm dùng hai bản sao riêng. Sau khi chấm, chạy `python -X utf8 scripts/task_c_agreement.py reviewer-A.jsonl reviewer-B.jsonl --output agreement.json` tại thư mục gốc với đường dẫn thực của hai tệp.

Đợt này dùng [sáu ca tiếng Việt](../fixed-v2/cases.vi.json) đã sửa lỗi mã hóa. Mỗi ca giữ nguyên bối cảnh, lịch sử và bằng chứng mô phỏng giữa Single, Static và Agentic. Không gộp số liệu của các đợt Groq. Tệp lock.json lưu mã băm của từng ca trước khi chạy.

## Tái lập

Dùng dự án Free Tier chưa bật thanh toán. Kiểm tra [hạn mức dự án](https://aistudio.google.com/rate-limit) trước khi gọi. Trình chạy không xác định được gói thanh toán từ khóa. Đặt GEMINI_API_KEY trong .env ở thư mục gốc và giữ tệp đó ngoài Git. Dữ liệu gửi đến Google gồm hướng dẫn, lược đồ JSON, đầu vào giả lập và kết quả trung gian. Không bật tìm kiếm bên ngoài hoặc tạo ảnh.

Chạy từ thư mục gốc trong môi trường Python của dự án. Lệnh đầu chỉ kiểm tra kế hoạch. Lệnh thứ hai gọi API thật, chỉ dùng với ca chưa chạy sau khi xác nhận hạn mức. Đọc input.json và dry-run.json trước khi chạy. Giữ lại sổ sử dụng ở artifacts/live-usage.sqlite3.

```powershell
python -X utf8 scripts/task_c_fixed.py SYS09 --provider gemini --output artifacts/check-gemini-SYS09
python -X utf8 scripts/task_c_fixed.py SYS09 --provider gemini --output artifacts/gemini-v1-SYS09 --authorize-live --approval-budget-sha256 35f01d577f623b921430d7bf00674fccd9a4139962ab2825ee0537d712e429ab
```

Thay SYS09 ở cả hai vị trí theo thứ tự SYS09, SYS02, SYS05, SYS07, SYS11, SYS16. Trình chạy giới hạn 3 yêu cầu/phút và 144 yêu cầu/ngày trên máy. Google có thể áp dụng hạn mức thấp hơn. Mỗi ca có tối đa 24 yêu cầu, mỗi cấu hình có tối đa 8 yêu cầu và 6 lần suy luận logic. Mỗi phản hồi JSON được kiểm tra tại máy, có tối đa một lần sửa cho mỗi lần suy luận.

## Tổng hợp và chấm độc lập

Sau khi các tiến trình kết thúc, xuất vào thư mục mới. Không gửi tệp private-mapping.json cho người chấm. Chỉ chuyển bộ phiếu chấm và hướng dẫn cho từng người. Không xem trạng thái chạy xong là điểm chất lượng.

```powershell
python -X utf8 scripts/task_c_fixed_summary.py --version gemini-v1 --output artifacts/summary-gemini
python -X utf8 scripts/task_c_review_pack.py artifacts/review-gemini
```
