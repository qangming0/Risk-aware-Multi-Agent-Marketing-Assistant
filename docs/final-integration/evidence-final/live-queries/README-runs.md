# Báo cáo các lần chạy Live cạnh các ví dụ đã chọn

**Đây là quan sát nhỏ, không phải thực nghiệm.** Không số nào ở đây được dùng cho Chương 6. Chương 6 đo trên `9061450` (thực nghiệm C) và `4e9be3b` (cổng hoàn thiện). Bản demo chạy trên mã khác hai bản đó.

Các báo cáo dưới đây được chép nguyên văn từ thư mục `artifacts/` của máy đã chạy Live, không sửa nội dung. Bản sao lưu có thêm toàn bộ trace nằm ở `~/CS311-demo-backup/` (không commit).

| Tệp | Lần | Mã đã chạy | Mô hình (Groq) | Nội dung chính | Sổ chi phí (đ) | sha256 |
|---|---|---|---|---|---|---|
| REPORT-run8-48fd7f0.md | 8 | `48fd7f0` | openai/gpt-oss-120b (qwen/qwen3.8-27b bị HTTP 403 ở request đầu, nên bỏ qua) | Năm yêu cầu với gpt-oss: 2/5 đạt mọi kiểm tra tự động. Lần chạy lại gặp 4 lỗi mạng, phiên dừng trước khi chép ví dụ. | 7.692,1 (`artifacts/ledger-run8.json`) | d7d03a222431268c9d83a20cd60d9deb3efc29ad139d15ba53acbc4c777376e6 |
| REPORT-run9-7f0b12c.md | 9 | `7f0b12c` | openai/gpt-oss-120b và qwen/qwen3.8-27b | So hai mô hình trên năm yêu cầu (quy tắc đặt trước): gpt-oss 4/5 đạt mọi kiểm tra tự động, 17 câu CÓ; Qwen 2/5, 16 câu CÓ. Giữ gpt-oss-120b. Bốn ví dụ trong thư mục này lấy từ lần 9 (xem README.md). Mục 6 liệt kê lỗi còn mở. | 19.887,5 (`artifacts/ledger-run9.json`) | 71899c4e07c29b6aa1f48519128df3f1de5184ec75a04fc01fc27135de2ea4e7 |
| REPORT-run10-b165fa1-reverted.md | 10 | `b165fa1`, đã **revert** bằng `522a513` (cây code giống hệt `684f011`) | openai/gpt-oss-120b | Bản vá cho yêu cầu 3 (trà sữa, đủ 5 trợ lý), hai cuộc trò chuyện. Lỗi đếm tổng hai lần, lộ giá vốn/ngân sách trong caption và hỏi lại giá vốn/giá bán không còn thấy, nhưng lượt cuối của cả hai cuộc đều PARTIAL (lần 9 là COMPLETE), nên bản vá bị revert theo quy tắc đặt trước. Không thêm ví dụ cho yêu cầu 3. | 5.637,1 (`artifacts/ledger-run10.json`) | 114e86355561c1f6c8e02830381166496918929f59e1b98fa9b9d8726ca4ba83 |

Sổ chi phí tính theo giá niêm yết. Mỗi lượt tìm Tavily được tính 208 đ dù thực tế là 0 đ trong 1.000 lượt miễn phí mỗi tháng, và request lỗi được tính ở mức cao nhất.

Mã demo hiện tại là `522a513`, có cùng cây code với `684f011` (bản lần 9). Vì vậy các ví dụ trong thư mục này khớp với mã demo.
