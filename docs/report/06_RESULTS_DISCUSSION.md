# Chương 6. Kết quả và thảo luận

Mục 6.1 đến 6.4 là kết quả của thực nghiệm chính. Mục 6.5 và 6.6 là phần chạy giả lập. Mục 6.7 đến 6.10 là các đợt thử ban đầu.

## 6.1. Kết quả chính: một agent và năm agent

**Bảng 6.1. Kết quả 48 lượt chạy ngày 24/12/2026.**

| | A, một agent | C, năm agent |
|---|---|---|
| **Tổng lỗi (trên 120)** | **37** | **66** |
| Lỗi Tiền (trên 24) | 1 | 7 |
| Lỗi Dữ kiện | 9 | 14 |
| Lỗi Rủi ro | 10 | 13 |
| Lỗi Kết luận | 6 | 11 |
| Lỗi Đúng việc | 11 | 21 |
| Lượt không ra câu trả lời | 0 | 4 |

[[chart:threeway]]

Năm agent có 66 lỗi, một agent có 37 lỗi. Năm agent ít lỗi hơn ở 2 tình huống (số 1 và số 8) và nhiều lỗi hơn ở 6 tình huống. Theo luật đã chốt trước, **một agent tốt hơn năm agent trong 8 tình huống này**.

Hai tình huống năm agent làm tốt hơn là lập kế hoạch khi đủ dữ liệu (4 so với 5 lỗi) và chiến dịch hai giai đoạn có viết caption (8 so với 11 lỗi). Chiến dịch hai giai đoạn cần nhiều phần việc khác nhau nhất, nên có thể hợp với cách chia việc cho nhiều agent hơn. Tuy nhiên chênh lệch nhỏ và mỗi tình huống chỉ chạy 3 lần, nên đây mới là phỏng đoán.

## 6.2. Vì sao năm agent nhiều lỗi hơn?

**Bốn lượt không ra câu trả lời.** Bốn lượt này tính 20 lỗi, gần một phần ba số lỗi của năm agent. Một agent không có lượt nào như vậy.

**Bảng 6.2. Bốn lượt không ra câu trả lời của cách năm agent.**

| Tình huống | Số lượt | Chỗ hỏng |
|---|---|---|
| 5. Giảm giá 25% | 2 | Coordinator tự trả lời, nhưng bộ kiểm tra của hệ thống từ chối hai lần |
| 5. Giảm giá 25% | 1 | Risk & Cost trả kết quả sai mẫu hai lần |
| 7. Giảm ngân sách | 1 | Dịch vụ báo lỗi khi Strategy lập lại kế hoạch, sửa một lần vẫn lỗi |

Ở hai lượt đầu, nhật ký cho thấy AI đã tính đúng là lãi gộp còn 40% và chỉ nên giảm tối đa khoảng 18%, nhưng người dùng không nhận được câu trả lời. Nhật ký không ghi rõ bộ kiểm tra từ chối vì lý do gì. Đây là lỗi của hệ thống nhóm làm, không hẳn do mô hình trả lời kém.

**Giao việc chưa đúng.** Ở tình huống 4, chủ quán nhờ so sánh KOL 9 triệu với KOL nhỏ và quảng cáo Facebook. Cả 3 câu trả lời của năm agent chỉ có phần đánh giá KOL 9 triệu: nói đúng là vượt ngân sách, nhưng không chọn phương án thay thế. Một agent thì đề xuất phương án trong ngân sách, ví dụ thuê 2 KOL nhỏ hết 3 triệu, và không mắc lỗi nào ở tình huống này. Tình huống 6 cũng tương tự: câu trả lời chỉ có phần rủi ro và hỏi thêm giá vốn, giá bán.

**Dừng khi chưa xong.** Trong 20 câu có trả lời của năm agent, 15 câu mở đầu bằng dòng "Kết quả chưa hoàn tất". Một agent có 8 trên 24 câu như vậy. Mỗi bước kiểm tra là thêm một chỗ có thể dừng lại. Mục Đúng việc vì vậy bị lỗi nhiều nhất, 21 trên 24 lượt.

**Vòng sửa ít khi giúp được.** Risk & Cost yêu cầu sửa ở 4 trên 24 lượt và Strategy đã sửa ở cả 4 lượt. Chỉ 1 lượt (tình huống 1) hoàn thành sau khi sửa. Ở tình huống 3, ngân sách 0 đồng, cả 3 lượt đều có sửa nhưng vẫn dừng ở mức chưa hoàn tất. Có một lượt Risk & Cost vẫn nhắc "10 ly mỗi sáng" dù kế hoạch đã đổi xuống 5 ly, giống lỗi nhóm đã sửa trước khi khóa.

Nếu chỉ tính các câu có trả lời, năm agent vẫn trung bình 2,3 lỗi mỗi câu, một agent 1,5 lỗi. Vì vậy bốn lượt hỏng không phải là lý do duy nhất.

## 6.3. Chi phí

**Bảng 6.3. Chi phí trung bình mỗi lượt.**

| Cách | Tiền AI | Thời gian | Số yêu cầu |
|---|---|---|---|
| A, một agent | 122 đ | 7 giây | 1,8 |
| C, năm agent | 401 đ | 21 giây | 5,5 |

Năm agent tốn tiền, thời gian và số yêu cầu gấp khoảng ba lần. Số tiền mỗi lượt vẫn nhỏ, nhưng trong thực nghiệm này trả thêm tiền không làm câu trả lời ít lỗi hơn.

## 6.4. Nên hiểu kết quả này thế nào?

Khoảng hai phần ba số câu có trả lời (30/44) chỉ mắc từ 0 đến 2 lỗi trên 5 mục. Tuy vậy, năm agent mắc nhiều lỗi hơn một agent (66 so với 37), một phần đáng kể do 4 lượt không ra được câu trả lời.

Chia theo cách làm, một agent có 17 trên 24 câu chỉ mắc 0 đến 2 lỗi. Năm agent có 13 trên 20 câu có trả lời, hoặc 13 trên 24 nếu tính cả 4 lượt hỏng. Như vậy khi năm agent trả lời được thì phần lớn câu cũng ít lỗi, nhưng số câu không có lỗi nào thì chênh rõ: một agent có 9 câu, năm agent có 1 câu. "Ít lỗi" cũng chưa chắc là dùng được ngay, vì một lỗi nặng vẫn có thể làm hỏng cả kế hoạch.

Kết quả này có các giới hạn sau:

- Chỉ có 8 tình huống do nhóm soạn và một mô hình.
- Chỉ có một người chấm, là thành viên nhóm. Phiếu giấu tên cách làm, nhưng cách trình bày câu trả lời vẫn có thể gợi ý.
- Mỗi lỗi tính 1 điểm, không phân biệt nặng nhẹ.
- Tìm kiếm web bị tắt nên Research gần như không tham gia. Creative chủ yếu chỉ cần cho tình huống 8. Thực nghiệm chưa thử hết khả năng của năm agent.
- Cùng một tình huống, ba lần chạy có thể lệch nhau tới 4 lỗi ở một agent và 3 lỗi ở năm agent.
- Thực nghiệm so sánh trọn hai cách làm, nên không cho biết riêng từng agent đóng góp bao nhiêu.

Vì vậy nhóm không kết luận là nhiều agent luôn kém hơn. Nhóm chỉ kết luận hệ thống năm agent hiện tại chưa tốt bằng một agent trên 8 tình huống này.

### 6.4.1. AI chấm lần hai

Sau khi có kết quả chính, nhóm nhờ AI (Claude) chấm lại 44 câu có trả lời theo cùng đáp án, không cho biết điểm của người chấm và cách làm của từng câu. Đây chỉ là phân tích phụ, **không phải người chấm thứ hai** và không thay kết quả chính. Claude cũng giúp thiết kế, viết code cho thực nghiệm và đã thấy nhận xét chung rằng nhiều câu gần đạt, nên không hoàn toàn khách quan.

**Bảng 6.4. So sánh điểm của người chấm và của AI.**

| | Người chấm | AI chấm lần hai |
|---|---|---|
| Tổng lỗi của một agent | 37 | 35 |
| Tổng lỗi của năm agent | 66 | 64 |
| Tình huống năm agent thắng / thua | 2 / 6 | 2 / 6 |

Hai tổng gần nhau và kết luận giống nhau. Tuy nhiên, khi xét từng mục thì người và AI chỉ chấm giống nhau 119 trên 187 mục (63,6%), κ là 0,26. Mục Đúng việc lệch nhiều nhất, chỉ giống nhau 22 trên 44 câu. Tỷ lệ này thấp hơn mức 70% nhóm đặt ra trước khi chấm lại, nên **điểm của từng mục chưa ổn định**. Kết luận chung đáng tin hơn các con số chi tiết ở Bảng 6.1.

AI cũng xếp mỗi lỗi là nhẹ hoặc nặng. Lỗi nhẹ là lỗi chỉ cần sửa một chi tiết. Lỗi nặng là lỗi làm chủ quán quyết định sai, mất tiền hoặc thiếu hẳn một phần đã yêu cầu. Theo AI, một agent có 29 lỗi nhẹ và 6 lỗi nặng, năm agent có 16 lỗi nhẹ và 26 lỗi nặng, chưa tính 4 lượt hỏng. Có 28 trên 44 câu không có lỗi nặng: 20 trên 24 câu của một agent và 8 trên 20 câu của năm agent. Phần nặng nhẹ này chỉ do AI chấm, nên nhóm chỉ xem để tham khảo.

## 6.5. Kết quả chạy giả lập

Ngày 12/12/2026, nhóm chạy 9 lần, tổng cộng 144 lượt, không gọi API. Cả 9 lần đều đạt 16/16 kết quả mong đợi.

**Bảng 6.5. Kết quả giả lập, mỗi dòng là 16 tình huống.**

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

## 6.6. Khi tắt từng cơ chế

- **Tắt xin hỗ trợ:** COMPLETE giảm từ 10 xuống 9. SYS08 chuyển sang PARTIAL.
- **Tắt góp ý chéo:** COMPLETE giảm xuống 8. SYS09 và SYS16 chuyển sang PARTIAL.
- **Tắt tìm kiếm bổ sung:** COMPLETE giảm xuống 9. SYS13 chuyển sang PARTIAL.

Như vậy mỗi cơ chế đều có tác dụng đúng như thiết kế trong môi trường giả lập. Nhóm chưa đo được các cơ chế này giúp mô hình thật tốt lên bao nhiêu.

## 6.7. Các lần chạy thật đầu tiên

Trong các lần thử đầu tiên, một caption (SYS02) đạt COMPLETE với Coordinator và Creative. SYS09 dừng ở PARTIAL vì kết quả của Coordinator không qua kiểm tra, kể cả sau khi sửa. Khi thử riêng từng agent, Research chỉ xong một phần, Strategy xin hỗ trợ, Risk & Cost yêu cầu sửa và Creative hoàn thành. Các lần này dùng mã nguồn và cấu hình khác nhau nên nhóm không dùng để so sánh.

Ngày 13/12/2026, nhóm chạy hai tình huống bằng cấu hình Agentic.

**Bảng 6.6. Kết quả chạy thử với Groq.**

| Đợt | SYS02 | SYS09 | Yêu cầu | Lượt có số liệu | Token ghi nhận |
|---|---|---|---|---|---|
| 1 | PARTIAL | PARTIAL | 12 | 11/12 | 44.888 |
| 2 | COMPLETE | PARTIAL | 9 | 9/9 | 33.910 |

Ở đợt 1, Creative viết lại thông tin thay vì trích đúng câu trong bản nháp. Có lần mô hình còn đề xuất ảnh dù người dùng chỉ cần caption. SYS09 bị giới hạn tốc độ (HTTP 429). Sang đợt 2, nhóm sửa prompt và tăng thời gian nghỉ giữa các lần gọi. SYS02 hoàn thành, còn SYS09 dừng sau ba lần tìm không thấy nguồn. Nhóm thay đổi nhiều thứ cùng lúc nên không kết luận được thay đổi nào giúp cải thiện.

Khi chạy SYS09 với nguồn giả lập lần đầu, một số chữ tiếng Việt trong dữ liệu bị thay bằng dấu hỏi. Lần chạy đó dùng 12 yêu cầu và 56.703 token. Nhóm bỏ kết quả này khỏi phần so sánh và thêm bước kiểm tra chữ tiếng Việt trước khi gửi.

Nhật ký cũng cho thấy hai lỗi điều phối. Ở Static, Strategy và Cost chờ lẫn nhau nên Engine phải dừng. Ở Agentic, Risk & Cost gửi yêu cầu sửa cho chính nó thay vì cho Strategy. Nhóm đã thêm kiểm tra cho cả hai trường hợp.

## 6.8. Đợt Gemini đầu tiên

**Bảng 6.7. Kết quả đợt Gemini đầu tiên.**

| Cấu hình | PARTIAL | WAITING | Yêu cầu | Lần sửa | Token | HTTP (giây) |
|---|---|---|---|---|---|---|
| Single | 6 | 0 | 20 | 1 | 37.156 | 64,20 |
| Static | 0 | 6 | 6 | 0 | 16.880 | 23,78 |
| Agentic | 1 | 5 | 13 | 2 | 50.477 | 51,60 |

Cả 18 lượt đều có câu trả lời nhưng không lượt nào đạt COMPLETE: 7 lượt PARTIAL và 11 lượt WAITING. Tổng cộng có 39 yêu cầu và 104.513 token.

Static tốn ít token nhất vì cả sáu lượt đều dừng lại để hỏi. Agentic tốn nhiều nhất, nhưng riêng SYS11 đã chiếm 33.660 trong 50.477 token (66,7%).

Ở SYS09, Single chia luôn 5 triệu đồng dù chưa có đủ báo giá, còn Static và Agentic hỏi thêm thông tin. Ở SYS11, Agentic dẫn nguồn E1 cho đề xuất quảng cáo chi phí thấp, trong khi E1 chỉ nói quán có trang mạng xã hội và một nhân viên viết bài hằng tuần. Lỗi này cho thấy mã nguồn đúng chưa đủ, người đọc vẫn phải xem nội dung nguồn.

Codex chấm 18 câu trả lời theo 11 tiêu chí. Trong 198 ô có 131 ô có điểm; 67 ô bị bỏ vì thiếu căn cứ hoặc không áp dụng.

**Bảng 6.8. Điểm AI trung bình. Số trong ngoặc là số tình huống có điểm ở cả ba cấu hình.**

| Tiêu chí | Single | Static | Agentic |
|---|---|---|---|
| Chất lượng quyết định | 1,33 (6) | 0,83 (6) | 1,00 (6) |
| Căn cứ dữ kiện | 0,50 (2) | 1,50 (2) | 1,50 (2) |
| Tuân thủ ràng buộc | 2,00 (6) | 1,83 (6) | 1,83 (6) |

Codex cũng tham gia viết code và biết trước kết quả, nên điểm này chỉ để tham khảo. Ở SYS16, cả Static và Agentic chỉ trả lời "Không có." khi người dùng đổi ngân sách. Tiêu chí căn cứ dữ kiện chỉ có hai tình huống đủ điểm, quá ít để xếp hạng.

## 6.9. Đợt Supervisor v2

Đợt này chạy ngày 16/12/2026 với Gemini, trên cùng sáu tình huống của đợt đầu.

[[chart:supervisor]]

**Bảng 6.9. Tài nguyên và mức hoàn thành của đợt Supervisor v2.**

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

## 6.10. Người chấm đợt Supervisor v2

Hai thành viên chấm 18 câu trả lời theo 11 tiêu chí, tổng cộng 396 ô. Có 391 ô đạt 2 điểm, 2 ô đạt 1 điểm, không có ô 0 điểm và 3 ô N/A. Như vậy 99,5% số điểm hợp lệ là điểm tối đa. Hai người trùng điểm ở 193 trong 195 cặp (99,0%), độ lệch trung bình là 0,010 điểm.

**Bảng 6.10. Kết quả chấm vòng một.**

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

**Bảng 6.11. Mức đồng ý của vòng chấm lại.**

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

- **RQ1 (chất lượng):** Trên 8 tình huống của thực nghiệm chính, một agent ít lỗi hơn năm agent (37 so với 66). Nhóm chưa có kết quả tương tự cho Static, vì cấu hình này chỉ có trong các đợt thử ban đầu.
- **RQ2 (hỗ trợ và sửa):** Các cơ chế có tác dụng khi chạy giả lập. Với mô hình thật, vòng sửa chỉ xuất hiện ở 4 trên 24 lượt và 1 lượt hoàn thành, nên chưa thấy lợi ích rõ. Nhóm cũng chưa đo riêng được tác dụng của vòng sửa.
- **RQ3 (chi phí):** Năm agent tốn tiền, thời gian và số yêu cầu gấp khoảng ba lần một agent. Lỗi hay gặp là không ra được câu trả lời, giao việc thiếu và dừng khi chưa xong.

## 6.12. Các lỗi trong đợt Supervisor v2

Trong 44 lần gọi đầu tiên của các bước, 16 lần phải sửa: 9 lần sửa thành công và 7 lần vẫn lỗi. Tính cả lần sửa, có 23 kết quả không qua kiểm tra.

[[chart:errors]]

Lỗi nhiều nhất là sai quy tắc nội dung mà code kiểm tra (16). Các lỗi khác là không khớp ngữ cảnh (3), sai mẫu JSON (2) và không chuyển đổi được quyết định (2). Dữ liệu thô của đợt chạy này không còn trong kho mã nguồn, nên nhóm chưa tìm được nguyên nhân gốc của từng lỗi.

## 6.13. Kiểm thử phần mềm và lỗi đã sửa

**Bảng 6.12. Kết quả kiểm thử qua các mốc.**

| Mốc | Mã nguồn | Bài kiểm thử đạt | Nhóm việc kiểm tra |
|---|---|---|---|
| Ghép phần của ba thành viên | `7d4d2b3` | 971 + 4 bài con | 22/22 |
| Sửa lỗi ngân sách 0 đồng | `0ba602f` và bản sửa | 984 + 4 bài con | 22/22 |
| Sửa thông báo lỗi | `4e9be3b` | 1014 + 4 bài con | 22/22 |
| Bản demo hiện tại | `522a513` | 1212 + 4 bài con | 22/22 |

**Lỗi ngân sách 0 đồng.** Khi thử trên trình duyệt, nhóm nhập ngân sách 5 triệu, đổi còn 2 triệu, rồi nhập "0 đồng". Hệ thống lại lấy mức 5 triệu cũ. Nguyên nhân là code chỉ nhận ra số có chữ "triệu" hoặc "tr", nên bỏ qua "0 đồng". Các bài kiểm thử trước đó không phát hiện vì chúng truyền sẵn con số vào. Nhóm đã sửa và thêm bài kiểm thử bằng câu tiếng Việt thật. Lỗi này cho thấy kiểm thử đạt hết vẫn chưa chắc ứng dụng đúng.

**Thông báo lỗi gây hiểu nhầm.** Ở SYS09, dịch vụ trả lỗi HTTP 400 khi sửa kết quả, nhưng ứng dụng lại bảo người dùng kiểm tra cấu hình API. Nhóm đã sửa để thông báo đúng loại lỗi. Nguyên nhân của lỗi 400 vẫn chưa rõ vì nội dung lỗi không được lưu, và nhóm chưa chạy lại SYS09 với mô hình thật.

**Kiểm tra trên trình duyệt.** Ngày 24/12/2026, nhóm chạy lại bản demo bằng Chrome. Năm bản ghi và tám bước của kịch bản Mock đều đúng như mong đợi.
