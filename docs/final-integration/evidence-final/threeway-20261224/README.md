# Thực nghiệm chính ngày 24/12/2026: một agent và năm agent

8 tình huống × 2 cách × 3 lần = 48 lượt, mô hình `openai/gpt-oss-120b` trên Groq, tắt tìm web.

- **Mã nguồn:** nhánh `experiment/three-way-20261224`, commit `83cd552`. Bản này khác bản demo `522a513`: có thêm phần chạy thực nghiệm và hai sửa lỗi (`5fcd60c`) làm sau các lượt chạy thử, trước khi khóa đề. Hai sửa lỗi chỉ có tác dụng ở cách năm agent.
- **Kết quả theo luật đã khóa:** A (một agent) 37 lỗi, C (năm agent) 66 lỗi; C thắng 2 tình huống, thua 6, hòa 0. A tốt hơn C.

| File | Nội dung |
|---|---|
| `DE_VA_DAP_AN.md` | Đề, đáp án và luật tính lỗi đã chốt |
| `runs.csv` | 48 lượt: lỗi từng mục (0/1), tiền, thời gian, số yêu cầu, số lần sửa. Chép từ báo cáo kết quả Minh gửi, đã cộng lại và đối chiếu với file điểm |
| `cham-diem.json` | Điểm và ghi chú của người chấm cho 44 câu có trả lời |
| `cham-lan-2-AI.json`, `DOI_CHIEU_CHAM_LAN_2_AI.md` | AI (Claude) chấm lần hai 44 câu, phân tích phụ thêm sau kết quả chính, không phải người chấm thứ hai |
| `phieu-cham.html` | Phiếu chấm giấu tên cách làm, gồm nguyên văn 44 câu trả lời |

Trace, `runs.json` và `lock.json` nằm trên máy chạy thực nghiệm (`artifacts/threeway-main`), chưa đưa vào kho mã nguồn.

Bốn lượt không ra câu trả lời, mỗi lượt tính 5 lỗi, đều thuộc cách C:

| Mã | Tình huống | Lý do ghi trong trace |
|---|---|---|
| K754, K729 | 5 | Coordinator trả lời thẳng; bộ kiểm tra từ chối câu trả lời 2 lần, trace chỉ ghi `value_error` |
| K135 | 5 | Risk & Cost trả sai mẫu 2 lần (một chuỗi rỗng trong danh sách điều kiện) |
| K472 | 7 | Groq trả HTTP 400 `json_validate_failed` cho Strategy 2 lần ở tin nhắn thứ hai |

Tính lại các tổng: `awk -F, 'NR>1{s[$3]+=$10} END{for(k in s) print k, s[k]}' runs.csv`.
