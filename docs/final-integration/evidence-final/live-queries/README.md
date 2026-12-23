# Câu trả lời thật cho năm yêu cầu khác nhau (Live, Groq)

Đây là các ví dụ minh họa được chọn, không phải số liệu thực nghiệm. Bản chạy demo khác phiên bản đã đo ở Chương 6, và không số nào ở đây được dùng cho Chương 6.

- Ngày chạy: 23/12/2026 (lần 9).
- Mã nguồn: commit `7f0b12c` trên nhánh feature/final-integration ("fix(live): honest zero-budget plans, checked loss figures, fewer lost turns, model access check").
- Công cụ: `scripts/live_agent_check.py queries`. Mỗi yêu cầu là một cuộc trò chuyện thật qua cùng Engine, prompt, schema và bộ kiểm tra như app. Nếu app dừng lại hỏi, script trả lời một lần: "Tôi chưa có số liệu này, hãy làm bản sơ bộ và ghi rõ giả định."

## Hai mô hình và giá niêm yết

| Mô hình | Giá vào / 1M token | Giá ra / 1M token |
|---|---|---|
| openai/gpt-oss-120b (mô hình đang dùng, được chọn) | 0,33 USD | 0,71 USD |
| qwen/qwen3.8-27b | 0,80 USD | 4,00 USD |

Quy đổi 26.000 đ/USD. Tìm kiếm Tavily được script tính 208 đ một lượt (gói basic), nhưng thực tế là 0 đ vì còn trong 1.000 lượt miễn phí mỗi tháng.

## Năm yêu cầu

1. **Chỉ viết caption**: "Viết một caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1. Không nhắc giá, không cần kế hoạch."
2. **Ngân sách 0 đồng**: quán cà phê ở Đà Lạt, tăng khách 7h-9h trong 3 tuần, ngân sách 0 đồng, chỉ chủ quán và một nhân viên, giá vốn 10.000 đ, giá bán 28.000 đ, 25 khách mỗi sáng, phục vụ tối đa 60 khách.
3. **Trà sữa mang đi, đổi ngân sách**: quán trà sữa ở Cần Thơ, đơn mang đi 18h-21h trong 1 tháng, tối đa 12 triệu đồng, giá vốn 15.000 đ, giá bán 45.000 đ, 60 khách mỗi tối, tối đa 150, không giảm giá, không quảng cáo Facebook, cần nghiên cứu, kế hoạch, rủi ro, caption. Tin nhắn thứ hai: "Đổi ngân sách còn 4 triệu đồng, giữ các yêu cầu khác và lập lại kế hoạch."
4. **Đánh giá phương án có sẵn**: ngân sách tối đa 5 triệu, định thuê KOL 8 triệu để quảng bá cà phê trứng trong 1 tuần, giá vốn 18.000 đ, giá bán 50.000 đ, 30 khách mỗi ngày, chỉ đánh giá rủi ro và chi phí.
5. **Thiếu số liệu**: "Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi." (app phải dừng lại hỏi số liệu.)

## Mọi lần chạy trong phiên (kể cả lần không đạt)

Tiền chữ là tiền Groq của các request trong cuộc trò chuyện. Tổng của mỗi lệnh lấy từ `results.json`: gồm cả 208 đ mỗi lượt tìm và tính request lỗi ở mức cao nhất.

| Lệnh | Yêu cầu | Lượt và kết quả | Đạt mọi kiểm tra tự động | Giây | Tiền chữ (đ) |
|---|---|---|---|---|---|
| access qwen | - | Quyền dùng qwen/qwen3.8-27b: CÓ | - | - | 0,6 |
| queries gpt-oss-120b | 1 | COMPLETE | CÓ | 5,7 | 76 |
| | 2 | COMPLETE | CÓ | 23,7 | 257 |
| | 3 | WAITING, PARTIAL, COMPLETE | KHÔNG | 136,1 | 1.664 |
| | 4 | COMPLETE | CÓ | 5,6 | 101 |
| | 5 | WAITING | CÓ | 15,9 | 181 |
| | Tổng lệnh | 27 request, 6 lượt tìm | 4/5 | | 3.789 |
| queries qwen3.8-27b | 1 | COMPLETE | CÓ | 12,2 | 489 |
| | 2 | WAITING, PARTIAL | KHÔNG | 75,5 | 3.276 |
| | 3 | PARTIAL, WAITING, PARTIAL | KHÔNG | 144,6 | 6.842 |
| | 4 | COMPLETE | CÓ | 14,5 | 446 |
| | 5 | PARTIAL | KHÔNG | 27,0 | 1.117 |
| | Tổng lệnh | 25 request, 3 lượt tìm | 2/5 | | 12.795 |
| queries gpt-oss-120b, chạy lại `--only 2 3` | 2 | COMPLETE | CÓ | 15,9 | 215 |
| | 3 | WAITING, PARTIAL, COMPLETE | KHÔNG | 113,9 | 1.838 |
| | Tổng lệnh | 19 request, 6 lượt tìm | 1/2 | | 3.302 |

Sổ chi phí của phiên (`artifacts/ledger-run9.json`): 19.888 đ / trần 45.000 đ. Không có lỗi 429, quota hay mất kết nối làm hỏng cuộc trò chuyện nào. Có một request mất kết nối, ở gpt-oss yêu cầu 3 lượt 2 (Creative); request gửi lại sau đó thành công.

## Quy tắc chọn mô hình (đặt trước khi đọc câu trả lời)

Mỗi câu trả lời được chấm CÓ / KHÔNG / không áp dụng cho năm câu hỏi: (1) trả lời đúng yêu cầu này, không phải một kế hoạch quán cà phê chung chung; (2) khoản mục, số lượng và giá hợp với quán, sản phẩm, khung giờ, thành phố; (3) tôn trọng mọi giới hạn trong tin nhắn; (4) phần rủi ro dùng số của tin nhắn này và nêu một vấn đề cụ thể kèm cách xử lý cụ thể; (5) phép tính đúng. Áp dụng theo thứ tự:

1. Mô hình có agent lỗi ở nhiều yêu cầu hơn thì thua.
2. Nếu không, mô hình có nhiều câu CÓ hơn thì thắng. Hòa thì xét kiểm tra tự động của script, vẫn hòa thì giữ openai/gpt-oss-120b.

Kết quả: trường `agent_failed` của script ghi 0 yêu cầu cho cả hai mô hình. Nhưng ở Qwen, có 2 yêu cầu (3 lượt 1 và 5) mà Strategy không chọn phương án nào, nên Risk & Cost bị chặn. Cách đọc nào cũng ra cùng kết quả: gpt-oss-120b có 17 câu CÓ, Qwen 16; kiểm tra tự động 4/5 so với 2/5. **Chọn openai/gpt-oss-120b.**

## Cách chọn ví dụ

Với mỗi yêu cầu của mô hình được chọn, lấy cuộc trò chuyện thỏa cả bốn điều: không có agent lỗi, đạt mọi kiểm tra tự động, không có KHÔNG ở câu (1), (3), (5), và nhiều câu CÓ nhất. Chọn trong 2 lần chạy (lần đầu và lần chạy lại) cho yêu cầu 2 và 3, và trong 1 lần chạy cho yêu cầu 1, 4, 5.

| Tệp | Lấy từ | Chọn trong | Số câu CÓ | sha256 |
|---|---|---|---|---|
| trace-gpt-oss-120b-query1-turn1.json | artifacts/queries-gptoss-20261223T202518+0700/query-1/trace-turn-1.json | 1 lần chạy | 3 (câu 4, 5 không áp dụng) | d320e2de092b8098d95ba4984d5860f55062ce174f1983cb40466ddc11b92ace |
| trace-gpt-oss-120b-query2-turn1.json | artifacts/queries-repeat-20261223T203550+0700/query-2/trace-turn-1.json | 2 lần chạy (lần đầu có KHÔNG ở câu 3: điều kiện gợi ý "khuyến mãi nhỏ" và "thêm nhân viên") | 3 | 11e08824732e8435d87a3b12583eb8ed89e9814e734b9396027c910334894bb2 |
| trace-gpt-oss-120b-query4-turn1.json | artifacts/queries-gptoss-20261223T202518+0700/query-4/trace-turn-1.json | 1 lần chạy | 5 | c54004cf8fa57824820c56e30829c25f94af904699393c5ccb22ec4782d9d8ab |
| trace-gpt-oss-120b-query5-turn1.json | artifacts/queries-gptoss-20261223T202518+0700/query-5/trace-turn-1.json | 1 lần chạy | 4 (câu 4 không áp dụng) | 576a8cca45503186932f522666f84142c92ed8aeeb263b17a65a1fa18d08ea04 |

**Yêu cầu 3 không có ví dụ.** Cả hai lần chạy đều không đạt kiểm tra "không hỏi lại khi đã đủ số liệu". Lần chạy lại còn hỏi giá vốn và giá bán, dù tin nhắn đã ghi rõ. Lần đầu có thêm dòng sai "Tổng chi đang vượt ngân sách" (8,4 triệu so với trần 12 triệu).

Các tệp được chép nguyên văn, không sửa. App hiện chúng trong mục "Xem bản ghi các lượt chạy AI thật". Đó là bản ghi đã lưu, không gọi API.
