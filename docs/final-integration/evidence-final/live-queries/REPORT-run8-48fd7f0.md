# CS311 CaféCrew — Lần 8 (23/12/2026): chọn mô hình và ví dụ cho báo cáo

Nhánh feature/final-integration · commit NEW = 48fd7f0 · sổ chi phí artifacts/ledger-run8.json: **7692/45000 đ**

> **Phiên đã DỪNG trước phần F.** Lần chạy lại (phần E) gặp 4 request lỗi mạng (`network`). Quy tắc ghi "429, quota, key hoặc network problem: STOP and report", nên tôi chưa chép ví dụ vào docs/, chưa viết README và chưa commit hay push bằng chứng. Phần F chỉ còn việc tại máy (0 đ). Mục 4 ghi sẵn các ví dụ sẽ được chọn nếu Minh cho làm tiếp.

## 0. Kết luận

Live chỉ trả lời đúng theo từng yêu cầu khi lượt chạy không bị agent lỗi. Đúng là caption (1), đánh giá KOL ở lần chạy lại (4) và việc dừng lại hỏi số liệu khi thiếu (5). Yêu cầu ngân sách 0 đồng (2) thì hỏng: kế hoạch có giảm giá được tính 0 đ, lượt sau mất trắng, lần chạy lại thì lỗi mạng. Yêu cầu trà sữa (3) ra kế hoạch đúng chi tiết nhưng không lần nào đủ kiểm tra tự động. Chọn **openai/gpt-oss-120b**, vì Groq trả **HTTP 403** cho qwen/qwen3.8-27b ngay request đầu tiên, trong khi cùng key đó vừa chạy 40 request gpt-oss bình thường. Theo phần C, coi Qwen là mô hình không dùng được với key này.

## 1. Phần A

- git fetch: HEAD = origin = e3ab3ff, cây sạch. sha256 file vá khớp (3336c92f…cb3d). 17 file, tất cả nằm trong danh sách được phép. Đã đọc toàn bộ file vá trước khi áp dụng.
- `git apply --check` rồi `git apply`: thành công.
- `scripts/offline_validate.py pytest -q`: **1192 passed**, 4 subtests passed, external_network_attempts 0.
- `scripts/run_offline_matrix.py --output /tmp/claude-1000/s/435599573323/scratchpad/matrix-20261223T195412+0700`: **22/22 job exit 0** (PASS), external network attempts 0.
- Commit `48fd7f0` "feat(demo): scroll to the answer, honest Mock review, recorded Live turns, model choice and query check". Đã push lên origin/feature/final-integration.

## 2. So hai mô hình theo từng yêu cầu

Năm yêu cầu: (1) chỉ viết caption · (2) ngân sách 0 đồng · (3) trà sữa mang đi, đổi ngân sách 12 → 4 triệu · (4) đánh giá phương án KOL có sẵn · (5) thiếu số liệu.

Giá niêm yết cho 1M token: gpt-oss-120b 0,33 USD vào / 0,71 USD ra; qwen3.8-27b 0,80 / 4,00. Tavily 208 đ/lượt tìm, tỉ giá 26000 đ/USD.

**openai/gpt-oss-120b** (artifacts/queries-gptoss-20261223T195523+0700, chạy một lần)

| Yêu cầu | Kết quả các lượt | Agent tham gia | Agent lỗi | Kiểm tự động | Số CÓ (phần D) | Giây | Tiền (đ)* |
|---|---|---|---|---|---|---|---|
| 1 | COMPLETE | Coordinator, Creative | không | 4/4 | 3 | 16,7 | 146 |
| 2 | WAITING → PARTIAL | Coordinator, Strategy, Risk & Cost | system (lượt 2) | 0/3 | 1 | 32,8 | 373 |
| 3 | WAITING → PARTIAL → PARTIAL | đủ 5 (Research chỉ ở lượt 1) | creative (lượt 3) | 8/11, dừng vì trần request của bài kiểm | 4 | 122,2 | 2096 |
| 4 | WAITING → PARTIAL | Coordinator, Risk & Cost | risk_cost (lượt 2) | 1/3 | 1 | 22,6 | 309 |
| 5 | WAITING | Coordinator, Strategy, Risk & Cost | không | 4/4 | 3 | 15,1 | 194 |

Tổng gpt-oss: 40 request, 277356 token, 3 lượt tìm, **3740 đ** (results.json: 3739,6 đ). Tổng số CÓ = **12**.

**qwen/qwen3.8-27b** (artifacts/queries-qwen-20261223T195905+0700)

| Yêu cầu | Kết quả | Agent tham gia | Lỗi | Kiểm tự động | Số CÓ | Giây | Tiền (đ) |
|---|---|---|---|---|---|---|---|
| 1 | PARTIAL: request Coordinator đầu tiên nhận HTTP 403 (category authentication) | không có | system | 2/4 | 0 | 0,6 | 0 theo token; sổ ghi 630 (mức trần, vì không biết có bị tính tiền không) |
| 2–5 | không chạy: script tự dừng vì "authentication" | — | — | — | — | — | — |

Tổng Qwen: 1 request, **630 đ trên sổ** (trường hợp xấu nhất; request lỗi 403 thường không bị Groq tính tiền). Trace không ghi lại nội dung lỗi của Groq. Vì cùng key vẫn chạy gpt-oss bình thường, đây là chặn theo mô hình (có thể là quyền của tổ chức với mô hình preview), không phải key hỏng. Minh nên mở console Groq để xem lý do.

**Lượt chạy lại (phần E), gpt-oss-120b, `--only 2 3 4`** (artifacts/queries-repeat-20261223T200040+0700)

| Yêu cầu | Kết quả các lượt | Agent tham gia | Agent lỗi | Kiểm tự động | Số CÓ | Giây | Tiền (đ)* |
|---|---|---|---|---|---|---|---|
| 2 | PARTIAL | Coordinator | strategy (2 request lỗi **network**) | 1/3 | 0 | 36,5 | 47 |
| 3 | WAITING → PARTIAL → PARTIAL | đủ 5 (Research chỉ ở lượt 1) | không | 9/11 | 4 | 141,6 | 1749 |
| 4 | PARTIAL | Coordinator, Risk & Cost | không | **3/3** | 4 | 12,1 | 137 |

Tổng lượt chạy lại: 25 request, 225231 token, 3 lượt tìm, **3323 đ** (3322,6). Lỗi mạng: Strategy ×2 (yêu cầu 2), Coordinator ×1 và Risk & Cost ×1 (yêu cầu 3, lượt 1, mỗi agent sau đó sửa được).

\* Cột tiền chỉ cộng các request có số token thật. Tổng của lần chạy còn tính thêm request lỗi ở mức trần, nên lớn hơn tổng các dòng.

### Phần D: từng câu hỏi (gpt-oss; Qwen không có câu trả lời nào để chấm)

Câu (1) trả lời đúng yêu cầu này · (2) khoản, lượng, giá hợp với quán/sản phẩm/thời gian/thành phố · (3) giữ mọi giới hạn · (4) phần rủi ro dùng số của tin nhắn, nêu vấn đề cụ thể kèm cách sửa · (5) tính đúng.

| Yêu cầu · lần chạy | (1) | (2) | (3) | (4) | (5) | CÓ |
|---|---|---|---|---|---|---|
| 1 · gốc | CÓ "Giờ nghỉ trưa, dân văn phòng Quận 1! … trà đào cam sả" | CÓ "dân văn phòng Quận 1", giờ nghỉ trưa, đúng món | CÓ: không có giá, không có kế hoạch | không áp dụng | không áp dụng | 3 |
| 2 · gốc | CÓ "Tăng lượng khách buổi sáng … khung 7‑8 h" (lượt 1) | KHÔNG "Giảm 10 % 7‑8h … (0 đ x 21 ngày): 0 đ" | KHÔNG: ngân sách 0 mà có "giảm 10 %", "Mua 3 ly, tặng 1 ly", mã QR giảm 15 % | KHÔNG: người dùng chỉ thấy câu hỏi "số khách sẽ đáp ứng ưu đãi giảm giá" | KHÔNG "Ưu đãi giảm 0 đ chỉ áp dụng tối đa 1 ly mỗi ngày" (in hai lần) | 1 |
| 3 · gốc | CÓ "18‑21h, thỏa thích trà sữa mang đi! Đặt ngay qua Zalo OA" | CÓ "2000 click x 2.500 đ", "500 tờ x 2.000 đ", nguồn ở Cần Thơ | CÓ: không giảm giá, không Facebook, 3.600.000 ≤ 4 triệu | KHÔNG "tỉ lệ chuyển đổi thực tế thấp hơn 5%": số giả định, không dùng số của tin nhắn | CÓ 720×2.500 = 1.800.000; 3.600.000/30.000 = 120 ly | 4 |
| 4 · gốc | KHÔNG "Chưa làm được: đánh giá rủi ro và chi phí" | KHÔNG "Còn khoản chi chưa rõ số tiền: Chi phí phương án người dùng chưa có dữ liệu cấu trúc" (8 triệu đã cho) | CÓ: không lập kế hoạch hay caption | KHÔNG: câu trả lời không nói 8 triệu vượt 5 triệu | không áp dụng | 1 |
| 5 · gốc | CÓ: dừng lại hỏi "Giá vốn … Giá bán … bao nhiêu khách" | KHÔNG "mỗi buổi chiều", "khung giờ 14‑16h": tự đặt ra | CÓ: 2.700.000 ≤ 5 triệu | không áp dụng (chưa có số) | CÓ 150.000 × 14 = 2.100.000 | 3 |
| 2 · chạy lại | KHÔNG "Chưa làm được: kế hoạch, đánh giá rủi ro và chi phí" | KHÔNG: không có khoản nào | không áp dụng | KHÔNG | không áp dụng | 0 |
| 3 · chạy lại | CÓ "Gọi tất cả các bạn yêu trà sữa ở Cần Thơ! … từ 18h đến 21h" | KHÔNG "đăng 30 video TikTok ngắn" nhưng khoản chi là "3 video x 500.000 đ" | CÓ "Không cần giảm giá", không Facebook, 2.600.000 ≤ 4 triệu | CÓ "dừng hoặc điều chỉnh chi phí quảng cáo khi CPA >30.000 VND" (= lãi gộp 45.000 − 15.000) | CÓ 30×150.000 = 4.500.000; 9.500.000/30.000 ≈ 317 ly | 4 |
| 4 · chạy lại | CÓ "Kế hoạch thuê KOL 8 triệu vượt ngân sách 5 triệu" | CÓ "Chi phí KOL: 8.000.000 đ" | CÓ: chỉ đánh giá | CÓ: nêu vượt ngân sách, cách sửa "ngừng chiến dịch nếu không đạt…" | KHÔNG "lỗ khoảng 1,3 triệu", "160 khách/ngày": 8.000.000/32.000 = 250 ly/tuần ≈ 36 ly/ngày | 4 |

**Áp dụng quy tắc:** Qwen không có câu trả lời nào vì 403. Theo phần C, bỏ Qwen và giữ mô hình hiện tại. (Nếu vẫn chấm theo quy tắc của phần D thì cũng ra kết quả này: Qwen 0 CÓ, gpt-oss 12 CÓ.) **Chọn: openai/gpt-oss-120b.**

## 3. Có phải chỉ là một khuôn chia tỉ lệ không?

| Kế hoạch | Khoản chi (tỉ lệ trong tổng chi) | Tổng / ngân sách |
|---|---|---|
| 3 gốc, 12 triệu | Zalo CPC 5.000.000 (55,6%) · Influencer TikTok 3.000.000 (33,3%) · Tờ rơi 1.000.000 (11,1%) | 9.000.000 / 12.000.000 (75%) |
| 3 gốc, 4 triệu | Zalo CPC 1.800.000 (50,0%) · Micro‑influencer TikTok 1.200.000 (33,3%) · Tờ rơi 600.000 (16,7%) | 3.600.000 / 4.000.000 (90%) |
| 3 chạy lại, 12 triệu | Video TikTok 3.000.000 (31,6%) · TikTok Boost 4.500.000 (47,4%) · Flyer QR 2.000.000 (21,1%) | 9.500.000 / 12.000.000 (79%) |
| 3 chạy lại, 4 triệu | Video TikTok 1.500.000 (57,7%) · TikTok Boost 600.000 (23,1%) · Flyer QR 500.000 (19,2%) · Đăng bài 0 (0%) | 2.600.000 / 4.000.000 (65%) |
| 5 gốc, 5 triệu | Quảng cáo Facebook/Instagram 2.100.000 (77,8%) · Tờ rơi 600.000 (22,2%) · Giảm giá 10% chưa rõ | 2.700.000 / 5.000.000 |
| 2 gốc, 0 đ | Bài đăng mạng xã hội 0 · Mua 3 tặng 1: 0 · Giảm 10% 7‑8h: 0 | 0 / 0 |

Trả lời thẳng: **không phải một khuôn chung.** Mỗi yêu cầu cho ra khoản chi, số lượng và tỉ lệ khác nhau. Mock thì luôn chia 80% ngân sách thành ba phần cố định. Tuy vậy, khi đổi 12 triệu thành 4 triệu, lần chạy gốc **gần như chỉ thu nhỏ** kế hoạch cũ: cùng ba khoản, cùng đơn giá, influencer giữ đúng 33,3%, Zalo chỉ giảm từ 55,6% xuống 50%. Bài kiểm "không chỉ nhân lại cùng tỉ lệ" vẫn ĐẠT, vì nó cho phép lệch tối đa 1 điểm phần trăm. Lần chạy lại thì chia lại thật: TikTok Boost giảm từ 47,4% xuống 23,1% (150.000 → 20.000 đ/ngày) và thêm một khoản 0 đ. Tổng 3.600.000 đ của lần gốc bằng đúng mức trần 90% mà code gợi ý cho mô hình.

## 4. Câu trả lời nguyên văn

**Ví dụ sẽ chọn (phần F CHƯA thực hiện).** Theo quy tắc của phần F: cuộc hội thoại không có agent lỗi, đạt mọi kiểm tra tự động, nhiều CÓ nhất.

- Yêu cầu 1 → queries-gptoss…/query-1/trace-turn-1.json (1/1 lần chạy đủ điều kiện) → sẽ đặt tên trace-openai-gpt-oss-120b-query1-turn1.json
- Yêu cầu 2 → **không có ví dụ**: cả 2 lần chạy đều có agent lỗi và không đạt kiểm tra.
- Yêu cầu 3 → **không có ví dụ**: cả 2 lần đều không đạt "có đủ agent". Research chỉ chạy ở lượt 1, còn bài kiểm chỉ xét lượt cuối của mỗi tin nhắn. Lần gốc còn có Creative lỗi.
- Yêu cầu 4 → queries-repeat…/query-4/trace-turn-1.json (1/2 lần chạy đủ điều kiện) → trace-openai-gpt-oss-120b-query4-turn1.json
- Yêu cầu 5 → queries-gptoss…/query-5/trace-turn-1.json (1/1) → trace-openai-gpt-oss-120b-query5-turn1.json

### Ví dụ yêu cầu 1 (gpt-oss, lần gốc, lượt 1)

Người dùng: Viết một caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1. Không nhắc giá, không cần kế hoạch.

```text
☀️ Giờ nghỉ trưa, dân văn phòng Quận 1! Thả mình vào hương vị tươi mát của trà đào cam sả – năng lượng cho ngày làm việc thêm rạng rỡ! 🌿🍑

--- Chi tiết và căn cứ từ đội ngũ ---
Bài viết đề xuất:
☀️ Giờ nghỉ trưa, dân văn phòng Quận 1! Hãy thả mình vào hương vị tươi mát của trà đào cam sả – năng lượng cho ngày làm việc thêm rạng rỡ! 🌿🍑
```

### Ví dụ yêu cầu 4 (gpt-oss, lần chạy lại, lượt 1)

Người dùng: Ngân sách marketing của tôi tối đa 5 triệu đồng. Tôi định thuê một KOL giá 8 triệu đồng để quảng bá cà phê trứng trong 1 tuần. Giá vốn mỗi ly 18.000 đồng, giá bán 50.000 đồng, hiện có khoảng 30 khách mỗi ngày. Chỉ đánh giá rủi ro và chi phí của phương án này.

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Mới xong một phần: đánh giá rủi ro và chi phí.
Tổng chi đang vượt ngân sách.
Còn khoản chi chưa rõ số tiền: Chi phí phương án người dùng chưa có dữ liệu cấu trúc.
Chưa xác minh Dự đoán tăng doanh thu nhờ KOL: Không có dữ liệu về mức tăng doanh thu dự kiến từ chiến dịch KOL

Đánh giá rủi ro và chi phí:
Kế hoạch thuê KOL 8 triệu vượt ngân sách 5 triệu, gây rủi ro tài chính cao. Rủi ro lớn nhất là khả năng không thu hồi chi phí nếu doanh thu không tăng đủ. Bạn nên kiểm tra dự báo tăng khách hàng cần thiết và xem xét tăng ngân sách hoặc giảm chi phí KOL.
Các khoản chi:
- Chi phí KOL: 8.000.000 đ (ước tính)
Rủi ro:
- Mức cao: Nếu doanh thu không tăng đủ để bù chi phí KOL, sẽ lỗ khoảng 1,3 triệu đồng. Cách giảm: Theo dõi doanh thu hàng ngày, ngừng chiến dịch nếu không đạt mục tiêu tăng ít nhất 160 khách/ngày để bù chi phí và đạt lợi nhuận
Kết luận: chưa đủ thông tin để kết luận.
Còn vấn đề trọng yếu chưa giải quyết; không coi phương án đã được duyệt.
```

### Ví dụ yêu cầu 5 (gpt-oss, lần gốc, lượt 1)

Người dùng: Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi.

```text
Để kế hoạch đáng tin cậy, đội ngũ cần bạn cho biết thêm:
1. Giá vốn mỗi ly (nguyên liệu, ly, ống hút) hiện nay khoảng bao nhiêu?
2. Giá bán mỗi ly hiện nay là bao nhiêu?
3. Hiện nay mỗi buổi chiều quán có khoảng bao nhiêu khách?

Bản nháp kế hoạch (chưa được duyệt):
Chiến dịch quảng cáo trên Facebook/Instagram kết hợp giảm giá 10% trong khung giờ 14‑16h trong 2 tuần.

Kế hoạch: chạy quảng cáo Facebook/Instagram 2 tuần, giảm 10% cho khách mua cà phê từ 14‑16h, giới hạn 30 ly/ngày. Tuần 1‑2: đăng bài, chạy quảng cáo, in 300 tờ rơi phát tại khu vực trường và công sở. Người thực hiện: quản lý quán thiết lập quảng cáo, nhân viên in và phát tờ rơi, thu thập số ly bán được mỗi ngày để tính giảm giá. Đếm kết quả: ghi số ly bán trong khung giờ, số lượt tương tác quảng cáo, và số tờ rơi được nhận.

Phép tính của hệ thống:
- Mục tiêu: 80 khách mỗi ngày.
- Quảng cáo Facebook/Instagram - mục đích: tiếp cận khách mục tiêu (150.000 đ x 14 ngày): 2.100.000 đ (ước tính)
- In tờ rơi - mục đích: quảng bá offline (300 tờ x 2.000 đ): 600.000 đ (ước tính)
- Giảm giá 10% - mục đích: khuyến khích mua trong khung giờ: chưa rõ (chưa rõ căn cứ)

Poster sẽ được tạo sau khi bạn trả lời, để không tốn chi phí tạo ảnh cho một kế hoạch chưa duyệt. Nếu chưa có số liệu, hãy trả lời "không có số liệu" để đội ngũ tiếp tục với giả định.
```

### Câu trả lời kém nhất: yêu cầu 2 (gpt-oss, lần gốc, lượt 1)

Người dùng: Quán cà phê của tôi ở Đà Lạt muốn tăng khách buổi sáng từ 7h đến 9h trong 3 tuần. Ngân sách marketing 0 đồng, chỉ có tôi và một nhân viên. Giá vốn mỗi ly 10.000 đồng, giá bán 28.000 đồng, hiện có khoảng 25 khách mỗi buổi sáng, phục vụ tối đa 60 khách. Hãy lập kế hoạch và đánh giá rủi ro.

```text
Để kế hoạch đáng tin cậy, đội ngũ cần bạn cho biết thêm:
1. Bạn có thông tin về số khách sẽ đáp ứng ưu đãi giảm giá không?

Bản nháp kế hoạch (chưa được duyệt):
Kết hợp các hoạt động A và B đồng thời: đăng bài mỗi ngày, ưu đãi giảm 10 % trong giờ 7‑8 h và chương trình ‘Mua 3 ly, tặng 1 ly’.

Ý tưởng chính: Tăng lượng khách buổi sáng bằng cách khai thác truyền thông miễn phí và ưu đãi thời gian vàng.
Tuần 1‑3: mỗi ngày nhân viên (2 người) dành 30 phút đăng bài lên Facebook/Instagram và các nhóm địa phương, kèm hashtag #CafeDaLatMorning; đồng thời ghi nhận khách đến trong khung 7‑8 h để áp dụng giảm 10 % và chương trình “Mua 3 ly, tặng 1 ly”.
Ngày thứ 2,4,6 tuần đầu liên hệ trực tiếp với 2‑3 khách sạn/nhà nghỉ gần cửa hàng, gửi mã QR giảm 15 % cho khách đặt phòng.
Mỗi buổi sáng ghi chép số khách thực tế, so sánh với mục tiêu 55 khách/ngày, điều chỉnh nội dung/post nếu cần.
Ai làm gì: Nhân viên A chịu trách nhiệm đăng bài và trả lời bình luận; Nhân viên B quản lý ưu đãi và liên hệ đối tác.
Kết quả đo lường: Số khách thực tế, số lượt sử dụng ưu đãi, số lần chia sẻ hashtag.

Phép tính của hệ thống:
- Ưu đãi giảm 0 đ chỉ áp dụng tối đa 1 ly mỗi ngày.
- Ưu đãi giảm 0 đ chỉ áp dụng tối đa 1 ly mỗi ngày.
- Mục tiêu: 55 khách mỗi ngày (hiện nay 25).
- Bài đăng mạng xã hội - mục đích: truyền thông miễn phí (0 đ x 21 ngày): 0 đ (ước tính)
- Ưu đãi mua 3 ly tặng 1 ly - mục đích: tăng số lần ghé thăm (0 đ x 21 ngày): 0 đ (ước tính)
- Giảm 10 % 7‑8h - mục đích: kích thích thời gian mục tiêu (0 đ x 21 ngày): 0 đ (ước tính)

Poster sẽ được tạo sau khi bạn trả lời, để không tốn chi phí tạo ảnh cho một kế hoạch chưa duyệt. Nếu chưa có số liệu, hãy trả lời "không có số liệu" để đội ngũ tiếp tục với giả định.
```

## 5. Ước tính trước so với đo thật

ƯỚC TÍNH LÀM TRƯỚC (chép nguyên):
- gpt-oss-120b, five requests: about 3500 to 6000 đ. Based on tokens measured in run 6.
- Qwen, five requests: about 9000 to 20000 đ. Not measured yet: computed from the same tokens at Qwen's price, with more output for reasoning.
- Repeats in part E: 0 to 12000 đ. Whole session about 13000 to 38000 đ. Hard cap 45000 đ.
- Groq charges are real. Tavily searches are 0 đ within the 1000 free credits per month.

| Khoản | Ước tính | Đo thật |
|---|---|---|
| gpt-oss, 5 yêu cầu | 3500–6000 đ | **3740 đ** (40 request, 277356 token) |
| Qwen, 5 yêu cầu | 9000–20000 đ | không đo được: 1 request 403, sổ ghi 630 đ ở mức trần |
| Chạy lại phần E | 0–12000 đ | **3323 đ** (25 request, 4 request lỗi mạng tính ở mức trần) |
| Cả phiên | 13000–38000 đ | **7692 đ** trên sổ |

Một lượt đủ 5 agent: không có lượt đơn lẻ nào có đủ 5 agent, vì Research chỉ chạy ở lượt đầu của yêu cầu 3. Tin nhắn đầu của yêu cầu 3 (lượt WAITING + lượt "làm bản sơ bộ") có đủ 5 agent và tốn **1570 đ** (598 + 972) ở lần gốc, **1129 đ** (665 + 464) ở lần chạy lại. Qwen: không có số liệu.

Số tiền ở đây tính theo giá niêm yết; 6 lượt tìm Tavily nằm trong hạn mức miễn phí. **Minh hãy đối chiếu trang Usage của Groq** (console.groq.com → Usage), xem cả request 403 của qwen/qwen3.8-27b có bị tính tiền không.

## 6. Lỗi còn lại (chỉ ghi, không sửa)

1. Qwen bị Groq trả 403 với key hiện tại; trace không lưu nội dung lỗi, nên không biết lý do. Sổ tính request này ở mức trần (630 đ).
2. Coordinator trả `supervisor_contract` ("DELEGATE needs selected tasks") ở lần thử đầu của gần như mọi lượt. Phần lớn sửa được nhưng tốn thêm request. Ở yêu cầu 2 lượt 2, cả lần sửa cũng sai nên mất trắng lượt.
3. Ngân sách 0 đ (yêu cầu 2): Strategy vẫn đề xuất giảm 10%, mua 3 tặng 1, QR giảm 15% và tính mỗi khoản 0 đ. Câu "Ưu đãi giảm 0 đ chỉ áp dụng tối đa 1 ly mỗi ngày" in hai lần. Risk (không hiện cho người dùng) tính lãi sau giảm 10% là 18.200 đ, trong khi đúng là 15.200 đ. Hệ thống còn hỏi lại dù người dùng đã cho đủ số liệu. Ghi chú gợi ý cho ngân sách 0 mới trong file vá chưa đủ để ngăn việc này.
4. Yêu cầu 3 cần hơn 20 request (lần gốc 21), nên chạm trần của bài kiểm ở lượt 3 và cắt mất lần sửa của Creative.
5. Bài kiểm "có đủ agent" chỉ xét lượt cuối của mỗi tin nhắn. Research ở lượt 1 không bao giờ được đếm, nên yêu cầu 3 gần như không thể đạt kiểm tra này.
6. Lần đầu, Strategy nhân chi phí trọn gói với 30 ngày (270.000.000 đ, chạy lại 152.000.000 đ). Validator bắt được, mô hình sửa lại.
7. Phần giả định không khớp khoản chi: lần gốc lượt 3 ghi "micro‑influencer TikTok 3.000.000", "500 mẫu" trong khi khoản chi là 1.200.000 và 300 tờ. Lần chạy lại lượt 3 ghi "đăng 30 video" nhưng chỉ có 3 video, giả định vẫn là "6 video 3.000.000". Creative chép lại các khoản chi nên báo "Khoản chi trùng tên cần xác minh". Caption có ý không có trong yêu cầu ("giao ngay tới nhà"), thiếu dấu ngoặc đóng ("([CẦN XÁC MINH: địa chỉ].") và lặp "địa chỉ" trong danh sách cần bổ sung.
8. Yêu cầu 4: lần gốc hỏi một câu vô nghĩa ("chi phí phương án người dùng chưa có dữ liệu cấu trúc") dù giá KOL đã cho; câu này vẫn còn ở lần chạy lại. Lời khuyên "tăng ngân sách lên ít nhất 3 triệu" sai, đúng phải là tăng thêm 3 triệu, thành 8 triệu. Lần chạy lại có số sai: "lỗ khoảng 1,3 triệu", "160 khách/ngày".
9. Yêu cầu 5: bản nháp tự đặt ra "buổi chiều", 14‑16h, quảng cáo Facebook, "mục tiêu 80 khách" khi chưa biết số khách.
10. Yêu cầu 1: caption hiện hai lần, khác nhau một chữ ("Thả mình" / "Hãy thả mình").
11. Lần chạy lại có 4 request lỗi mạng. Đây là lý do phiên dừng trước phần F.
12. Không tìm thấy "thread test" để tải REPORT.md lên: list_artifacts không có mục nào tên test (lần 7 cũng vậy).

## 7. Lệnh mở app demo (mô hình đã chọn: gpt-oss-120b)

```
CAFECREW_ENV_FILE=../cs311_baseline/.env scripts/run_live.sh
```

## 8. Đường dẫn và quét key

- Commit vá: 48fd7f0 (đã push). Để quay lại bản cũ: `git revert --no-edit 48fd7f0` rồi `git push`.
- Sổ chi phí: artifacts/ledger-run8.json (3 mục, 7692,1 đ)
- B: artifacts/queries-gptoss-20261223T195523+0700/{REPORT_DATA.md, results.json, query-1..5/trace-turn-*.json}
- C: artifacts/queries-qwen-20261223T195905+0700/{REPORT_DATA.md, results.json, query-1/trace-turn-1.json}
- E: artifacts/queries-repeat-20261223T200040+0700/{REPORT_DATA.md, results.json, query-2..4/trace-turn-*.json, REPORT.md}
- Matrix: /tmp/claude-1000/s/435599573323/scratchpad/matrix-20261223T195412+0700/validation.json
- docs/final-integration/evidence-final/live-queries/: **chưa tạo** (phần F dừng)
- Quét key: script báo CLEAN cho cả 3 thư mục. Quét thêm mẫu gsk_/tvly- kèm chuỗi dài và email của Minh: 0 file có. → **CLEAN**
