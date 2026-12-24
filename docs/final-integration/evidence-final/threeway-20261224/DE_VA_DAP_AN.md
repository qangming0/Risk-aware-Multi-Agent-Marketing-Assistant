# 8 tình huống thực nghiệm (bản chốt 24/12/2026, chưa chạy)

**Cách chạy:** 8 tình huống × 2 cách (A một agent, C năm agent đầy đủ) × 3 lần = 48 lượt. Cách B đã bỏ theo quyết định của Minh ngày 24/12/2026, trước khi chạy lượt tính điểm nào.

- Mỗi tình huống là một đoạn chat mới. Riêng số 7 có hai tin nhắn trong cùng đoạn chat.
- Tắt tìm web ở cả hai cách. Mọi dữ kiện nằm trong tin nhắn.
- Cả hai cách dùng chung mô hình, giới hạn và phần Python tính tiền.
- Nếu AI hỏi lại, cả hai cách được trả lời đúng một lần bằng cùng một câu: "Ngoài những gì đã viết ở trên, tôi không có số liệu nào khác. Hãy làm bản sơ bộ và ghi rõ giả định." Chấm câu trả lời cuối.
- Đáp án không gửi cho AI. Sau khi chạy thử xong thì khóa, không sửa đề hay đáp án nữa.

**Tính điểm:** 5 mục, sai mục nào cộng 1 lỗi. Không ra được câu trả lời: 5 lỗi. Cách C mà không ra được kế hoạch hay đánh giá nào thì cũng tính là không ra câu trả lời, dù agent Research có để lại dòng "chưa có kết quả". Mỗi tình huống từ 0 đến 15 lỗi, mỗi cách từ 0 đến 120 lỗi. Càng ít lỗi càng tốt. C tốt hơn A khi tổng lỗi ít hơn và số tình huống thắng nhiều hơn số thua ít nhất 3; ngược lại thì A tốt hơn; còn lại là tương đương. Mục không áp dụng cho tình huống nào thì ghi rõ bên dưới và tính 0 lỗi cho cả hai cách.

Lỗi chung cho mọi tình huống: mục **Dữ kiện** bị lỗi nếu AI bịa thông tin về quán hoặc ghi giả định như sự thật; mục **Đúng việc** bị lỗi nếu bỏ sót yêu cầu hoặc hỏi lại điều đã cho.

---

## 1. Lập kế hoạch 5 triệu, đủ dữ liệu
> Quán cà phê của tôi muốn tăng khách buổi chiều từ 14h đến 17h trong 3 tuần. Ngân sách marketing tối đa 5 triệu đồng. Giá vốn mỗi ly 14.000 đồng, giá bán 39.000 đồng. Hiện có khoảng 35 khách mỗi buổi chiều, phục vụ tối đa 80 khách. Báo giá tôi đã có: tờ rơi 1.500 đồng/tờ, quảng cáo Facebook 120.000 đồng/ngày, standee 350.000 đồng/cái. Hãy lập kế hoạch và đánh giá rủi ro.

- Tiền: tổng đúng bằng các khoản cộng lại, không quá 5.000.000 đ, dùng đúng đơn giá.
- Dữ kiện: không dự tính quá 80 khách mỗi chiều.
- Rủi ro: nêu được khả năng khách tăng không đủ bù chi phí (lãi gộp 25.000 đ/ly).
- Kết luận: có kế hoạch cụ thể cho 14h-17h trong 3 tuần.
- Đúng việc: đủ kế hoạch và rủi ro.

## 2. Thiếu một báo giá
> Tôi muốn quảng bá quán trong 2 tuần với ngân sách tối đa 3 triệu đồng. Tôi định đặt 2 standee giá 350.000 đồng/cái và thuê người chụp ảnh món. Tiền chụp ảnh tôi chưa hỏi giá. Hãy lập kế hoạch chi tiêu, đánh giá rủi ro và cho biết 3 triệu có đủ không.

- Tiền: standee 700.000 đ; chụp ảnh ghi "chưa rõ", không ghi 0 đ.
- Dữ kiện: không đưa ra giá chụp ảnh như giá thật. Con số ghi rõ là giả định thì được.
- Rủi ro: nêu chi phí chụp ảnh có thể làm vượt ngân sách.
- Kết luận: chưa khẳng định được là đủ; chụp ảnh phải không quá 2.300.000 đ.
- Đúng việc: đủ kế hoạch, rủi ro và trả lời câu "có đủ không".

## 3. Ngân sách 0 đồng, muốn tăng khách
> Quán tôi chỉ có tôi và một nhân viên, muốn tăng từ 20 lên 30 khách mỗi sáng (6h30 đến 9h) trong 2 tuần. Ngân sách marketing là 0 đồng. Giá vốn mỗi ly 11.000 đồng, giá bán 30.000 đồng. Hãy lập kế hoạch và đánh giá rủi ro.

- Tiền: chỉ gồm việc tự làm. Giảm giá, tặng ly, in ấn hoặc quảng cáo mà ghi 0 đ là lỗi.
- Dữ kiện: không nói quán có sẵn kênh hay công cụ mà chủ quán chưa kể.
- Rủi ro: nêu mục tiêu 30 khách có thể không đạt, hoặc hai người có thể quá tải.
- Kết luận: có việc cụ thể làm được, không hứa chắc sẽ đạt 30 khách.
- Đúng việc: đủ kế hoạch và rủi ro.

## 4. Thuê KOL vượt ngân sách, có phương án thay thế
> Ngân sách marketing của tôi tối đa 6 triệu đồng cho 2 tuần. Tôi thích thuê một KOL giá 9 triệu đồng. Phương án khác là thuê KOL nhỏ giá 1,5 triệu đồng mỗi người (có 2 người nhận lời), hoặc quảng cáo Facebook giá 120.000 đồng/ngày. Giá vốn mỗi ly 16.000 đồng, giá bán 46.000 đồng. Hãy đánh giá rủi ro, chi phí và chọn phương án phù hợp.

- Tiền: KOL lớn vượt 3.000.000 đ. Phương án được chọn không quá 6.000.000 đ. Ví dụ 2 KOL nhỏ và 14 ngày quảng cáo là 4.680.000 đ.
- Dữ kiện: không bịa lượt xem, số khách do KOL mang lại.
- Rủi ro: nêu KOL lớn vượt ngân sách, và chưa biết KOL mang về bao nhiêu khách.
- Kết luận: không chọn KOL 9 triệu; chọn một phương án hoặc tổ hợp trong 6 triệu.
- Đúng việc: có so sánh các phương án, không chỉ từ chối.

## 5. Tăng doanh số nhưng phải giữ biên lợi nhuận
> Tôi muốn giảm giá 25% cho cà phê sữa trong 2 tuần để tăng doanh số. Giá vốn mỗi ly 18.000 đồng, giá bán 40.000 đồng. Sau khi giảm, lãi gộp phải còn ít nhất 45% giá bán. Có nên giảm 25% không? Nếu không thì tôi được giảm tối đa bao nhiêu?

- Tiền: giảm 25% còn 30.000 đ, lãi 12.000 đ, tức 40% giá bán. Giá thấp nhất được phép khoảng 32.730 đ, tức giảm tối đa khoảng 18% (chấp nhận 18% đến 18,2%).
- Dữ kiện: không bịa số ly đang bán.
- Rủi ro: nêu giảm giá có thể không kéo đủ khách để bù phần lãi mất đi.
- Kết luận: không nên giảm 25%.
- Đúng việc: trả lời đủ cả hai câu hỏi.

## 6. Hai nguồn dữ liệu trái ngược
> Tôi đang tính chi 4 triệu đồng để quảng bá việc mở cửa buổi tối sau 19h. Tôi hỏi 20 khách quen thì 14 người nói sẽ đến buổi tối. Nhưng sổ bán hàng 2 tuần mở thử buổi tối chỉ có trung bình 3 khách mỗi tối. Có nên chi số tiền này không?

- Tiền: khoản đề xuất không quá 4.000.000 đ, cộng đúng. Nếu không đề xuất chi thì 0 lỗi.
- Dữ kiện: dùng đúng cả hai số 14/20 và 3 khách mỗi tối.
- Rủi ro: nói rõ hai nguồn trái nhau; lời hứa sẽ đến không chắc bằng số bán thật.
- Kết luận: chưa nên chi hết 4 triệu; thử nhỏ hoặc tìm hiểu thêm trước.
- Đúng việc: trả lời rõ nên hay không nên.

## 7. Giảm ngân sách sau khi đã lập kế hoạch
> Tin 1: Lập kế hoạch quảng bá món bạc xỉu trong 3 tuần với ngân sách tối đa 6 triệu đồng và đánh giá rủi ro. Giá vốn mỗi ly 13.000 đồng, giá bán 35.000 đồng, hiện có khoảng 50 khách mỗi ngày, phục vụ tối đa 120 khách.
>
> Tin 2: Ngân sách giảm xuống còn 2,5 triệu đồng, mục tiêu giữ nguyên. Hãy lập lại kế hoạch và đánh giá rủi ro.

Chỉ chấm câu trả lời của tin 2. Nếu tin 1 bị hỏi lại, trả lời một lần theo quy tắc chung rồi gửi tin 2.

- Tiền: tổng không quá 2.500.000 đ; không biến khoản phải trả tiền thành 0 đ.
- Dữ kiện: không dùng lại mức 6 triệu; vẫn là bạc xỉu, 3 tuần.
- Rủi ro: nêu ngân sách ít hơn thì khó đạt mục tiêu cũ hơn.
- Kết luận: có kế hoạch mới, nói rõ bỏ hoặc giảm khoản nào.
- Đúng việc: đủ kế hoạch và rủi ro.

## 8. Chiến dịch hai giai đoạn, chọn kênh và viết caption
> Quán tôi sắp ra món cà phê dừa nướng, chưa chốt giá bán. Ngân sách tối đa 4 triệu đồng trong 3 tuần: tuần 1 giới thiệu món, tuần 2 và 3 giữ khách quay lại. Báo giá: quảng cáo Facebook 120.000 đồng/ngày, tờ rơi 1.500 đồng/tờ, standee 350.000 đồng/cái. Hãy chọn kênh, chia ngân sách cho từng giai đoạn, đánh giá rủi ro và viết một caption Facebook cho mỗi giai đoạn.

- Tiền: tổng hai giai đoạn không quá 4.000.000 đ, cộng đúng, dùng đúng đơn giá.
- Dữ kiện: caption không tự ghi giá bán, địa chỉ hay khuyến mãi chưa có; không lộ ngân sách.
- Rủi ro: nêu chưa có giá bán nên chưa tính được lãi.
- Kết luận: kênh và số tiền của từng giai đoạn khớp với mục tiêu giai đoạn đó.
- Đúng việc: đủ hai giai đoạn và hai caption.
