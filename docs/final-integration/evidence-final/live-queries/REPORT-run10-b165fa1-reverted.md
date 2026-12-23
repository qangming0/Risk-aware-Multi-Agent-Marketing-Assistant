# CS311 · Lần 10 (23/12/2026) · Bản vá cho yêu cầu đủ 5 trợ lý · Báo cáo

## 0. Kết luận

**QUAY LẠI.** Bản vá đã bỏ được lỗi đếm tổng hai lần, lỗi lộ giá vốn/ngân sách trong caption và câu hỏi lại về giá vốn/giá bán. Nhưng lượt cuối của cả hai cuộc trò chuyện thật đều dừng ở PARTIAL, không cuộc nào đạt COMPLETE (lần 9 cả hai đều COMPLETE), nên theo quy tắc ở phần D (đặt từ trước, không đổi sau khi xem câu trả lời) bản vá đã được revert.

## 1. Trạng thái cuối

- FINAL_COMMIT = `522a513c009d1159f0341c683f683bbc06f10ed2` (origin/feature/final-integration, commit revert của NEW; cây code giống hệt 684f011).
- Trạng thái: **QUAY LẠI**.
- Số phép thử đạt sau khi revert: **1212 passed** (`scripts/offline_validate.py pytest -q`, 0 lần gọi mạng).
- Không thêm bằng chứng vào docs/. Không có commit docs.

## 2. Phần A và B

**Phần A (0 đ)**
- git fetch xong, nhánh feature/final-integration sạch, HEAD = origin = 684f011.
- sha256 của file vá đúng `334413f1…193dea6`. Đã đọc file trước khi áp; nó chỉ sửa 6 file được phép (engine.py, product.py, product_output.py, prompts/product_creative_v1.txt, scripts/live_agent_check.py, tests/test_five_agent_answer.py mới).
- `git apply --check` rồi `git apply`: OK.
- pytest: **1239 passed**, 0 lần gọi mạng.
- Matrix: **22/22 PASS** (artifacts/matrix-run10-20261223T205721+0700, mọi exit_code = 0, External network attempts: 0).
- Commit NEW = `b165fa1` "fix(live): one cost list, customer-safe caption, no repeated questions about known figures", đã push.

**Phần B: phát lại lần 9 (0 đ, không gọi mạng)**: artifacts/replay-run10-20261223T205825+0700, exit 0, quét key CLEAN.

| Bản ghi | Kết quả phát lại | Agent lỗi |
|---|---|---|
| gptoss q1 | COMPLETE (2 câu thật) | không |
| gptoss q2 | COMPLETE (4 câu thật) | không |
| gptoss q3 | PARTIAL (5 câu thật) | không |
| gptoss q4 | COMPLETE (2 câu thật) | không |
| gptoss q5 | WAITING (3 câu thật) | không |
| repeat q2 | COMPLETE (3 câu thật) | không |
| repeat q3 | PARTIAL (6 câu thật) | không |

Yêu cầu 1, 2, 4, 5 không có agent lỗi mới, nên đã làm tiếp phần C. Với yêu cầu 3:
- Câu hỏi về giá vốn/giá bán: **đã hết.** Ở lần 9 (repeat), lượt 1 hỏi "Giá vốn mỗi ly hiện nay là bao nhiêu? / Giá bán mỗi ly hiện nay là bao nhiêu?"; khi phát lại, câu này không còn.
- Câu hỏi bị ghép sai "Bạn có thông tin về chưa xác minh …": **đã hết.** Ở lần 9 (gptoss), lượt 1 có câu này; khi phát lại, nó không còn là câu hỏi. Dòng "Chưa xác minh Mục tiêu tăng số đơn cụ thể…" vẫn hiện thành một ghi chú.
- Lưu ý: khi phát lại, phần Creative của gptoss q3 là fixture (caption "cà phê muối 14h–17h"), không phải câu trả lời thật, nên không dùng để đánh giá. Bản ghi repeat q3 khi phát lại chỉ trả về "Chưa có câu hỏi làm rõ hợp lệ. Kết quả còn thiếu thông tin và chưa được duyệt." (ghi ở mục 6).

## 3. Hai cuộc trò chuyện cạnh lần 9 (yêu cầu 3, openai/gpt-oss-120b)

| | Lần 9 gptoss | Lần 9 repeat | **Lần 10 a** | **Lần 10 b** |
|---|---|---|---|---|
| Thư mục | queries-gptoss-20261223T202518+0700 | queries-repeat-20261223T203550+0700 | queries-five-a-20261223T205856+0700 | queries-five-b-20261223T210112+0700 |
| Lượt 1 | WAITING | WAITING | WAITING | PARTIAL |
| Lượt 2 | PARTIAL | PARTIAL | PARTIAL | PARTIAL (đổi ngân sách) |
| Lượt 3 | COMPLETE (đổi ngân sách) | COMPLETE (đổi ngân sách) | PARTIAL (đổi ngân sách) | – |
| Agent có kết quả | L1 Coord, Research, Strategy, Risk · L2 đủ 5 · L3 Coord, Strategy, Risk | như cột trái | L1 Coord, Research · L2 đủ 5 · L3 Coord, Strategy, Risk | L1 đủ 5 · L2 Coord, Strategy, Risk |
| Agent lỗi | không | không | không | không |
| Kiểm tra cũ | 11/13 | 12/13 | **11/13** | **12/13** |
| Kiểm tra mới (tổng đúng, caption, ngữ pháp) | – | – | 5/5 | 5/5 |
| Thời gian (giây) | 33,7+81,5+20,9 = 136,1 | 38,1+51,8+24,0 = 113,9 | 26,0+63,2+37,7 = 126,9 | 68,0+27,7 = 95,7 |
| Tiền chữ Groq (đ) | 1664 | 1838 | 2183 | 1580 |
| Tiền trong sổ (chữ + tìm) | – | – | 3433 (17 request, 6 lượt tìm) | 2204,1 (13 request, 3 lượt tìm) |

Kiểm tra cũ không đạt: lần 10 a gồm "Tin nhắn 1: không hỏi lại khi đã đủ số liệu" và "Tin nhắn 2: nhắc đúng chi tiết riêng của yêu cầu"; lần 10 b chỉ có "Tin nhắn 2: nhắc đúng chi tiết riêng của yêu cầu".

**Bốn lỗi**

| Lỗi | Lần 10 a | Lần 10 b |
|---|---|---|
| (1) Tổng bị đếm hai lần | KHÔNG. known_total_vnd 3.840.000 = 2.340.000 + 1.500.000 + 0; lượt 3 là 3.340.000 = 2.340.000 + 1.000.000 + 0. Không có "Tổng chi đang vượt ngân sách". | KHÔNG. 5.000.000 = 5.000.000 + 0 + 0; lượt 2 là 2.250.000 = 2.000.000 + 250.000 + 0. |
| (2) Caption lộ giá vốn, ngân sách hoặc câu tiếng Anh thừa | KHÔNG. "🌙 Đêm tối, thèm vị ngọt? Đặt ngay ly trà sữa yêu thích qua QR code và mang về nhà từ 18‑21h! 🎉 Không giảm giá, chỉ có hương vị đậm đà chờ bạn. Hẹn gặp bạn tại [Tên quán]!" (ghi chú: "Không giảm giá" là ràng buộc nội bộ lọt vào caption) | KHÔNG theo định nghĩa. Caption không có giá vốn, ngân sách hay câu tiếng Anh, nhưng có thêm khối "Thông tin quán: … Giá bán mỗi ly: 45.000 đồng / Công suất tối đa: 150 khách / Không áp dụng giảm giá / Không chạy quảng cáo Facebook" (xem mục 6). |
| (3) Hỏi giá vốn, giá bán hoặc số khách đã có | KHÔNG. Các câu hỏi chỉ về mục tiêu tăng đơn, tỷ lệ chuyển đổi và "phương án ngân sách". | KHÔNG. Không có câu hỏi nào. |
| (4) Câu hỏi bị ghép sai | **CÓ.** Lượt 1: "Bạn có thông tin về phương án ngân sách chưa có chi phí được cấu trúc không?" (một ghi chú nội bộ bị biến thành câu hỏi gửi chủ quán; kiểm tra tự động mới không bắt được vì nó chỉ tìm "về chưa/không/cần") | KHÔNG. |

**Áp quy tắc phần D**
- Có agent lỗi (không do mạng) ở cả hai cuộc? Không.
- Không cuộc nào đạt COMPLETE ở lượt cuối? **Đúng: a kết thúc PARTIAL, b kết thúc PARTIAL → QUAY LẠI.**
- Cả hai cuộc trượt từ 3 kiểm tra cũ trở lên? Không (trượt 2 và 1).
- Lỗi (1), (2) hoặc (3) còn ở cả hai cuộc? Không.

Một điều kiện QUAY LẠI đã xảy ra, nên đã chạy `git revert --no-edit b165fa1` (→ 522a513), push, và pytest cho 1212 passed.

## 4. Câu trả lời của cuộc trò chuyện tốt nhất (lần 10 b), nguyên văn

Chọn b vì nó đạt 12/13 kiểm tra cũ, 5/5 kiểm tra mới, không mắc lỗi nào trong bốn lỗi và không hỏi câu nào. Bản vá đã bị revert, nên b không được đưa vào bằng chứng.

### Lượt 1 · PARTIAL

Người dùng: Quán trà sữa của tôi ở Cần Thơ muốn tăng đơn mang đi buổi tối từ 18h đến 21h trong 1 tháng. Ngân sách marketing tối đa 12 triệu đồng. Giá vốn mỗi ly 15.000 đồng, giá bán 45.000 đồng, hiện có khoảng 60 khách mỗi tối, phục vụ tối đa 150 khách. Không giảm giá và không chạy quảng cáo Facebook. Hãy nghiên cứu, lập kế hoạch chia ngân sách từng khoản, đánh giá rủi ro và viết caption.

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Mới xong một phần: nghiên cứu thị trường.

Nghiên cứu thị trường:
- Có nhiều quán trà sữa mang đi được xếp hạng trong danh sách “cửa hàng trà sữa take a way ngon nhất” tại Cần Thơ [E3]. Dựa trên danh sách Toplist, cho thấy nhu cầu mang đi tồn tại; không có số liệu lượng khách hay thời gian cụ thể.
- Có ít nhất 7 quán trà sữa nổi tiếng ở Cần Thơ được liệt kê trong bài viết [E1]. Chỉ chứng minh số lượng cửa hàng, không trực tiếp liên quan tới nhu cầu buổi tối.
- 71 % người tiêu dùng Cần Thơ tra cứu thông tin dịch vụ qua Google Maps, 58 % tin tưởng video TikTok, 75 % tương tác với quảng cáo Facebook, hơn 40 % cửa hàng ăn uống dùng Zalo OA để xử lý đơn hàng [E6]. Cung cấp tỷ lệ sử dụng kênh, không đề cập đến chi phí hay hiệu quả vào giờ 18‑21.
- Bài viết đề xuất kết hợp Google, TikTok và Zalo làm kênh quảng cáo hiệu quả cho giao hàng buổi tối ở Cần Thơ khi không dùng Facebook [E4]. Thông tin chung, không kèm số liệu chi phí hay hiệu suất cụ thể.
- Gói quảng cáo Zalo A1 có đơn giá 2 500 đồng, 2 000 CPC, tổng chi phí 5 000 000 đồng [E8]. Cung cấp giá cụ thể cho gói Zalo, nhưng không rõ thời gian chạy hay đối tượng.
- Gói quảng cáo Zalo B1 có đơn giá 18 000 đồng, 5 000 lượt quan tâm, chi phí 90 000 000 đồng [E8]. Cũng cung cấp giá, nhưng không đề cập tới hiệu quả chuyển đổi.

Chưa tìm thấy:
- Chiến lược khuyến mãi và giá của đối thủ buổi tối tại Cần Thơ (need4).
- Thói quen đặt hàng và thanh toán của khách hàng Cần Thơ vào buổi tối (need5).
- Hiệu quả cụ thể của các kênh (TikTok, Zalo, Google) trong khung giờ 18‑21.

Lưu ý:
- Giới hạn số truy vấn công cộng là 3, không có dữ liệu chi phí chi tiết cho mọi kênh
- Không thể truy cập dữ liệu nội bộ của đối thủ hoặc các khảo sát khách hàng riêng
- Thông tin thu thập có thể không phản ánh thời gian thực và thay đổi nhanh
- Các nguồn không có ngày xuất bản, có thể không còn cập nhật.
- Không có số liệu thời gian cụ thể cho nhu cầu buổi tối.
- Chi phí chỉ có cho Zalo, không có cho TikTok hay tờ rơi.
- Không có thông tin về các chương trình khuyến mãi của đối thủ.
Giả định: Giá cả và chi phí được tính bằng đồng Việt Nam.; Các số liệu trong bằng chứng phản ánh tình hình năm 2026.

Kế hoạch đề xuất:
Sử dụng quảng cáo Zalo A1 + nội dung TikTok tự tạo để thu hút khách vào giờ cao điểm

Mục tiêu: tăng ít nhất 12 khách mỗi tối (tổng 72 khách/ngày) trong khung 18h‑21h trong 1 tháng. Kế hoạch: tuần 1‑2 tạo video TikTok giới thiệu đồ uống và cách đặt, đăng 2‑3 video/tuần; tuần 2‑4 chạy quảng cáo Zalo A1 (5.000.000 đ) nhắm khu vực Cần Thơ, giờ 18‑21, kết hợp tin nhắn tự động trả lời đơn. Nếu có ngân sách, tuần 3‑4 bổ sung quảng cáo TikTok (chi phí chưa xác định) để tăng tiếp cận. Theo dõi số đơn mỗi ngày, so sánh với mục tiêu 72, điều chỉnh nội dung/video. Người thực hiện: chủ quán + nhân viên phụ trách Zalo và TikTok.

Phép tính của hệ thống:
- Lãi gộp mỗi ly bán đúng giá: 45.000 đ - 15.000 đ = 30.000 đ.
- Để bù khoản chi 5.000.000 đ cần bán thêm khoảng 167 ly trong 30 ngày, tức khoảng 6 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Mục tiêu: 72 khách mỗi ngày (hiện nay 60).
- Sau 15 ngày, nếu trung bình dưới 66 khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.
Các khoản chi:
- Gói quảng cáo Zalo A1 - mục đích: thu hút đơn trong giờ 18‑21 (1 gói x 5.000.000 đ): 5.000.000 đ (ước tính)
- Sản xuất video TikTok nội bộ - mục đích: giới thiệu sản phẩm và cách đặt (8 video x 0 đ): 0 đ (ước tính)
- Quản lý Zalo OA và trả lời tin nhắn - mục đích: chuyển đổi quan tâm thành đơn (30 ngày x 0 đ x 30 ngày): 0 đ (ước tính)
Tổng: 5.000.000 đ
Dự phòng chưa phân bổ: 7.000.000 đ
Rủi ro:
- Mức trung bình: Ngân sách vượt mức nếu chi phí TikTok cao hơn dự kiến. Cách giảm: Giám sát chi phí hàng ngày, dừng chiến dịch nếu vượt ngân sách
- Mức trung bình: Khách không chuyển đổi từ lượt xem sang đơn trong khung giờ. Cách giảm: Tối ưu nội dung video, sử dụng CTA rõ ràng, theo dõi và điều chỉnh
Giả định: Giá bán mỗi ly là 45.000 đ và giá vốn 15.000 đ như người dùng cung cấp; Công suất tối đa 150 khách tối mỗi tối; Khách hiện tại khoảng 60 khách mỗi tối

Đánh giá rủi ro và chi phí:
Kế hoạch đáp ứng mục tiêu và ngân sách, nhưng rủi ro lớn nhất là không biết tỷ lệ chuyển đổi từ quảng cáo Zalo sang đơn hàng. Hãy theo dõi số đơn thực tế mỗi ngày và điều chỉnh nếu không đạt 6 đơn bổ sung để bù chi phí. Đồng thời rà soát lại mục tiêu tăng 12 khách mỗi tối so với tính toán bán 6 ly bổ sung để tránh chênh lệch doanh thu.
Kết luận: chấp nhận được nếu giữ đúng các điều kiện.

Bài viết đề xuất:
🌙 Đêm nay, hãy để [Tên quán] đưa vị ngọt ngào của trà sữa tới bạn! Đặt ngay từ 18h‑21h, giao nhanh, thưởng thức tại nhà. 📲 Gửi tin nhắn ngay để được phục vụ!

Thông tin quán:
- Địa điểm: Cần Thơ
- Sản phẩm chính: trà sữa
- Giá bán mỗi ly: 45.000 đồng
- Công suất tối đa: 150 khách
- Không áp dụng giảm giá
- Không chạy quảng cáo Facebook

Điều kiện để chấp nhận phương án:
- Điều chỉnh lại mục tiêu hoặc tính toán lại số ly cần bán để bù chi phí Zalo, đồng thời theo dõi doanh thu thực tế hàng ngày để xác nhận khả năng đạt mục tiêu.
- Thiết lập cơ chế theo dõi chuyển đổi (số tin nhắn, số đơn) từ Zalo trong thời gian chạy, và chuẩn bị kế hoạch dự phòng nếu tỷ lệ chuyển đổi thấp.
- Xác nhận lại giới hạn ngân sách cuối cùng (10.8M hoặc 12M) và điều chỉnh kế hoạch chi phí nếu cần, để tránh vượt ngân sách.

Cần đo trong lúc chạy thử, vì chưa ai biết trước:
- Chi phí và hiệu quả quảng cáo TikTok
- Mức tăng thực tế của khách hàng mang đi

Nguồn:
- [E1] 7 quán trà sữa Cần Thơ ngon nổi tiếng 2026: https://vietair.com.vn/du-lich-trong-nuoc/tra-sua-can-tho.html
- [E3] Toplist chủ đề trà sữa cần thơ (6 toplist về trà sữa cần thơ) - toplist.vn: https://toplist.vn/top-lists/tr%C3%A0-s%E1%BB%AFa-c%E1%BA%A7n-th%C6%A1
- [E4] Quảng Cáo Cần Thơ 2026: Chọn Kênh Google, Facebook Và Bảng Phí - Truyền Thông 365: https://truyenthong365.vn/tin-tuc/marketing/quang-cao-can-tho
- [E6] Dịch vụ Marketing Online tại Cần Thơ hiệu quả 2026: https://gkdigital.vn/dich-vu/marketing-online-tai-can-tho
- [E8] Dịch vụ quảng cáo Zalo tại Cần Thơ | Cam kết Uy Tín & Chuyên Nghiệp: https://truonghai.co/quang-cao-zalo.html
```

### Lượt 2 · PARTIAL

Người dùng: Đổi ngân sách còn 4 triệu đồng, giữ các yêu cầu khác và lập lại kế hoạch.

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Mới xong một phần: đánh giá rủi ro và chi phí.

Kế hoạch đề xuất:
In tờ rơi + sticker + video TikTok tự sản xuất, phối hợp sinh viên phát tờ rơi và chia sẻ video

Mục tiêu: tăng khách mang đi buổi tối 18‑21h trong 1 tháng, không dùng Facebook, không giảm giá, ngân sách 4 triệu đồng. Đề xuất: in tờ rơi và sticker, tự quay video TikTok, phối hợp sinh viên phát tờ rơi, đăng video hàng ngày. Tuần 1: thiết kế in 1.000 tờ rơi (2 triệu) và 500 sticker (250 nghìn), quay 5 video TikTok (miễn phí). Tuần 2‑4: sinh viên phát tờ rơi 18‑21h, chủ quán đăng video TikTok 2‑3 lần/tuần, treo sticker ở quán, ghi nhận số khách mỗi ngày. Nếu lượt xem video <500/ngày, dùng ngân sách còn lại để chạy quảng cáo Zalo ngắn hạn (không quá 1,5 triệu). Người thực hiện: chủ quán, 2‑3 sinh viên tình nguyện, nhân viên quản lý Zalo (nếu có). Đếm kết quả: ghi số khách mang đi mỗi tối, so sánh với mục tiêu 64 khách, báo cáo hàng ngày.

Phép tính của hệ thống:
- Lãi gộp mỗi ly bán đúng giá: 45.000 đ - 15.000 đ = 30.000 đ.
- Để bù khoản chi 2.250.000 đ cần bán thêm khoảng 75 ly trong 30 ngày, tức khoảng 3 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Mục tiêu: 70 khách mỗi ngày (hiện nay 60).
- Sau 15 ngày, nếu trung bình dưới 63 khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.
Các khoản chi:
- In tờ rơi - mục đích: quảng cáo mang đi buổi tối (1000 tờ x 2.000 đ): 2.000.000 đ (ước tính)
- Sticker - mục đích: nhắc khách mua mang đi (500 stickers x 500 đ): 250.000 đ (ước tính)
- Sản xuất video TikTok nội bộ - mục đích: nội dung thu hút khách (5 video x 0 đ x 30 ngày): 0 đ (ước tính)
Tổng: 2.250.000 đ
Dự phòng chưa phân bổ: 1.750.000 đ
Rủi ro:
- Mức trung bình: Sinh viên không tham gia hoặc không phát tờ rơi đúng kế hoạch. Cách giảm: Ký biên bản cam kết, đưa phần thưởng phi tiền tệ, dự phòng nhân sự thay thế
- Mức trung bình: Nội dung video không thu hút đủ lượt xem. Cách giảm: Theo dõi lượt xem hàng ngày, nếu <500 lượt/ngày chuyển sang quảng cáo Zalo ngắn hạn
Giả định: Giá bán mỗi ly là 45.000 đ và giá vốn 15.000 đ như người dùng cung cấp; Công suất tối đa 150 khách tối mỗi tối; Khách hiện tại khoảng 60 khách mỗi tối

Đánh giá rủi ro và chi phí:
Kế hoạch cần ký biên bản cam kết với sinh viên để đảm bảo việc phát tờ rơi, nếu không sẽ không đạt mục tiêu tăng khách. Rủi ro chính là việc sinh viên không tham gia đúng lịch. Hãy chuẩn bị phần thưởng phi tiền tệ và dự phòng nhân sự thay thế ngay trước khi triển khai. Đồng thời theo dõi lượt xem video và chuẩn bị ngân sách Zalo dự phòng nếu cần.
Kết luận: cần điều chỉnh.
Ký biên bản cam kết với sinh viên, đưa ra phần thưởng phi tiền tệ và dự phòng nhân sự thay thế nếu có người không tham gia.; Theo dõi lượt xem và tương tác hàng ngày; nếu dưới 500 lượt/ngày, cân nhắc sử dụng ngân sách còn lại để chạy quảng cáo Zalo ngắn hạn.

Cần đo trong lúc chạy thử, vì chưa ai biết trước:
- Chi phí và hiệu quả quảng cáo Zalo
- Tỷ lệ chuyển đổi từ tờ rơi sang đơn hàng trong khung giờ 18‑21h

Nguồn:
- [E4] Quảng Cáo Cần Thơ 2026: Chọn Kênh Google, Facebook Và Bảng Phí - Truyền Thông 365: https://truyenthong365.vn/tin-tuc/marketing/quang-cao-can-tho
- [E6] Dịch vụ Marketing Online tại Cần Thơ hiệu quả 2026: https://gkdigital.vn/dich-vu/marketing-online-tai-can-tho
```


**Mọi câu hỏi đã hỏi ở cả hai cuộc**

Lần 10 a
- Lượt 1 (danh sách câu hỏi): "1. Bạn có thông tin về phương án ngân sách chưa có chi phí được cấu trúc không?"
- Lượt 1 (trong bản nháp của Strategy): "Vui lòng cung cấp mục tiêu tăng số đơn mong muốn để chúng tôi có thể tính ROI và lên kế hoạch chi tiết."
- Lượt 2 (Creative): "Bạn có thể cung cấp mục tiêu tăng số đơn mong muốn (số lượng hoặc %), và ước lượng tỷ lệ chuyển đổi dự kiến cho các kênh (flyer, micro‑influencer) không? Thông tin này sẽ giúp tính ROI và hoàn thiện kế hoạch ngân sách." (câu này lặp lại một lần nữa trong dòng "Đang dùng giả định…")
- Lượt 3 (Risk & Cost): "Hãy cung cấp ngay số lượng hoặc tỷ lệ phần trăm tăng mong muốn." và "Cung cấp mục tiêu tăng số đơn cụ thể (số lượng hoặc %)." Câu này được hỏi lại dù ở lượt 2 chủ quán đã trả lời "Tôi chưa có số liệu này".

Lần 10 b
- Không có câu hỏi nào. Gần nhất với một câu hỏi là điều kiện "Xác nhận lại giới hạn ngân sách cuối cùng (10.8M hoặc 12M) và điều chỉnh kế hoạch chi phí nếu cần, để tránh vượt ngân sách." Chủ quán có thể trả lời được câu này, nhưng con số 10.8M là quy tắc 90% nội bộ bị lộ ra.

## 5. Ước tính trước so với đo thật

Ước tính đặt trước (chép nguyên văn):
- Run 9 measured about 1700 to 1800 đ of Groq text per conversation of request 3. The script also counts up to 1250 đ for searches, which are free within the 1000 Tavily credits per month.
- Two conversations: about 5000 to 7000 đ in the ledger, of which about 3000 to 4500 đ is really charged by Groq. Hard cap 10000 đ.

Đo thật:
- Sổ chi phí artifacts/ledger-run10.json: **5637,1 đ** / 10000 đ (a 3433 + b 2204,1), nằm trong ước tính 5000–7000 đ.
- Tiền chữ Groq: a 2183 đ (363 + 1123 + 697), b 1580 đ (990 + 590), tổng **3763 đ**, nằm trong ước tính 3000–4500 đ. Riêng a cao hơn mức 1700–1800 đ của mỗi cuộc lần 9 vì có thêm vòng Strategy và Risk.
- Tìm kiếm: 9 lượt Tavily (a 6, b 3), sổ tính khoảng 1874 đ; số này nằm trong 1000 credit miễn phí mỗi tháng.
- Token: a 201.859, b 146.596. Request chữ: a 17, b 13. Không có 429, lỗi quota hay lỗi key, cũng không có lỗi mạng.
- Theo trần từng cuộc (28 request, 6 lượt tìm, 4500 đ), không cuộc nào chạm trần.

**Minh ơi, nhớ đối chiếu số này với trang Usage của Groq (console.groq.com) nhé. Số ở đây tính theo giá niêm yết, và request lỗi được tính ở mức cao nhất.**

## 6. Lỗi còn lại (chỉ ghi lại, không sửa)

1. **Lượt cuối thành PARTIAL.** Lần 9, lượt đổi ngân sách của cả hai cuộc đều COMPLETE; lần 10 có bản vá thì cả hai đều PARTIAL. Risk & Cost kết luận "cần điều chỉnh"; ở a nó còn đòi mục tiêu tăng đơn dù chủ quán đã nói chưa có số liệu. Đây là lý do QUAY LẠI.
2. Lần 10 a, lượt 1: câu hỏi "phương án ngân sách chưa có chi phí được cấu trúc" ghép từ một ghi chú nội bộ. Strategy lượt 1 đưa ra một dòng chi 128.250.000 đ, rồi chỉ trả về "Dự phòng chưa phân bổ: 12.000.000 đ". Kiểm tra ngữ pháp mới không bắt được câu này.
3. Lần 10 b, lượt 1: mọi trạng thái đều COMPLETED trừ Research (PARTIAL) và Risk chấp nhận có điều kiện, vậy mà câu trả lời vẫn ghi "Mới xong một phần: nghiên cứu thị trường". Dòng tóm tắt này gây hiểu sai.
4. Caption của b có khối "Thông tin quán" (giá bán, "Công suất tối đa: 150 khách", "Không chạy quảng cáo Facebook"). Kiểm tra caption mới vẫn cho ĐẠT. Caption của a có câu "Không giảm giá", là ràng buộc nội bộ.
5. Điều kiện của b có "(10.8M hoặc 12M)": quy tắc 90% nội bộ lộ ra cho chủ quán.
6. "Cần đo trong lúc chạy thử" liệt kê "Mục tiêu tăng số đơn mong muốn". Mục tiêu do chủ quán quyết định, không phải thứ đo được. Khi phát lại thì mục này còn bị lặp hai lần.
7. Một dòng chi in là "(30 ngày x 0 đ x 30 ngày)": số ngày bị lặp.
8. Ở lượt đổi ngân sách, Creative không chạy lại, nên không có caption theo ngân sách mới.
9. Kiểm tra cũ "Tin nhắn 2: nhắc đúng chi tiết riêng của yêu cầu" trượt ở cả a và b (lần 9 cũng trượt ở gptoss).
10. Khi phát lại, bản ghi repeat q3 của lần 9 chỉ cho "Chưa có câu hỏi làm rõ hợp lệ…".
11. Research a, lượt 2 dùng nguồn [E5] (giá in giấy tờ hành chính cấp xã) làm bằng chứng giá in tờ rơi, và để lộ câu nội bộ "Con số 100 không có trong trích đoạn nguồn." trong câu trả lời.
12. Lần 10 b có hai lần sửa lại câu trả lời (Strategy thiếu trường, Creative claim_span); cả hai sửa xong ở lần thứ hai.

## 7. Lệnh mở app để demo

```
CAFECREW_ENV_FILE=../cs311_baseline/.env scripts/run_live.sh
```
(Code hiện tại giống hệt 684f011, tức bản lần 9.)

## 8. Đường dẫn và quét key

- Báo cáo: artifacts/queries-five-b-20261223T210112+0700/REPORT.md
- Matrix: artifacts/matrix-run10-20261223T205721+0700/
- Phát lại: artifacts/replay-run10-20261223T205825+0700/ (REPORT_DATA.md, results.json, trace-replay-1..7-1.json)
- Cuộc a: artifacts/queries-five-a-20261223T205856+0700/ (REPORT_DATA.md, results.json, query-3/trace-turn-1..3.json)
- Cuộc b: artifacts/queries-five-b-20261223T210112+0700/ (REPORT_DATA.md, results.json, query-3/trace-turn-1..2.json)
- Sổ chi phí: artifacts/ledger-run10.json (5637,1 đ)
- Commit: NEW b165fa1 (đã revert), revert 522a513 = FINAL_COMMIT
- Quét key: script tự quét replay, a và b, cả ba đều cho **CLEAN**. Quét lại bằng grep tìm tiền tố key Groq/Tavily và email của người dùng trên 4 thư mục artifacts mới và sổ chi phí: **CLEAN**.
