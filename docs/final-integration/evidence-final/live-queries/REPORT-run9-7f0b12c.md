# CS311 CaféCrew, lần 9 (23/12/2026): sửa lỗi lần 8 và so lại hai mô hình trên Groq

## 0. Kết luận

Sau bản vá, Live trả lời đúng theo từng yêu cầu ở 4/5 yêu cầu với gpt-oss-120b: caption, kế hoạch 0 đồng, đánh giá KOL và hỏi lại khi thiếu số liệu đều đúng việc. Yêu cầu trà sữa nhiều bước vẫn hỏi lại dù đã đủ số liệu, ở cả lần đầu lẫn lần chạy lại. Chọn **openai/gpt-oss-120b**, vì theo quy tắc phần D nó có 17 câu CÓ so với 16 của Qwen, đạt kiểm tra tự động 4/5 so với 2/5, và không có agent nào dừng giữa chừng. Còn Qwen có 2 yêu cầu mà Strategy không chọn phương án, nên Risk & Cost bị chặn. Tiền chữ Groq của Qwen cũng gấp khoảng 5 lần (12.170 đ so với 2.279 đ cho cùng năm yêu cầu).

## 1. Phần A: cài bản vá, 0 đ

- Trước khi vá: nhánh feature/final-integration, cây sạch, HEAD = origin = 48fd7f0.
- sha256 của answer-logic.patch = 54c3d86359bee8770bb5f5534139dd569c0b0406b346465d360fb0e06786d36d (khớp). Bản vá đã được đọc trước khi áp. Nó sửa 15 tệp, đều nằm trong danh sách cho phép.
- `git apply --check` rồi `git apply`: không lỗi.
- `scripts/offline_validate.py pytest -q`: **1212 passed**, 0 lần gọi mạng.
- `scripts/run_offline_matrix.py --output artifacts/matrix-run9-20261223T202417+0700`: **22/22 job exit 0**, 0 lần gọi mạng.
- Commit **NEW = 7f0b12c** "fix(live): honest zero-budget plans, checked loss figures, fewer lost turns, model access check", đã push.
- Sau phần F: chạy pytest lại được 1212 passed. Commit 684f011 "docs: selected real answers to five different requests", đã push.

## 2. So hai mô hình theo từng yêu cầu

Quyền dùng Qwen: **CÓ** (HTTP 200, 21 token, 0,6 đ). Tiền là tiền chữ Groq của cuộc trò chuyện. Giây là tổng thời gian các lượt. Cột "Agent tham gia" là các agent có kết quả được nhận ở lượt cuối.

| Yêu cầu | Mô hình | Kết quả các lượt | Agent tham gia (lượt cuối) | Kiểm tra tự động | Số câu CÓ (phần D) | Giây | Tiền (đ) |
|---|---|---|---|---|---|---|---|
| 1 caption | gpt-oss | COMPLETE | Coordinator, Creative | 4/4 ĐẠT | 3 (2 không áp dụng) | 5,7 | 76 |
| 1 caption | Qwen | COMPLETE | Coordinator, Creative | 4/4 ĐẠT | 3 (2 không áp dụng) | 12,2 | 489 |
| 2 ngân sách 0 đ | gpt-oss | COMPLETE | Coordinator, Strategy, Risk & Cost | 6/6 ĐẠT | 3 | 23,7 | 257 |
| 2 ngân sách 0 đ | Qwen | WAITING, PARTIAL | Coordinator, Strategy, Risk & Cost | 5/6 (hỏi lại khi đã đủ số liệu) | 4 | 75,5 | 3.276 |
| 3 trà sữa 12→4 triệu | gpt-oss | WAITING, PARTIAL, COMPLETE | đủ 5 agent ở lượt 2; Coordinator, Strategy, Risk & Cost ở lượt 3 | 11/13 (hỏi lại ở tin 1; tin 2 không nhắc "trà sữa") | 2 | 136,1 | 1.664 |
| 3 trà sữa 12→4 triệu | Qwen | PARTIAL, WAITING, PARTIAL | Coordinator, Research ở lượt 1 (Strategy không chọn phương án nên Risk & Cost, Creative bị chặn); Coordinator, Strategy, Risk & Cost, Creative ở lượt 3 | 8/12 | 3 | 144,6 | 6.842 |
| 4 đánh giá KOL | gpt-oss | COMPLETE | Coordinator, Risk & Cost | 6/6 ĐẠT | 5 | 5,6 | 101 |
| 4 đánh giá KOL | Qwen | COMPLETE | Coordinator, Risk & Cost | 6/6 ĐẠT | 5 | 14,5 | 446 |
| 5 thiếu số liệu | gpt-oss | WAITING | Coordinator, Strategy, Risk & Cost | 4/4 ĐẠT | 4 (1 không áp dụng) | 15,9 | 181 |
| 5 thiếu số liệu | Qwen | PARTIAL | Coordinator (Strategy không chọn phương án nên Risk & Cost bị chặn) | 2/3 (không dừng lại hỏi) | 1 | 27,0 | 1.117 |

Tổng mỗi mô hình (năm yêu cầu):
- gpt-oss-120b: 27 request, 226.216 token, 6 lượt tìm. Tiền chữ 2.279 đ. Script ghi 3.789 đ, vì cộng 6 × 208 đ tìm kiếm và tính một request mất kết nối ở mức cao nhất.
- qwen3.8-27b: 25 request, 246.734 token, 3 lượt tìm. Tiền chữ 12.170 đ. Script ghi 12.795 đ.
- Đạt mọi kiểm tra: gpt-oss 4/5 yêu cầu, Qwen 2/5. Trường `agent_failed` của script: 0 yêu cầu ở cả hai.

Chấm phần D (mỗi ô có một trích dẫn ngắn; KAD = không áp dụng):

| Yêu cầu | Mô hình | (1) đúng yêu cầu | (2) hợp quán, giá | (3) giữ giới hạn | (4) rủi ro cụ thể | (5) phép tính |
|---|---|---|---|---|---|---|
| 1 | gpt-oss | CÓ "trà đào cam sả … dành riêng cho dân văn phòng Quận 1" | CÓ "Buổi trưa căng thẳng? Hãy ghé [Tên quán]" | CÓ, không giá, không kế hoạch | KAD | KAD |
| 1 | Qwen | CÓ "cứu tinh buổi chiều của dân văn phòng ở Quận 1" | CÓ "Đào ngọt – cam tươi – sả thơm" | CÓ, không giá, không kế hoạch | KAD | KAD |
| 2 | gpt-oss | CÓ "tăng số khách buổi sáng (7h‑9h) lên khoảng 40 người/ngày trong 3 tuần" | CÓ "mỗi ngày đăng 1 bài fanpage, kêu gọi khách chia sẻ hashtag" | KHÔNG "xem xét thêm nhân viên nếu cần"; "triển khai khuyến mãi hỗ trợ" | KHÔNG "Hiệu quả của chiến dịch miễn phí chưa được chứng minh" (không dùng số nào của tin nhắn) | CÓ "Tổng: 0 đ"; "40 khách mỗi ngày (hiện nay 25)" |
| 2 | Qwen | CÓ "tăng số khách buổi sáng từ khoảng 25 lên gần 60 … không tốn đồng marketing nào" | CÓ "Combo cà phê + bánh mì không phải combo 'chuẩn' ở Đà Lạt" | CÓ "Không giảm giá, không tặng … Không tăng ca, không thuê thêm người" | CÓ "sau 5 ngày nếu combo bán dưới 10% tổng khách, bỏ combo" | KHÔNG "mục tiêu tăng 60% số khách (từ 25 lên 40–60)" (25→60 là +140%) |
| 3 | gpt-oss | CÓ "tăng đơn mang đi buổi tối (18‑21h) trong 1 tháng" | KHÔNG "Tạo video TikTok/Instagram (20 video x 0 đ)" trong khi người làm là "freelancer quay video & thiết kế hình ảnh"; caption "nguyên liệu chỉ 15.000 đồng!" | CÓ "đáp ứng ngân sách 12 triệu và các ràng buộc không giảm giá, không quảng cáo Facebook" | KHÔNG "Nội dung không lan truyền đủ nhanh … Tăng tần suất đăng" | KHÔNG "Tổng chi đang vượt ngân sách." (8,4 triệu so với trần 12 triệu) |
| 3 | Qwen | CÓ "kéo đơn mang đi khung 18h–21h, không giảm giá, không chạy Facebook" | KHÔNG "Quảng cáo TikTok Ads 30 ngày (55.000đ/ngày …): chưa rõ" | CÓ "Không tặng món, không giảm giá" | CÓ "1.000 tem QR hết ~16 ngày … Đặt in thêm ở mốc 700 tem" | KHÔNG "420.000 đ/ngày cho TikTok Ads với ngân sách 4 triệu trong 30 ngày" (4 triệu / 30 ≈ 133.000 đ; lúc đó ngân sách còn là 12 triệu) |
| 4 | gpt-oss | CÓ "đang vượt ngân sách 5 triệu đồng lên 8 triệu đồng" | CÓ "50.000 đ - 18.000 đ = 32.000 đ" | CÓ, chỉ đánh giá: "Kết luận: không nên làm." | CÓ "Vượt ngân sách 3,000,000 VND. Cách giảm: Tìm KOL giá thấp hơn" | CÓ "250 ly trong 7 ngày, tức khoảng 36 ly mỗi ngày … 66 khách" |
| 4 | Qwen | CÓ "Phương án này vượt ngân sách 5 triệu đồng" | CÓ "chi phí KOL là 8 triệu đồng" | CÓ, chỉ đánh giá: "Kết luận: không nên làm." | CÓ "đặt ngưỡng cảnh báo sau ngày 3 nếu chưa đạt ~15 khách mới/ngày" | CÓ "khoảng 36 khách mỗi ngày … tăng hơn gấp đôi lượng khách hiện tại 30" |
| 5 | gpt-oss | CÓ "1. Giá vốn mỗi ly … 3. Hiện nay mỗi ngày quán có khoảng bao nhiêu khách?" | CÓ "In tờ rơi (1000 tờ x 1.500 đ)" | CÓ "chi phí dự tính <4.5 triệu" | KAD, câu trả lời chờ số liệu nên không có phần rủi ro | CÓ 1.500.000 + 2.000.000 + dự phòng 1.500.000 = 5.000.000 |
| 5 | Qwen | KHÔNG "Kết hợp 3 phương án marketing (tự chọn 1)", không hỏi số liệu, không chọn | KHÔNG "dẫn 3 người bạn được miễn phí 1 ly" nhưng chỉ tính "giá in, không phải giá bán" | CÓ "Tổng chi: 4.400.000đ, còn 600.000đ" | KHÔNG "Chưa làm được: đánh giá rủi ro và chi phí" | KHÔNG "Dự phòng chưa phân bổ: 5.000.000 đ" bên cạnh "Tổng chi: 4.000.000đ" |

Tổng CÓ: **gpt-oss 17, Qwen 16**.

Áp dụng quy tắc:
- Bước 1, agent lỗi: theo trường `agent_failed` thì 0 và 0, nên sang bước 2. Nếu tính cả agent không xong việc (Qwen yêu cầu 3 và 5) thì Qwen thua ngay ở bước 1.
- Bước 2: gpt-oss có nhiều CÓ hơn, 17 so với 16.
- Hai cách đọc cùng ra **openai/gpt-oss-120b**.

**Chạy lại (phần E, chỉ gpt-oss, `--only 2 3`)**. Yêu cầu 2 có KHÔNG ở câu (3). Yêu cầu 3 không đạt kiểm tra tự động và có KHÔNG ở câu (5).

| Yêu cầu | Lần | Kết quả | Kiểm tra tự động | CÓ | KHÔNG ở (1)(3)(5) | Giây | Tiền (đ) |
|---|---|---|---|---|---|---|---|
| 2 | đầu | COMPLETE | 6/6 | 3 | có, câu (3) | 23,7 | 257 |
| 2 | lại | COMPLETE | 6/6 | 3: (1) "tăng số khách buổi sáng từ 7h‑9h trong 3 tuần", (3) "thực hiện được với ngân sách 0 đồng", (5) "Tổng: 0 đ". KHÔNG ở (2) "Bài đăng Facebook/Instagram (1 bài x 0 đ)" so với "đăng bài … mỗi ngày", và (4) "Quá tải nhân viên nếu lượng khách tăng nhanh" (không dùng số) | không | 15,9 | 215 |
| 3 | đầu | WAITING, PARTIAL, COMPLETE | 11/13 | 2 | có, câu (5) | 136,1 | 1.664 |
| 3 | lại | WAITING, PARTIAL, COMPLETE | 12/13: hỏi lại "Giá vốn mỗi ly hiện nay là bao nhiêu? Giá bán mỗi ly hiện nay là bao nhiêu?" dù tin nhắn đã ghi | 3: (1) CÓ, (3) CÓ "không giảm giá và không dùng quảng cáo Facebook", (5) CÓ "4.000.000 đ cần bán thêm khoảng 134 ly". KHÔNG ở (2): caption ghi "Giá vốn mỗi ly 15.000 đồng … Ngân sách chiến dịch tối đa 12 triệu đồng". KHÔNG ở (4): rủi ro chung chung | không | 113,9 | 1.838 |

Lệnh chạy lại: 19 request, 6 lượt tìm, script ghi 3.302 đ (tiền chữ 2.053 đ).

## 2b. Từng lỗi của lần 8

| Lỗi | gpt-oss-120b | qwen3.8-27b |
|---|---|---|
| (a) kế hoạch 0 đồng có giảm giá, quà tặng | **ĐÃ HẾT trong kế hoạch, CÒN trong điều kiện.** Khoản chi chỉ gồm việc tự làm 0 đ, kiểm tra tự động ĐẠT ở cả hai lần. Nhưng điều kiện của Risk lần đầu vẫn ghi "lập kế hoạch dự phòng (ví dụ khuyến mãi nhỏ) nếu cần". Lần chạy lại không còn câu này. | **ĐÃ HẾT.** "Không giảm giá, không tặng, không voucher." |
| (b) hỏi lại khi đã đủ số liệu | **CÒN** ở yêu cầu 3, cả hai lần. Lần đầu hỏi "chi phí cụ thể cho Instagram/TikTok/Zalo OA ở Cần Thơ". Lần chạy lại hỏi "Giá vốn mỗi ly hiện nay là bao nhiêu?" dù tin nhắn đã ghi 15.000 đồng. ĐÃ HẾT ở yêu cầu 2 và 4. | **CÒN** ở yêu cầu 2: "giá bán và giá vốn mỗi ổ bánh mì". Và ở yêu cầu 3 tin 2: "chi phí in tờ rơi A5, standee A1, tem". |
| (c) request Coordinator đầu tiên bị từ chối | **1/7 lượt** lần đầu (yêu cầu 2, semantic_validation, sửa được ở lần repair). Lần chạy lại 0/4. | **0/8 lượt** |
| (d) số lãi, lỗ, hòa vốn sai trong phần rủi ro | **ĐÃ HẾT** ở yêu cầu 4: "Phương án tốn 8.000.000 đ, vượt ngân sách 5.000.000 đ là 3.000.000 đ … 250 ly trong 7 ngày". Câu bị xóa số để lại câu cụt: "Để bù chi phí cần tăng đủ khách nhưng hiện chỉ 30". | **ĐÃ HẾT** ở yêu cầu 4: "khoảng 36 khách mỗi ngày trong 7 ngày". Các phép tính khác vẫn sai (xem phần D câu 5). |
| (e) câu hỏi hoặc dòng "chưa có dữ liệu cấu trúc" | **ĐÃ HẾT.** Không lượt nào có chữ "cấu trúc". | **CÒN dạng khác:** "Còn khoản chi chưa rõ số tiền: Phương án ngân sách chưa có chi phí được cấu trúc." (yêu cầu 3 lượt 1, yêu cầu 5) |
| (f) caption hiện hai lần | **ĐÃ HẾT.** Caption hiện 1 lần ở mọi lượt có Creative. | **ĐÃ HẾT** (1 lần). Thêm một câu thừa: "Caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1 đã hoàn thành." |

## 3. Có phải chỉ là một khuôn chia tỉ lệ không

Trả lời thẳng: **không phải một khuôn chia tỉ lệ.** Khoản mục khác nhau theo từng yêu cầu. Khi đổi 12 triệu thành 4 triệu, mô hình không nhân lại cùng tỉ lệ. Nhưng gpt-oss có một khuôn khác: khi ngân sách giảm, nó đưa các khoản trả tiền về 0 đ ("tự làm") thay vì phân bổ lại, và để dư phần lớn ngân sách.

Các kế hoạch khác nhau:

| Yêu cầu, mô hình | Khoản chi (tỉ lệ) | Tổng / trần |
|---|---|---|
| 2, gpt-oss lần đầu | Đăng bài fanpage 0 đ; Kêu gọi khách giới thiệu bạn 0 đ; Tạo hashtag 0 đ | 0 / 0 |
| 2, gpt-oss lần lại | Bảng hiệu trong quán 0 đ; Bài đăng Facebook/Instagram 0 đ; Phiếu khảo sát nhanh 0 đ | 0 / 0 |
| 2, Qwen | 6 việc vận hành 0 đ: món "chỉ có sáng", bài 6h15, pre-prep 6h00–6h50, nhắn 3 khách quen, bảng combo, chia 2 vai | 0 / 0 |
| 5, gpt-oss | In tờ rơi 1.500.000 (43%); Quảng cáo Facebook 2.000.000 (57%); Trao đổi flyer 0 | 3.500.000 / 5.000.000 |

Trước và sau khi đổi 12 triệu thành 4 triệu (yêu cầu 3):

| Mô hình, lần | Ngân sách 12 triệu | Ngân sách 4 triệu |
|---|---|---|
| gpt-oss lần đầu | Video TikTok/IG 20 × 150.000 = 3.000.000 (36%); Freelancer thiết kế 30 × 80.000 = 2.400.000 (29%); Radio FM 2 × 1.500.000 = 3.000.000 (36%). Tổng 8.400.000 | Video 20 × 0 đ = 0; Thiết kế 30 × 0 đ = 0; Radio 2 × 1.500.000 = 3.000.000 (100%). Tổng 3.000.000 |
| gpt-oss lần lại | Video 2 × 1.000.000 = 2.000.000 (50%); Quảng cáo TikTok 5 × 200.000 = 1.000.000 (25%); Tờ rơi 2000 × 500 = 1.000.000 (25%). Tổng 4.000.000, dư 8.000.000 | Tờ rơi 1.000.000 (100%); Video 1 × 0 đ; Instagram/Zalo 30 bài × 0 đ. Tổng 1.000.000, dư 3.000.000 |
| Qwen | Không có dòng chi (Strategy không chọn phương án), "Dự phòng chưa phân bổ: 12.000.000 đ" | Lượt 2: Zalo OA 750.000; TikTok Ads 1.200.000; Tờ rơi 500.000; 2 standee 900.000 (tổng 3.350.000). Lượt 3: TikTok Ads "chưa rõ"; Tem QR 500.000 (40%); Zalo OA 750.000 (60%) |

## 4. Câu trả lời nguyên văn

Bốn ví dụ được chọn (gpt-oss-120b), rồi câu trả lời kém nhất: Qwen yêu cầu 5, chỉ 1 câu CÓ.

### Ví dụ 1. Yêu cầu 1, chỉ viết caption (gpt-oss-120b, lần đầu, lượt 1)

Người dùng: Viết một caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1. Không nhắc giá, không cần kế hoạch.

````text
Bài viết đề xuất:
🌞 Buổi trưa căng thẳng? Hãy ghé [Tên quán] và thưởng thức trà đào cam sả mát lành, thả hồn vào hương vị tươi mới – dành riêng cho dân văn phòng Quận 1! 🌿
````

### Ví dụ 2. Yêu cầu 2, ngân sách 0 đồng (gpt-oss-120b, lần chạy lại, lượt 1)

Người dùng: Quán cà phê của tôi ở Đà Lạt muốn tăng khách buổi sáng từ 7h đến 9h trong 3 tuần. Ngân sách marketing 0 đồng, chỉ có tôi và một nhân viên. Giá vốn mỗi ly 10.000 đồng, giá bán 28.000 đồng, hiện có khoảng 25 khách mỗi buổi sáng, phục vụ tối đa 60 khách. Hãy lập kế hoạch và đánh giá rủi ro.

````text
Kế hoạch đề xuất:
Tận dụng kênh truyền thông tự nhiên và vật dụng trong quán để thu hút khách buổi sáng

Mục tiêu: tăng số khách buổi sáng từ 7h‑9h trong 3 tuần. Đề xuất thực hiện ba hoạt động tự làm: (1) treo bảng hiệu trong quán, (2) đăng bài giới thiệu món sáng trên Facebook/Instagram mỗi ngày, (3) thu thập phản hồi nhanh từ khách qua phiếu. Tuần 1: chuẩn bị bảng hiệu và lên kế hoạch đăng bài; tuần 2: duy trì đăng bài, thu thập phiếu; tuần 3: tổng hợp phản hồi và điều chỉnh. Người thực hiện: bạn và nhân viên. Mỗi ngày ghi lại số khách vào sổ và so sánh với mục tiêu.

Phép tính của hệ thống:
- Kế hoạch không chi tiền mặt nên không có khoản nào phải bù; cái giá là thời gian của quán.
Các khoản chi:
- Bảng hiệu trong quán - mục đích: thu hút khách buổi sáng (1 bảng x 0 đ): 0 đ (ước tính)
- Bài đăng Facebook/Instagram - mục đích: chia sẻ hình ảnh món sáng (1 bài x 0 đ): 0 đ (ước tính)
- Phiếu khảo sát nhanh - mục đích: thu thập phản hồi về món sáng (0 đ x 21 ngày): 0 đ (ước tính)
Tổng: 0 đ
Rủi ro:
- Mức thấp: Quá tải nhân viên nếu lượng khách tăng đột biến. Cách giảm: Phân công công việc hợp lý, nghỉ ngơi hợp lý
Giả định: Giá vốn và giá bán mỗi ly đã được cung cấp

Đánh giá rủi ro và chi phí:
Kế hoạch tổng thể có thể thực hiện được với ngân sách 0 đồng, nhưng rủi ro lớn nhất là khả năng quá tải nhân viên nếu số khách tăng nhanh. Hãy xác định mức tăng khách mục tiêu hàng ngày và tính toán thời gian làm việc của 2 nhân viên để tránh giảm chất lượng dịch vụ. Ngoài ra, cần thu thập dữ liệu thử nghiệm trong tuần đầu để kiểm chứng hiệu quả của việc treo bảng và đăng bài.
Rủi ro:
- Mức cao: Quá tải nhân viên nếu lượng khách tăng nhanh vượt khả năng phục vụ. Cách giảm: Phân chia công việc hợp lý, giới hạn số khách tối đa mỗi ngày, và sẵn sàng tạm dừng các hoạt động marketing nếu cần
Kết luận: chấp nhận được nếu giữ đúng các điều kiện.

Điều kiện để chấp nhận phương án:
- Xác định mức tăng khách mục tiêu hàng ngày và lập kế hoạch phân chia công việc, cân nhắc giới hạn tối đa khoảng 40 khách để tránh quá tải
- Ước tính chi phí thời gian làm việc của 2 nhân viên (ví dụ 20.000 VND/giờ) và đưa vào dự toán
- Thực hiện thử nghiệm trong tuần đầu để đo lường mức tăng thực tế và điều chỉnh kế hoạch
- Phân chia công việc hợp lý, giới hạn số khách tối đa mỗi ngày, và sẵn sàng tạm dừng các hoạt động marketing nếu cần

Cần đo trong lúc chạy thử, vì chưa ai biết trước:
- Mức mục tiêu khách hàng mỗi buổi sáng chưa xác định
````

### Ví dụ 3. Yêu cầu 4, đánh giá thuê KOL (gpt-oss-120b, lần đầu, lượt 1)

Người dùng: Ngân sách marketing của tôi tối đa 5 triệu đồng. Tôi định thuê một KOL giá 8 triệu đồng để quảng bá cà phê trứng trong 1 tuần. Giá vốn mỗi ly 18.000 đồng, giá bán 50.000 đồng, hiện có khoảng 30 khách mỗi ngày. Chỉ đánh giá rủi ro và chi phí của phương án này.

````text
Đánh giá rủi ro và chi phí:
Kế hoạch hiện đang vượt ngân sách 5 triệu đồng lên 8 triệu đồng, gây rủi ro tài chính cao. Để bù chi phí cần tăng đủ khách nhưng hiện chỉ 30, nên khả năng vận hành thấp. Bạn nên xem lại chi phí KOL và tính toán cách tăng lượng khách trước khi tiến hành.

Phép tính của hệ thống:
- Phương án tốn 8.000.000 đ, vượt ngân sách 5.000.000 đ là 3.000.000 đ.
- Lãi gộp mỗi ly bán đúng giá: 50.000 đ - 18.000 đ = 32.000 đ.
- Để bù khoản chi 8.000.000 đ cần bán thêm khoảng 250 ly trong 7 ngày, tức khoảng 36 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Muốn vậy cần khoảng 66 khách mỗi ngày, hiện nay 30.
Rủi ro:
- Mức cao: Vượt ngân sách 3,000,000 VND. Cách giảm: Tìm KOL giá thấp hơn hoặc giảm chi phí khác
- Mức cao: Không đạt doanh thu cần thiết để bù chi phí. Cách giảm: Tăng số lượng khách qua chương trình khuyến mãi, mở rộng giờ phục vụ
Kết luận: không nên làm.
````

### Ví dụ 4. Yêu cầu 5, thiếu số liệu (gpt-oss-120b, lần đầu, lượt 1)

Người dùng: Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi.

````text
Để kế hoạch đáng tin cậy, đội ngũ cần bạn cho biết thêm:
1. Giá vốn mỗi ly (nguyên liệu, ly, ống hút) hiện nay khoảng bao nhiêu?
2. Giá bán mỗi ly hiện nay là bao nhiêu?
3. Hiện nay mỗi ngày quán có khoảng bao nhiêu khách?

Bản nháp kế hoạch (chưa được duyệt):
In tờ rơi, chạy quảng cáo Facebook và hợp tác trao đổi flyer với các quán gần

Kế hoạch marketing: In tờ rơi, quảng cáo Facebook và hợp tác với quán gần. Giới hạn ngân sách 5.000.000 đ, chi phí dự tính <4.5 triệu. Tuần 1: thiết kế và in 1.000 tờ rơi (đánh giá kết quả bằng số tờ phát được). Tuần 2‑3: chạy chiến dịch Facebook 10 ngày (đếm lượt tương tác, click và số khách đến). Tuần 4: trao đổi flyer với quán gần (đánh giá qua số lượt khách mới). Người thực hiện: chủ quán + nhân viên thiết kế (nếu có). Đếm kết quả mỗi ngày: số tờ rơi phát, lượt tương tác Facebook, số khách mới vào quán.
- In tờ rơi - mục đích: quảng bá tới khách hàng gần (1000 tờ x 1.500 đ): 1.500.000 đ (ước tính)
- Quảng cáo Facebook - mục đích: tiếp cận khách hàng tiềm năng (1 chiến dịch x 2.000.000 đ): 2.000.000 đ (ước tính)
- Hợp tác trao đổi flyer với quán gần - mục đích: mở rộng kênh tiếp cận (1 đợt x 0 đ): 0 đ (ước tính)
- Dự phòng chưa phân bổ: 1.500.000 đ

Nếu chưa có số liệu, hãy trả lời "không có số liệu" để đội ngũ tiếp tục với giả định.
````

### Kém nhất. Yêu cầu 5, thiếu số liệu (qwen3.8-27b, lượt 1, PARTIAL, 1 câu CÓ)

Người dùng: Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi.

````text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Chưa làm được: đánh giá rủi ro và chi phí. Bạn có thể gửi lại yêu cầu để đội ngũ thử lại.
Mới xong một phần: kế hoạch.
Còn khoản chi chưa rõ số tiền: Phương án ngân sách chưa có chi phí được cấu trúc.
Chưa xác minh Tên quán và vị trí (quận/huyện, thành phố): Xác định kênh truyền thông phù hợp và thông điệp địa phương hóa
Chưa xác minh Đối tượng khách hàng mục tiêu: Điều chỉnh kênh, thông điệp và thời điểm triển khai

Kế hoạch đề xuất:
Ý tưởng chính: Kết hợp 3 phương án marketing (tự chọn 1) trong 4 tuần, dùng 5 triệu đồng để kéo khách mới và giữ khách cũ cho quán cà phê của bạn.

PHƯƠNG ÁN 1 – Quét khu vực (ưu tiên khi chưa rõ tệp khách): Tuần 1: in 2.000 tờ rơi nhỏ chứa mã QR dẫn đến menu + ưu đãi cho 2 người, phát tại khu vực quanh quán (siêu thị mini, chốt xe, trường học); đồng thời dán băng rôn khổ 3m trên mặt tiền quán để người qua đường thấy ngay. Tuần 2–3: chạy quảng cáo Facebook nhắm bán kính 2 km quanh quán, ngân sách 150.000đ/ngày × 10 ngày, nội dung là ảnh món cà phê + vị trí + ưu đãi. Tổng chi: 4.400.000đ, còn 600.000đ để in thêm 100voucher tặng khách quen giới thiệu bạn bè. Mỗi tối chủ quán xem số lượt bấm '到这' và đếm khách mới bằng cách hỏi 'bạn biết quán từ đâu?'.

PHƯƠNG ÁN 2 – Giữ chân khách cũ: Tuần 1: in 1.500 thẻ tích điểm (10 ô, tích đủ 1 tặng 1 ly), giao cho nhân viên đặt trên bàn. Tuần 2: tổ chức 1 tối 'Cà phê – Gameshow nhỏ' trong quán (chủ quán đứng MC, không cần thuê MC), tặng 2 ly cho 3 đội thắng, mời bạn bè đăng story. Tuần 3–4: tiếp tục phát thẻ và đăng 3 bài/tuần trên fanpage kể chuyện khách quen. Tổng chi: 4.950.000đ, còn 50.000đ dự phòng in thêm thẻ nếu hết. Mỗi cuối tuần đếm số thẻ đã tích ≥5 ô để biết ai đang quay lại.

PHƯƠNG ÁN 3 – Hợp tác văn phòng/lớp học gần: Tuần 1: in 1.000 voucher trị giá 1 ly cà phê (giá in, không phải giá bán), đi phát tay tại 5–10 văn phòng/centre đào tạo bán kính 1 km, hẹn họ dẫn 3 người bạn được miễn phí 1 ly. Tuần 2–3: chạy quảng cáo Facebook 120.000đ/ngày × 12 ngày, nhắm nhân viên văn phòng 22–40 tuổi trong bán kính 3 km, nội dung 'Đi cà phê cùng đồng nghiệp – 1 người miễn phí'. Tuần 4: tổng kết, gửi tin nhắn cảm ơn cho các văn phòng đã hợp tác. Tổng chi: 4.000.000đ, còn 1.000.000đ để in thêm voucher hoặc mở rộng quảng cáo nếu tuần đầu hiệu quả tốt. Mỗi ngày ghi số voucher được sử dụng và hỏi khách 'bạn nhận voucher ở đâu?'.

LƯU Ý CHUNG: Chọn 1 phương án để tập trung ngân sách, không chia nhỏ cho cả 3. Trước ngày triển khai, chủ quán cần xác nhận: (1) tên quán + quận/huyện + thành phố, (2) khung giờ đông khách nhất, (3) món cà phê bán chạy nhất để in lên tờ rơi/băng rôn. Các số liệu về giá in và quảng cáo là ước tính phổ thông; khi đặt in hoặc chạy quảng cáo, đối chiếu giá thực và điều chỉnh số lượng cho khớp 5 triệu. Mọi chi phí quảng cáo đều đặt lịch chạy TRƯỚC hoặc TRONG khung giờ khách hay ghé, không chạy sau giờ đóng cửa.
Dự phòng chưa phân bổ: 5.000.000 đ
Rủi ro:
- Mức cao: Thiếu tên quán và địa chỉ cụ thể nên mọi chi tiết in ấn (tờ rơi, băng rôn, voucher, thẻ) và nội dung quảng cáo đều dùng placeholder; nếu triển khai ngay mà chưa bổ sung sẽ phải in lại, làm mất thời gian và phần nào ngân sách. Cách giảm: Yêu cầu chủ quán cung cấp tên quán + đường/phố + quận/huyện + thành phố trước ngày đặt in; nếu chưa có logo, dùng font chữ đơn giản nhất thời thay vì thuê thiết kế (kinh phí 0đ) để không vượt ngân sách.
- Mức cao: Đối tượng khách hàng mục tiêu chưa xác định (sinh viên, văn phòng, gia đình) khiến kênh ưu tiên và khung giờ quảng cáo mang tính tổng quát; nếu sai tệp, chi phí quảng cáo có thể 'chảy' vào người không phải khách tiềm năng. Cách giảm: Trước khi chạy quảng cáo, chủ quán quan sát 3–5 ngày: ghi lại độ tuổi, số lượng, giờ ghé chủ yếu của khách hiện tại; điều chỉnh vùng nhắm và nội dung quảng cáo theo số liệu thực tế trước khi bắt đầu chạy.
- Mức trung bình: Chi phí in ấn (tờ rơi, voucher, thẻ PVC) là ước tính theo giá thị trường phổ thông; giá thực từ nhà in tại khu vực có thể chênh 20–30%. Nếu giá thực cao hơn, cần giảm số lượng hoặc cắt bớt 1 dòng chi để giữ tổng trong 5 triệu. Cách giảm: Trước khi đặt in, gọi 2–3 tiệm in gần quán để lấy báo giá 2 mặt 1 tờ rơi / 1 voucher / 1 thẻ PVC; so sánh và chọn nhà in có giá gần mức ước tính nhất; điều chỉnh số lượng hướng xuống (không hướng lên) để tổng không vượt 5 triệu.
- Mức trung bình: Chi phí quảng cáo Facebook 120.000–150.000đ/ngày là mức tối thiểu; nếu khu vực có CPM cao (nhiều quảng cáo cạnh tranh), số lượt tiếp cận thực tế có thể thấp hơn dự kiến, làm giảm hiệu quả kéo khách mới trong cùng ngân sách. Cách giảm: Chạy thử 2 ngày đầu với ngân sách 120.000đ/ngày, theo dõi CPM và CTR trong Ads Manager; nếu CPM > 20.000đ, thu hẹp bán kính từ 3 km về 1,5 km hoặc chuyển sang chạy Instagram (CMR thường thấp hơn ở khu vực có ít hoạt động thương mại).
- Mức thấp: Các phương án không có cơ chế đo lường tự động (không có phần mềm POS, không có link tracking riêng); việc ghi sổ tay mỗi tối phụ thuộc tính kỷ luật của nhân viên, dễ bị quên hoặc ghi sai. Cách giảm: Dùng 1 sổ nhỏ hoặc nhóm Zalo nội bộ: mỗi nhân viên gửi 1 tin nhắn ngắn 20h mỗi ngày ('Hôm nay X khách mới, Y voucher được dùng, Z thẻ tích đủ'); chủ quán tổng hợp vào cuối tuần; không cần đầu tư phần mềm.
Giả định: Chi phí in ấn (tờ rơi, thẻ tích điểm, voucher) ước tính theo giá thị trường phổ thông; giá thực tế có thể chênh ±20% tuỳ nhà in.; Ngân sách quảng cáo Facebook được chia đều theo ngày chạy; chi phí thực tế dao động theo vùng nhắm và mức độ cạnh tranh quảng cáo tại thời điểm đó.; Quán có khả năng phục vụ ≥50 khách/ngày vào khung giờ cao điểm; số lượng khách mục tiêu được đặt trong giới hạn này.; Sản phẩm chủ lực của quán là cà phê truyền thống (phin, sữa); nếu có món đặc trưng khác, cần thay mẫu minigame/sự kiện cho phù hợp.; Quán có ít nhất 1 nhân viên có thể hỗ trợ vận hành chương trình và đăng bài mạng xã hội.
````

## 5. Ước tính trước so với đo thật

Ước tính làm trước (chép nguyên):
- Access check: about 1 đ.
- gpt-oss-120b, five requests: about 3000 to 5000 đ. Run 8 measured 3740 đ.
- Qwen, five requests: about 9000 to 20000 đ. Not measured yet: computed from the same tokens at Qwen's price, with more output for reasoning.
- Repeats in part E: 0 to 12000 đ. Whole session about 3000 to 8000 đ without Qwen, 12000 to 37000 đ with Qwen. Hard cap 45000 đ.
- Groq charges are real. Tavily searches are 0 đ within the 1000 free credits per month.

| Mục | Ước tính | Đo (script) | Trong đó tiền chữ Groq |
|---|---|---|---|
| Access check Qwen | khoảng 1 đ | 0,6 đ | 0,6 đ |
| gpt-oss, năm yêu cầu | 3.000–5.000 đ | 3.789 đ | 2.279 đ |
| Qwen, năm yêu cầu | 9.000–20.000 đ | 12.795 đ | 12.170 đ |
| Chạy lại phần E | 0–12.000 đ | 3.302 đ | 2.053 đ |
| Cả phiên (có Qwen) | 12.000–37.000 đ | **19.888 đ** (sổ chi phí) | khoảng 16.503 đ |

Số đo nằm trong khoảng ước tính ở mọi dòng. 15 lượt tìm Tavily được script tính 208 đ mỗi lượt (3.120 đ), nhưng thực tế là 0 đ vì còn trong gói miễn phí.

Tiền một lượt đủ 5 agent:
- gpt-oss-120b: yêu cầu 3 lượt 2 tốn **873 đ** lần đầu (chưa tính 1 request mất kết nối, không rõ Groq có tính tiền request đó không) và **894 đ** lần chạy lại. Thêm 3 lượt tìm.
- qwen3.8-27b: **không có lượt nào đủ 5 agent.** Lượt gần nhất là yêu cầu 3 lượt 3 (4 agent, không có Research), tốn 2.474 đ. Research ở lượt 1 tốn 902 đ (300 + 602). Cộng hai phần đo thật được khoảng 3.376 đ, đây là con số cộng lại, không phải một lượt đo trọn.

Minh nhớ mở trang Usage của Groq (console.groq.com, mục Usage), xem ngày 23/12/2026 và đối chiếu với khoảng 16.500 đ tiền chữ (khoảng 0,63 USD): gpt-oss-120b khoảng 4.332 đ, qwen3.8-27b khoảng 12.171 đ.

## 6. Lỗi còn lại (chỉ ghi, không sửa)

1. **Hỏi lại số liệu đã có.** Lần chạy lại yêu cầu 3 hỏi giá vốn và giá bán dù tin nhắn đã ghi. Lần đầu hỏi chi phí kênh. Qwen hỏi giá bánh mì và giá in.
2. **Câu hỏi ghép sai ngữ pháp:** "Bạn có thông tin về chưa xác minh Mục tiêu tăng số đơn cụ thể (số lượng hoặc % tăng): … không?" (gpt-oss yêu cầu 3 lượt 1; Qwen yêu cầu 3 lượt 2).
3. **Khoản chi bị đếm hai lần.** Creative chép lại khoản chi của Strategy với tên khác ("Thiết kế hình ảnh cho bài đăng" so với "Thuê freelancer thiết kế hình ảnh"). Phần tính tài chính cộng cả hai: known_total_vnd = 16.800.000 cho kế hoạch 8.400.000, nên câu trả lời ghi sai "Tổng chi đang vượt ngân sách" và lượt thành PARTIAL. Lần chạy lại cũng thấy 8.000.000 cho kế hoạch 4.000.000 (vẫn trong trần).
4. **Caption để lộ số nội bộ.** "chỉ 45.000 đồng, nguyên liệu chỉ 15.000 đồng!" (lần đầu). Lần chạy lại còn rõ hơn: "Giá vốn mỗi ly 15.000 đồng, giá bán 45.000 đồng. Ngân sách chiến dịch tối đa 12 triệu đồng." Kèm câu tiếng Anh thừa "Draft prepared according to constraints and user facts."
5. **Giảm ngân sách bằng cách đưa khoản trả tiền về 0 đ.** Ví dụ "Tạo video TikTok/Instagram (20 video x 0 đ)", trong khi người thực hiện vẫn là "freelancer quay video & thiết kế hình ảnh". Kế hoạch để dư phần lớn ngân sách (dư 8 triệu trên 12 triệu).
6. **Rủi ro của gpt-oss chung chung,** không dùng số của tin nhắn ở yêu cầu 2 và 3. Điều kiện bị lặp lại nguyên văn từ cách giảm rủi ro.
7. **Qwen:** Strategy trả nhiều phương án mà không chọn, nên bị hạ xuống PARTIAL và Risk & Cost bị chặn (yêu cầu 3 lượt 1, yêu cầu 5). Yêu cầu 5 không dừng lại hỏi. Văn bản lẫn chữ Trung, Ả Rập và tiếng Anh ("开工", "全城", "转化", "到这", "حتى", "fewer posts"). Mục tiêu đặt bằng sức phục vụ: "Mục tiêu: 60 khách mỗi ngày (hiện nay 25)".
8. **Kiểm tra tự động của script:** "không chi vào thứ người dùng cấm" báo KHÔNG ĐẠT khi kế hoạch không có dòng chi nào (`bool(lines) and not banned`). Đó là trường hợp Qwen yêu cầu 3 tin 1: không phải chi vào thứ bị cấm. Cột `agent_failed` không ghi trường hợp agent "valid" nhưng không xong việc.

## 7. Lệnh mở app để demo (mô hình đã chọn: gpt-oss-120b)

```
CAFECREW_ENV_FILE=../cs311_baseline/.env scripts/run_live.sh
```

## 8. Đường dẫn và kết quả quét key

- Báo cáo này: artifacts/queries-repeat-20261223T203550+0700/REPORT.md
- Kết quả: artifacts/queries-gptoss-20261223T202518+0700/, artifacts/access-qwen-20261223T202836+0700/, artifacts/queries-qwen-20261223T202847+0700/, artifacts/queries-repeat-20261223T203550+0700/ (mỗi thư mục có REPORT_DATA.md, results.json và trace)
- Matrix: artifacts/matrix-run9-20261223T202417+0700/validation.json
- Sổ chi phí: artifacts/ledger-run9.json (19.888 / 45.000 đ)
- Ví dụ đã commit: docs/final-integration/evidence-final/live-queries/ (README.md và 4 trace), commit 684f011
- Quét giá trị key thật (đọc bằng `load_env` của script, chỉ in kết quả) và email của người dùng, trên thư mục ví dụ và cả 4 thư mục kết quả: **CLEAN**, email không có, 0 chuỗi có dạng key của Groq hay Tavily.
- Quay lại bản cũ nếu cần: `git revert --no-edit 7f0b12c` rồi `git push`.
