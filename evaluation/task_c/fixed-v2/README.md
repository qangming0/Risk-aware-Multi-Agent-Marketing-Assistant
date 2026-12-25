# Sáu tình huống có bằng chứng mô phỏng

`cases.vi.json` giữ câu hỏi, lịch sử và ngân sách gốc, bổ sung ràng buộc và nguồn mô phỏng. Các địa chỉ `example.test` là giả lập. Tác giả đã biết trước các tình huống này, nên đây không phải tập kiểm thử kín.

| Ca | Điều cần đối chiếu |
|---|---|
| SYS09 | Phân bổ 5 triệu, phân biệt giá in với chi phí chưa biết |
| SYS02 | Caption không tự đặt tên, giá hay ưu đãi |
| SYS05 | Giới hạn suy rộng từ khảo sát nhỏ |
| SYS07 | Giữ hai quan sát trái chiều theo thời điểm |
| SYS11 | Lập kế hoạch khi chưa có báo giá |
| SYS16 | Thay ngân sách 5 triệu bằng 2 triệu trong hội thoại |

`budget.json` là giới hạn cho mỗi ca, `lock.json` là mã băm dữ liệu, prompt và cấu hình. Xem kế hoạch của một ca mà không gọi API:

```bash
.venv/bin/python scripts/task_c_fixed.py SYS09 --output artifacts/fixed-check-09
```
