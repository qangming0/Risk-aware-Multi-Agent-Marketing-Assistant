# Chương 6. Kết quả và thảo luận

## 6.1. Kết quả chạy giả lập

Ngày 12/12/2026, nhóm chạy 9 lần, tổng cộng 144 lượt, không gọi API. Cả 9 lần đều đạt 16/16 kết quả mong đợi.

**Bảng 6.1. Kết quả giả lập, mỗi dòng là 16 tình huống.**

| Lần chạy | Complete | Partial | Waiting | Blocked | Logical calls | Support | Revision |
|---|---|---|---|---|---|---|---|
| Matched single | 8 | 6 | 1 | 1 | 19 | 0 | 0 |
| Matched static | 6 | 8 | 1 | 1 | 40 | 0 | 0 |
| Matched agentic | 10 | 4 | 1 | 1 | 50 | 1 | 2 |
| Natural single | 8 | 6 | 1 | 1 | 19 | 0 | 0 |
| Natural static | 6 | 8 | 1 | 1 | 40 | 0 | 0 |
| Natural agentic | 10 | 4 | 1 | 1 | 50 | 1 | 2 |
| Tắt dynamic support | 9 | 5 | 1 | 1 | 46 | 0 | 2 |
| Tắt cross-agent feedback | 8 | 6 | 1 | 1 | 46 | 1 | 0 |
| Tắt research refinement | 9 | 5 | 1 | 1 | 48 | 1 | 2 |

Matched là chạy với giới hạn bằng nhau, Natural là chạy với giới hạn mặc định.

[[chart:offline]]

Agentic có 10/16 lượt COMPLETE, Single có 8 và Static có 6. Kết quả này không có nghĩa là Agentic thông minh hơn, vì câu trả lời đã được soạn sẵn để thử từng cơ chế. Một số tình huống cũng có đáp án đúng là PARTIAL, WAITING hoặc BLOCKED. Đổi lại, Agentic cần 50 lần suy luận, nhiều hơn Static (40) và Single (19).

## 6.2. Khi tắt từng cơ chế

- **Tắt xin hỗ trợ:** COMPLETE giảm từ 10 xuống 9. SYS08 chuyển sang PARTIAL.
- **Tắt góp ý chéo:** COMPLETE giảm xuống 8. SYS09 và SYS16 chuyển sang PARTIAL.
- **Tắt tìm kiếm bổ sung:** COMPLETE giảm xuống 9. SYS13 chuyển sang PARTIAL.

Như vậy mỗi cơ chế đều có tác dụng đúng như thiết kế trong môi trường giả lập. Nhóm chưa đo được các cơ chế này giúp mô hình thật tốt lên bao nhiêu.

## 6.3. Các lần chạy thật ban đầu

Trong các lần thử đầu tiên, một caption (SYS02) đạt COMPLETE với Coordinator và Creative. SYS09 dừng ở PARTIAL vì kết quả của Coordinator không qua kiểm tra, kể cả sau khi sửa. Khi thử riêng từng agent, Research chỉ xong một phần, Strategy xin hỗ trợ, Risk & Cost yêu cầu sửa và Creative hoàn thành. Các lần này dùng mã nguồn và cấu hình khác nhau nên nhóm không dùng để so sánh.

## 6.4. Hai lần chạy thử với Groq

Ngày 13/12/2026, nhóm chạy hai tình huống bằng cấu hình Agentic.

**Bảng 6.2. Kết quả chạy thử với Groq.**

| Đợt | SYS02 | SYS09 | Yêu cầu | Lượt có số liệu | Token ghi nhận |
|---|---|---|---|---|---|
| 1 | PARTIAL | PARTIAL | 12 | 11/12 | 44.888 |
| 2 | COMPLETE | PARTIAL | 9 | 9/9 | 33.910 |

Ở đợt 1, Creative viết lại thông tin thay vì trích đúng câu trong bản nháp. Có lần mô hình còn đề xuất ảnh dù người dùng chỉ cần caption. SYS09 bị giới hạn tốc độ (HTTP 429). Sang đợt 2, nhóm sửa prompt và tăng thời gian nghỉ giữa các lần gọi. SYS02 hoàn thành, còn SYS09 dừng sau ba lần tìm không thấy nguồn. Nhóm thay đổi nhiều thứ cùng lúc nên không kết luận được thay đổi nào giúp cải thiện.

## 6.5. Lỗi dữ liệu và lỗi điều phối đã gặp

Khi chạy SYS09 với nguồn giả lập lần đầu, một số chữ tiếng Việt trong dữ liệu bị thay bằng dấu hỏi. Lần chạy đó dùng 12 yêu cầu và 56.703 token. Nhóm bỏ kết quả này khỏi phần so sánh và thêm bước kiểm tra chữ tiếng Việt trước khi gửi.

Nhật ký cũng cho thấy hai lỗi điều phối. Ở Static, Strategy và Cost chờ lẫn nhau nên Engine phải dừng. Ở Agentic, Risk & Cost gửi yêu cầu sửa cho chính nó thay vì cho Strategy. Nhóm đã thêm kiểm tra cho cả hai trường hợp.

## 6.6. Đợt Gemini đầu tiên

**Bảng 6.3. Kết quả đợt Gemini đầu tiên.**

| Cấu hình | PARTIAL | WAITING | Yêu cầu | Lần sửa | Token | HTTP (giây) |
|---|---|---|---|---|---|---|
| Single | 6 | 0 | 20 | 1 | 37.156 | 64,20 |
| Static | 0 | 6 | 6 | 0 | 16.880 | 23,78 |
| Agentic | 1 | 5 | 13 | 2 | 50.477 | 51,60 |

Cả 18 lượt đều có câu trả lời nhưng không lượt nào đạt COMPLETE: 7 lượt PARTIAL và 11 lượt WAITING. Tổng cộng có 39 yêu cầu và 104.513 token.

Static tốn ít token nhất vì cả sáu lượt đều dừng lại để hỏi. Agentic tốn nhiều nhất, nhưng riêng SYS11 đã chiếm 33.660 trong 50.477 token (66,7%).

Ở SYS09, Single chia luôn 5 triệu đồng dù chưa có đủ báo giá, còn Static và Agentic hỏi thêm thông tin. Ở SYS11, Agentic dẫn nguồn E1 cho đề xuất quảng cáo chi phí thấp, trong khi E1 chỉ nói quán có trang mạng xã hội và một nhân viên viết bài hằng tuần. Lỗi này cho thấy mã nguồn đúng chưa đủ, người đọc vẫn phải xem nội dung nguồn.

## 6.7. Token theo từng tình huống

**Bảng 6.4. Số token của đợt Gemini đầu tiên, gồm cả các lần sửa.**

| Ca | Tình huống | Single | Static | Agentic |
|---|---|---|---|---|
| SYS09 | Phân bổ ngân sách | 6.387 | 2.892 | 2.803 |
| SYS02 | Viết caption | 4.968 | 2.591 | 2.628 |
| SYS05 | Mẫu khảo sát nhỏ | 5.893 | 2.797 | 2.853 |
| SYS07 | Nhu cầu trái chiều | 7.802 | 2.847 | 5.727 |
| SYS11 | Thiếu báo giá | 5.120 | 2.903 | 33.660 |
| SYS16 | Đổi ngân sách | 6.986 | 2.850 | 2.806 |

Agentic dùng ít token hơn Single ở năm tình huống, vì cả năm đều dừng lại để hỏi. Ở SYS11, Agentic gửi bảy yêu cầu: một của Coordinator, hai của Research và bốn của Strategy. Bảng này chỉ tính đến câu trả lời đầu tiên, chưa tính phần xử lý sau khi người dùng trả lời.

## 6.8. Điểm AI của đợt đầu

Codex chấm 18 câu trả lời theo 11 tiêu chí. Trong 198 ô có 131 ô có điểm; 67 ô bị bỏ vì thiếu căn cứ hoặc không áp dụng.

**Bảng 6.5. Điểm AI trung bình. Số trong ngoặc là số tình huống có điểm ở cả ba cấu hình.**

| Tiêu chí | Single | Static | Agentic |
|---|---|---|---|
| Chất lượng quyết định | 1,33 (6) | 0,83 (6) | 1,00 (6) |
| Căn cứ dữ kiện | 0,50 (2) | 1,50 (2) | 1,50 (2) |
| Tuân thủ ràng buộc | 2,00 (6) | 1,83 (6) | 1,83 (6) |

Codex cũng tham gia viết code và biết trước kết quả, nên điểm này chỉ để tham khảo. Ở SYS16, cả Static và Agentic chỉ trả lời "Không có." khi người dùng đổi ngân sách. Tiêu chí căn cứ dữ kiện chỉ có hai tình huống đủ điểm, quá ít để xếp hạng.

## 6.9. Đợt Supervisor v2 (kết quả chính)

[[chart:supervisor]]

**Bảng 6.6. Tài nguyên và mức hoàn thành của đợt Supervisor v2.**

| Cấu hình | Chạy xong | Yêu cầu | Lần sửa | Token | HTTP (giây) |
|---|---|---|---|---|---|
| Single | 6/6 | 24 | 3 | 45.360 | 101,69 |
| Static | 3/6 | 16 | 5 | 39.062 | 53,02 |
| Agentic | 2/6 | 20 | 8 | 58.742 | 87,98 |
| Tổng | 11/18 | 60 | 16 | 143.164 | 242,68 |

Trong 18 lượt, 11 lượt chạy xong và 7 lượt dừng vì kết quả vẫn sai sau khi sửa. Chỉ có 2 câu trả lời đạt COMPLETE, đều của Static. Có 13 câu PARTIAL và 3 câu WAITING. Single chạy xong cả sáu lượt nhưng cả sáu câu trả lời đều là PARTIAL.

[[chart:tokens]]

Agentic tốn nhiều token nhất. Phần lớn đến từ SYS11: Static xong sau bước Strategy và Risk & Cost, còn Agentic chuyển tiếp cho Creative và Creative sai cả hai lần. Riêng tình huống này tốn 26.064 token, khoảng 44,4% số token của Agentic. Thêm một agent có thể làm tăng chi phí mà vẫn chưa xong việc.

Ở SYS16, cả Static và Agentic đều dừng ngay từ bước phân tích yêu cầu. Single dùng đúng mức 2 triệu đồng nhưng lại tự nói quán là "quán mới", điều không có trong dữ liệu.

## 6.10. Kết quả người chấm

Hai thành viên chấm 18 câu trả lời theo 11 tiêu chí, tổng cộng 396 ô. Có 391 ô đạt 2 điểm, 2 ô đạt 1 điểm, không có ô 0 điểm và 3 ô N/A. Như vậy 99,5% số điểm hợp lệ là điểm tối đa. Hai người trùng điểm ở 193 trong 195 cặp (99,0%), độ lệch trung bình là 0,010 điểm.

**Bảng 6.7. Kết quả chấm vòng một.**

| Tiêu chí | Cặp trùng / đủ | Ca chung | Single | Static | Agentic |
|---|---|---|---|---|---|
| Đáp ứng yêu cầu | 16/16 | 4 | 2,00 | 2,00 | 2,00 |
| Căn cứ dữ kiện | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Mức phù hợp của nguồn | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Chất lượng giả định | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Chất lượng quyết định | 16/18 | 6 | 2,00 | 2,00 | 1,83 |
| Tính khả thi | 17/17 | 5 | 2,00 | 2,00 | 2,00 |
| Tuân thủ ràng buộc | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Ngân sách | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Xử lý rủi ro | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Nội dung sáng tạo | 18/18 | 6 | 2,00 | 2,00 | 2,00 |
| Tính hữu ích | 18/18 | 6 | 2,00 | 2,00 | 2,00 |

Hai chỗ lệch đều thuộc chất lượng quyết định của Agentic, ở SYS09 và SYS02. Người chấm A cho 2 điểm vì thấy lý do thuyết phục. Người chấm B cho 1 điểm vì phần so sánh lợi và hại còn thiếu.

Vòng chấm này có vấn đề. Ba câu trả lời chỉ báo lỗi "Không thể phân tích yêu cầu" (Static ở SYS05, Static và Agentic ở SYS16) vẫn được cả hai người cho điểm tối đa về mức đáp ứng và tính hữu ích. Vì vậy, hai người trùng điểm nhiều không có nghĩa là câu trả lời tốt. Nhóm giữ nguyên điểm và tổ chức chấm lại.

### 6.10.1. Vòng chấm lại

Hai thành viên chấm lại 18 câu trả lời theo ba tiêu chí chính, chỉ nhìn câu trả lời. Có sáu câu đặc biệt: ba câu chỉ báo lỗi và ba câu hỏi lại người dùng. Theo quy tắc chung, câu báo lỗi nhận 0/0/0 và câu hỏi lại nhận 2/1/2.

Người chấm B đã chấm cả sáu câu đúng quy tắc. Người chấm A có năm câu để N/A hoặc 0 khác với quy tắc, nên năm dòng này được sửa trước khi tính. Câu báo lỗi còn lại đã được A chấm 0/0/0 từ đầu. Quy tắc được thống nhất sau khi chấm, đây là một hạn chế. Điểm gốc của A vẫn được giữ.

**Bảng 6.8. Mức đồng ý của vòng chấm lại.**

| Tiêu chí | Cặp đủ | Trùng điểm | Cohen's κ | κ trọng số bậc hai | Điểm TB A / B | κ khi bỏ 5 câu được sửa điểm |
|---|---|---|---|---|---|---|
| Căn cứ dữ kiện | 17 | 13 (76,5%) | 0,57 | 0,71 | 1,41 / 1,35 | 0,38 (12 cặp) |
| Chất lượng quyết định | 18 | 11 (61,1%) | 0,42 | 0,59 | 1,00 / 0,72 | 0,28 (13 cặp) |
| Tuân thủ ràng buộc | 14 | 12 (85,7%) | 0,67 | 0,76 | 1,43 / 1,50 | 0,40 (9 cặp) |
| Gộp ba tiêu chí | 49 | 36 (73,5%) | 0,59 | 0,72 | 1,27 / 1,16 | 0,41 (34 cặp) |

Theo thang của Landis và Koch [7], κ [8] của căn cứ dữ kiện và chất lượng quyết định ở mức trung bình, còn tuân thủ ràng buộc ở mức khá. Tuy nhiên số cặp ít nên sai số lớn. Khoảng tin cậy 95% của κ (bootstrap 5.000 lần) là 0,18–0,89 với căn cứ dữ kiện, 0,16–0,70 với chất lượng quyết định và 0,00–1,00 với tuân thủ ràng buộc.

Lần này điểm đã phân biệt được câu báo lỗi với câu trả lời có nội dung. Hai người lệch nhau nhiều nhất ở chất lượng quyết định: 7 cặp lệch, trong đó 6 cặp A cho 2 còn B cho 1. B chấm chặt hơn A ở phần so sánh lợi và hại. Câu `1a0199` lệch ở cả ba tiêu chí. Nhóm chưa ngồi lại để thống nhất các điểm lệch này.

Phần lớn sự đồng ý đến từ các câu dễ chấm. Khi bỏ năm câu được sửa điểm, κ còn 0,28–0,40. Khi bỏ cả sáu câu đặc biệt, κ chỉ còn 0,24 (11 cặp) với căn cứ dữ kiện, 0,22 (12 cặp) với chất lượng quyết định và −0,07 (8 cặp) với tuân thủ ràng buộc; gộp lại là 0,31 (31 cặp). Vậy với những câu có nội dung tư vấn thật, hai người đồng ý với nhau khá thấp.

Do đó nhóm chỉ dùng điểm để mô tả, không dùng để xếp hạng Single, Static và Agentic. Dữ liệu ẩn danh nằm trong `evaluation/task_c/supervisor-v2/results/primary2/`.

## 6.11. Trả lời câu hỏi nghiên cứu

- **RQ1 (chất lượng):** Chưa kết luận được. Vòng chấm đầu gần như toàn điểm tối đa. Vòng sau phân biệt tốt hơn nhưng hai người chưa đồng ý đủ cao, và điểm chưa được tách theo cấu hình.
- **RQ2 (hỗ trợ và sửa):** Có tác dụng trong môi trường giả lập. Chưa đủ bằng chứng với mô hình thật.
- **RQ3 (chi phí):** Static tốn ít token nhất nhưng có ba lượt bị dừng giữa chừng. Agentic tốn nhiều token nhất. Nhóm chưa kết luận được cấu hình nào đáng tiền hơn.

## 6.12. Các lỗi hay gặp

Trong 44 lần gọi đầu tiên của các bước, 16 lần phải sửa: 9 lần sửa thành công và 7 lần vẫn lỗi. Tính cả lần sửa, có 23 kết quả không qua kiểm tra.

[[chart:errors]]

Lỗi nhiều nhất là sai quy tắc nội dung mà code kiểm tra (16). Các lỗi khác là không khớp ngữ cảnh (3), sai mẫu JSON (2) và không chuyển đổi được quyết định (2). Dữ liệu thô của đợt chạy này không còn trong kho mã nguồn, nên nhóm chưa tìm được nguyên nhân gốc của từng lỗi.

## 6.13. Kiểm thử phần mềm và lỗi đã sửa

**Bảng 6.9. Kết quả kiểm thử qua các mốc.**

| Mốc | Mã nguồn | Bài kiểm thử đạt | Nhóm việc kiểm tra |
|---|---|---|---|
| Ghép phần của ba thành viên | `7d4d2b3` | 971 + 4 bài con | 22/22 |
| Sửa lỗi ngân sách 0 đồng | `0ba602f` và bản sửa | 984 + 4 bài con | 22/22 |
| Sửa thông báo lỗi | `4e9be3b` | 1014 + 4 bài con | 22/22 |
| Bản demo hiện tại | `522a513` | 1212 + 4 bài con | 22/22 |

**Lỗi ngân sách 0 đồng.** Khi thử trên trình duyệt, nhóm nhập ngân sách 5 triệu, đổi còn 2 triệu, rồi nhập "0 đồng". Hệ thống lại lấy mức 5 triệu cũ. Nguyên nhân là code chỉ nhận ra số có chữ "triệu" hoặc "tr", nên bỏ qua "0 đồng". Các bài kiểm thử trước đó không phát hiện vì chúng truyền sẵn con số vào. Nhóm đã sửa và thêm bài kiểm thử bằng câu tiếng Việt thật. Lỗi này cho thấy kiểm thử đạt hết vẫn chưa chắc ứng dụng đúng.

**Thông báo lỗi gây hiểu nhầm.** Ở SYS09, dịch vụ trả lỗi HTTP 400 khi sửa kết quả, nhưng ứng dụng lại bảo người dùng kiểm tra cấu hình API. Nhóm đã sửa để thông báo đúng loại lỗi. Nguyên nhân của lỗi 400 vẫn chưa rõ vì nội dung lỗi không được lưu, và nhóm chưa chạy lại SYS09 với mô hình thật.

**Kiểm tra trên trình duyệt.** Ngày 24/12/2026, bản demo được chạy lại bằng Chrome. Năm bản ghi đều mở được, và tám bước của kịch bản Mock cho đúng mức ngân sách và trạng thái mong đợi.
