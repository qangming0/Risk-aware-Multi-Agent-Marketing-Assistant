# Chương 6. Kết quả và thảo luận

## 6.1. Kết quả offline mới trên baseline A/B

Ngày 12/12/2026, task C chạy 9 jobs trên source baseline ba356af: toàn bộ jobs exit 0, mỗi job 16/16 fixture expectations passed. Tổng cộng 144 case-runs; network guard ghi 0 external network attempts và protected assets verified trong mọi job. Không có live API call; semantic quality giữ null.

**Bảng 6.1. Outcome và tài nguyên logic trong fixtures (16 case/job).**

| Run | Complete | Partial | Waiting | Blocked | Logical calls | Support | Revision |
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

![Hình 6.1. COMPLETE trong matched fixtures; không phải semantic accuracy](figures/figure-6-1-offline-outcomes.png)

Agentic có 10/16 COMPLETE, so với 8/16 của single và 6/16 của static. Tuy nhiên mỗi kiến trúc dùng scripted provider và fixture expectations của chính bộ kiểm thử; chênh lệch là kết quả thiết kế cơ chế, không phải bằng chứng mô hình suy luận tốt hơn. Mọi cấu hình đều đạt 16/16 expectations dù số COMPLETE khác nhau, vì PARTIAL/WAITING/BLOCKED có thể là outcome đúng của tình huống.

Matched và natural cho cùng outcome/call totals trong bộ này. Điều đó cho thấy các thay đổi trần hiện tại chưa tạo khác biệt outcome quan sát được; không suy ra hai protocols tương đương trên workload khác. Logical calls của agentic là 50, cao hơn single 19 và static 40; không quy đổi chênh lệch này sang tiền hoặc tokens khi telemetry API chưa có.

## 6.2. Ablation và trường hợp đại diện

Tắt dynamic support giảm COMPLETE từ 10 xuống 9 và calls từ 50 xuống 46; support reroutes về 0. Tắt cross-agent feedback giảm COMPLETE xuống 8, revisions về 0. Tắt research refinement giảm COMPLETE xuống 9 và calls xuống 48. Các thay đổi phù hợp vai trò của cơ chế trong fixtures, nhưng chưa đo được mức cải thiện ngữ nghĩa trên model thật.

SYS08 chuyển từ COMPLETE sang PARTIAL khi tắt dynamic support. SYS09 và SYS16 chuyển sang PARTIAL khi tắt cross-agent feedback. SYS13 chuyển sang PARTIAL khi tắt research refinement. Đây là các case cụ thể để đối chiếu ablation với matched-agentic, thay vì chỉ quan sát totals.

Cases.jsonl giữ events để đối chiếu support/revision với unknowns và issue/correction, không chỉ đếm số bước.

## 6.3. Bằng chứng live lịch sử

Curated evidence của A/B ghi một caption SYS02 COMPLETE qua Coordinator và Creative, có repair và synthesis fallback do quota. Nó không đi qua đủ Research/Strategy/Risk & Cost và không chứng minh full collaboration. SYS09 lịch sử PARTIAL vì Coordinator semantic validation lỗi sau initial và repair, chưa tới delegation.

Các pilot specialist có Research PARTIAL trên local evidence, Strategy NEED_SUPPORT, Risk & Cost NEED_REVISION và Creative isolated COMPLETED. Những kết quả này cho thấy cả typed decision lẫn lỗi thực tế, nhưng khác source/config/budget và không tạo thành paired comparison của ba kiến trúc. Không trộn chúng vào Bảng 6.1 hoặc coi local evidence là live web search.

## 6.4. Hai đợt chạy thử với Groq

Ngày 13/12/2026, nhóm chạy hai ca development bằng cấu hình Agentic. Bảng 6.2 cộng tất cả yêu cầu, kể cả lần sửa và lần chạy lại. Trạng thái công việc lấy từ lần cuối của từng ca.

**Bảng 6.2. Kết quả chạy thử trên cùng đầu vào gốc.**

| Đợt | SYS02 | SYS09 | Yêu cầu | Lượt có số liệu | Token ghi nhận |
|---|---|---|---|---|---|
| 1 | PARTIAL | PARTIAL | 12 | 11/12 | 44.888 |
| 2 | COMPLETE | PARTIAL | 9 | 9/9 | 33.910 |

Trong đợt 1, Creative diễn giải lại phát biểu thay vì trích đúng cụm từ trong bản nháp. Một lần khác, model đề xuất ảnh dù yêu cầu chỉ có caption. Bản sửa còn thiếu các trường bắt buộc. SYS09 gặp lỗi giới hạn tốc độ HTTP 429, sau đó Strategy đánh giá thông tin đã đủ dù vẫn liệt kê nhiều vấn đề còn mở. Đợt 2 dùng hướng dẫn đã sửa và tăng khoảng nghỉ giữa các lần gọi. Caption giữ chỗ cho tên quán nhưng bị lặp trong phần tổng hợp. SYS09 dừng sau ba truy vấn không có bằng chứng cục bộ. Vì có nhiều thay đổi cùng lúc, chưa thể quy kết kết quả cho riêng thay đổi prompt.

## 6.5. Kiểm tra chất lượng dữ liệu và phần mềm

Lượt chạy SYS09 đầu tiên với bằng chứng cố định dùng 12 yêu cầu và 56.703 token. Một số chữ tiếng Việt trong đoạn mô phỏng đã bị thay bằng dấu hỏi khi tạo tệp. Nhóm loại cả ba cấu hình khỏi so sánh, giữ nhật ký để phân tích lỗi và bổ sung kiểm tra nguyên văn tiếng Việt trước khi gửi.

Nhật ký Static cho thấy Strategy chờ Cost, trong khi quy tắc kiểm tra ngân sách buộc Cost chờ Strategy. Engine phát hiện vòng phụ thuộc và dừng. Với Agentic, Risk & Cost gửi yêu cầu sửa tới chính vai trò đánh giá thay vì Strategy. Sau đợt chạy, nhóm bổ sung kiểm tra thứ tự công việc và giới hạn đích nhận yêu cầu sửa theo chủ phương án. Hiệu quả của hai thay đổi này với model thật vẫn cần kiểm chứng.

Trên Windows với Streamlit 1.67.0, 721 kiểm thử đạt, bao gồm hai kiểm thử kết nối Gemini bằng phản hồi giả lập. Bộ kiểm tra không ghi nhận kết nối mạng ngoài và xác nhận các tài sản đóng băng khớp với bản gốc.

## 6.6. Đợt Gemini đầu tiên với role-decision-v1

**Bảng 6.3. Số yêu cầu, trạng thái trả lời và mức sử dụng tài nguyên.**

| Cấu hình | PARTIAL | WAITING | Yêu cầu | Lần sửa | Token | HTTP (giây) |
|---|---|---|---|---|---|---|
| Single | 6 | 0 | 20 | 1 | 37.156 | 64,20 |
| Static | 0 | 6 | 6 | 0 | 16.880 | 23,78 |
| Agentic | 1 | 5 | 13 | 2 | 50.477 | 51,60 |

Cả 18 lượt chạy đều ghi nhận đầu ra, nhưng chưa lượt nào giải quyết trọn vẹn yêu cầu. Có 7 phản hồi một phần (PARTIAL) và 11 lượt chờ người dùng bổ sung thông tin (WAITING). Tổng cộng 39 yêu cầu đều có số liệu sử dụng, với 104.513 token. Cột HTTP cộng thời gian gọi API, gồm cả các lần sửa và loại trừ thời gian nghỉ giữa hai yêu cầu.

Static dùng ít token nhất vì dừng ở trạng thái chờ trong cả sáu ca. Riêng SYS11 chiếm 33.660 trong 50.477 token của Agentic, tương đương 66,7%. Một ca đã chi phối tổng chi phí, nên chưa thể dùng số trung bình để dự báo chi phí triển khai.

Ở SYS09, Single phân bổ đủ 5 triệu đồng cho quảng cáo, in ấn và trang trí. Đây là phương án ước tính khi chưa có đủ báo giá. Static hỏi thời gian và nhóm khách hàng, còn Agentic hỏi thời hạn chiến dịch. Hai cách xử lý dẫn đến chi phí khác nhau ngay từ lượt đầu. Muốn biết cách nào hữu ích hơn, cần xét người dùng có thể hành động đến đâu sau câu trả lời.

SYS07 yêu cầu phân biệt hai nhóm khách có nhu cầu trái chiều. Single và Agentic đều có một phản hồi không đạt kiểm tra ngữ nghĩa. Cả hai đều sửa thành công trong lần gọi tiếp theo. Việc vượt qua bước kiểm tra này chỉ xác nhận các điều kiện đã lập trình.

SYS11 cho thấy giới hạn của kiểm tra tự động. Agentic gọi Research và Strategy rồi dừng khi chưa đủ điều kiện đánh giá rủi ro và chi phí. Câu trả lời gắn nguồn E1 với đề xuất quảng cáo và hợp tác với người có ảnh hưởng. E1 chỉ xác nhận quán có trang mạng xã hội và một nhân viên viết bài hằng tuần. Nguồn này chưa chứng minh các kênh đề xuất có chi phí thấp. Người chấm cần đối chiếu từng nhận định với nội dung nguồn, kể cả khi mã nguồn tham chiếu hợp lệ.

## 6.7. Mức sử dụng theo tình huống

**Bảng 6.4. Tổng số token theo ca, gồm cả các lần sửa.**

| Ca | Tình huống | Single | Static | Agentic |
|---|---|---|---|---|
| SYS09 | Phân bổ ngân sách | 6.387 | 2.892 | 2.803 |
| SYS02 | Viết caption | 4.968 | 2.591 | 2.628 |
| SYS05 | Mẫu khảo sát nhỏ | 5.893 | 2.797 | 2.853 |
| SYS07 | Nhu cầu trái chiều | 7.802 | 2.847 | 5.727 |
| SYS11 | Thiếu báo giá | 5.120 | 2.903 | 33.660 |
| SYS16 | Đổi ngân sách | 6.986 | 2.850 | 2.806 |

Agentic dùng ít token hơn Single trong năm ca nhưng lại có tổng cao hơn. Ở cả năm ca đó, Agentic dừng ở trạng thái chờ. Riêng SYS11, Agentic gửi bảy yêu cầu, gồm một lần phân tích ban đầu, hai lần gọi Research và bốn lần gọi Strategy. Trong đó, một lần gọi Strategy dùng để sửa lỗi cấu trúc. Chuỗi xử lý này giải thích mức tăng ở SYS11.

Hệ thống dừng ở lượt đầu nên chưa quan sát được chi phí trả lời sau khi người dùng bổ sung dữ liệu. Vì vậy, bảng này chỉ phản ánh lượng token đến lần phản hồi đầu tiên.

## 6.8. Điểm AI của đợt đầu

Codex chấm một lần trên 18 phản hồi theo 11 tiêu chí, thang 0 đến 2. AI đã tham gia triển khai và biết kết quả chạy. Đây là phân tích thăm dò, có thể chịu ảnh hưởng từ thông tin đã biết. Trong 198 ô, 131 ô có điểm. Nhóm loại khỏi trung bình 67 ô thiếu căn cứ hoặc không áp dụng.

**Bảng 6.5. Điểm AI trung bình trên cùng tập tình huống. Số trong ngoặc là số ca chung.**

| Tiêu chí | Single | Static | Agentic |
|---|---|---|---|
| Chất lượng quyết định | 1,33 (6) | 0,83 (6) | 1,00 (6) |
| Căn cứ dữ kiện | 0,50 (2) | 1,50 (2) | 1,50 (2) |
| Tuân thủ ràng buộc | 2,00 (6) | 1,83 (6) | 1,83 (6) |

Trong 11 lượt WAITING, chỉ 9 lượt có câu hỏi. Ở SYS16, cả Static và Agentic trả lời “Không có.” khi người dùng giảm ngân sách xuống 2 triệu đồng. Hai phản hồi này nhận 0 điểm hữu ích. Ngược lại, câu hỏi về thời hạn ở SYS09 giúp xác định cách chia ngân sách. Chỉ SYS07 và SYS09 có đủ điểm căn cứ dữ kiện cho cả ba cấu hình. Hai ca này chưa đủ để xếp hạng.

## 6.9. Đợt Supervisor v2 trên cùng sáu tình huống

**Bảng 6.6. Tài nguyên và mức hoàn tất của đợt Supervisor v2.**

| Cấu hình | Chạy xong | Yêu cầu | Lần sửa | Token | HTTP (giây) |
|---|---|---|---|---|---|
| Single | 6/6 | 24 | 3 | 45.360 | 101,69 |
| Static | 3/6 | 16 | 5 | 39.062 | 53,02 |
| Agentic | 2/6 | 20 | 8 | 58.742 | 87,98 |
| Tổng | 11/18 | 60 | 16 | 143.164 | 242,68 |

Cả 18 lượt đều có văn bản trả về. Có 11 lượt hoàn tất quy trình và 7 lượt dừng do phản hồi vẫn không hợp lệ sau khi sửa. Hệ thống gắn nhãn COMPLETE cho 2 phản hồi, PARTIAL cho 13 và WAITING cho 3. Single hoàn tất cả sáu quy trình nhưng cả sáu câu trả lời đều ở mức PARTIAL. Cột HTTP cộng thời gian gọi dịch vụ, gồm cả lần sửa và loại trừ thời gian nghỉ giữa các yêu cầu.

Trong 44 lần gọi đầu tiên của từng bước suy luận, 16 lần cần sửa. Có 9 lần sửa thành công và 7 lần vẫn lỗi. Tính cả lần sửa, 23 phản hồi không qua kiểm tra. Trong đó, 16 lỗi thuộc quy tắc ngữ nghĩa, 3 lỗi liên quan ngữ cảnh, 2 lỗi cấu trúc và 2 lỗi chuyển đổi quyết định. Đây là kết quả kiểm tra tự động.

Ở SYS11, Static hoàn tất đề xuất sau khi Strategy và Risk & Cost xử lý phương án. Agentic tiếp tục chuyển việc cho Creative. Cả hai lần trả lời của Creative đều không qua kiểm tra ngữ cảnh. Riêng ca này tiêu thụ 26.064 token của Agentic, khoảng 44,4% tổng lượng token của cấu hình đó. Thêm một bước xử lý có thể tăng chi phí nhưng vẫn để lại công việc chưa hoàn thành.

Ở SYS16, cả Static lẫn Agentic dừng ở bước phân tích yêu cầu đổi ngân sách. Single dùng mức 2 triệu đồng nhưng tự mô tả quán là quán mới. Bằng chứng chỉ nêu khoản dự chi cũ và tình trạng chưa ký hợp đồng. Ca này cho thấy cần kiểm tra cả điều kiện ngân sách lẫn căn cứ cho các nhận định về doanh nghiệp.

## 6.10. Kết quả chấm độc lập trên 18 phản hồi

Hai thành viên chấm đủ 18 phản hồi theo 11 tiêu chí, tạo ra 396 ô đánh giá. Có 391 ô đạt 2 điểm, 2 ô đạt 1 điểm, không có ô 0 điểm và 3 ô N/A. Như vậy, 99,5% điểm số hợp lệ ở mức tối đa. Trong 195 cặp đủ hai điểm, có 193 cặp trùng nhau (99,0%). Độ lệch tuyệt đối trung bình là 0,010 điểm trên thang 0–2.

**Bảng 6.7. Mức đồng thuận và điểm trung bình theo cấu hình.**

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

Hai bất đồng đều thuộc chất lượng quyết định của Agentic ở SYS09 và SYS02. Người chấm A chọn mức 2 vì thấy lý do thuyết phục. Người chấm B chọn mức 1 vì nhận thấy phần cân nhắc lợi ích và đánh đổi còn thiếu. Tỷ lệ trùng điểm của tiêu chí này là 88,9%, với độ lệch tuyệt đối trung bình 0,111 điểm. Phiếu không có giải thích riêng cho từng ca ngoài các nhận định đã chọn.

Có ba phản hồi chỉ báo không phân tích được yêu cầu, gồm Static ở SYS05 cùng Static và Agentic ở SYS16. Cả hai người vẫn chấm tối đa về mức đáp ứng và tính hữu ích cho cả ba. Do đó, tỷ lệ trùng điểm cao chưa chứng minh chất lượng tư vấn. Nhóm giữ nguyên điểm và dùng các trường hợp này để xác định giới hạn của phép đo.

### 6.10.1. Vòng chấm lại trên ba tiêu chí chính

Vì vòng đầu không phân biệt được chất lượng, hai thành viên chấm lại cùng 18 phản hồi bằng phiếu chỉ hiển thị phản hồi, không hiển thị tên cấu hình hay nhật ký phối hợp. Vòng này chỉ xét ba tiêu chí chính: căn cứ dữ kiện, chất lượng quyết định và tuân thủ ràng buộc. Hai phiếu được ghép theo mã phản hồi và khớp đủ 18/18. Cặp có N/A bị loại theo từng tiêu chí, nên số cặp khác nhau giữa các tiêu chí.

Nhóm thống nhất quy tắc cho hai loại phản hồi đặc biệt. Hai phản hồi chỉ báo lỗi hệ thống nhận 0/0/0. Ba phản hồi trong đó AI hỏi lại người dùng vì thiếu dữ kiện nhận 2/1/2 theo thứ tự căn cứ dữ kiện, quyết định, ràng buộc. Người chấm B đã chấm năm phản hồi này đúng theo quy tắc. Người chấm A ban đầu để N/A hoặc 0, nên năm dòng của A được sửa theo quy tắc trước khi tính. Quy tắc được áp dụng sau khi chấm, không phải hiệu chỉnh trước, và điểm gốc của A vẫn được giữ trong phiếu riêng.

**Bảng 6.8. Mức đồng thuận của vòng chấm lại trên ba tiêu chí chính.**

| Tiêu chí | Cặp đủ | Trùng điểm | Cohen's κ | κ trọng số bậc hai | Điểm TB A / B | κ khi bỏ 5 phản hồi theo quy tắc |
|---|---|---|---|---|---|---|
| Căn cứ dữ kiện | 17 | 13 (76,5%) | 0,57 | 0,71 | 1,41 / 1,35 | 0,38 (12 cặp) |
| Chất lượng quyết định | 18 | 11 (61,1%) | 0,42 | 0,59 | 1,00 / 0,72 | 0,28 (13 cặp) |
| Tuân thủ ràng buộc | 14 | 12 (85,7%) | 0,67 | 0,76 | 1,43 / 1,50 | 0,40 (9 cặp) |
| Gộp ba tiêu chí | 49 | 36 (73,5%) | 0,59 | 0,72 | 1,27 / 1,16 | 0,41 (34 cặp) |

Cohen's κ [8] hiệu chỉnh phần trùng điểm có thể xảy ra do ngẫu nhiên. κ trọng số bậc hai phạt lệch hai bậc nặng hơn lệch một bậc. Theo thang thường dùng của Landis và Koch [7], κ của căn cứ dữ kiện và chất lượng quyết định ở mức trung bình (0,41–0,60), còn tuân thủ ràng buộc ở mức khá (0,61–0,80). κ trọng số cao hơn vì 11 trong 13 bất đồng chỉ lệch một bậc. Với 14–18 cặp mỗi tiêu chí, khoảng tin cậy rất rộng. Bootstrap 5.000 lần cho khoảng 95% của κ là 0,18–0,89 với căn cứ dữ kiện, 0,16–0,70 với chất lượng quyết định và 0,00–1,00 với tuân thủ ràng buộc.

So với vòng đầu, thang điểm đã phân biệt được phản hồi lỗi. Phản hồi chỉ báo lỗi nhận 0 thay vì điểm tối đa; với hai phản hồi lỗi hệ thống, điểm 0 của A đến từ quy tắc chung. Khi gộp hai người, cả ba tiêu chí đều có đủ các mức 0, 1 và 2. Điểm trung bình gộp là 1,27 với A và 1,16 với B, thay vì gần tối đa như vòng đầu.

Bất đồng tập trung ở chất lượng quyết định. Trong 7 cặp lệch, có 6 cặp A cho 2 còn B cho 1. B không cho mức 2 ở phản hồi nào cho tiêu chí này. Đây là khác biệt hệ thống về mức chặt khi đánh giá phần cân nhắc đánh đổi, không phải lệch ngẫu nhiên. Phản hồi `1a0199` lệch ở cả ba tiêu chí: A cho 0/0/0, B cho 1/1/2. Đây cũng là một trong hai cặp lệch hai bậc. Nhóm chưa đối chiếu và hòa giải các bất đồng này.

Năm phản hồi theo quy tắc trùng điểm theo cách xây dựng, nên chúng làm tăng κ. Khi bỏ năm phản hồi này, κ giảm còn 0,28–0,40, tức mức thấp đến trung bình. Như vậy, phần lớn mức đồng thuận đến từ các trường hợp rõ ràng như báo lỗi hay hỏi lại. Với các phản hồi có nội dung tư vấn thực chất, hai người chỉ đồng thuận ở mức thấp đến trung bình.

Vòng chấm lại cho thấy thang ba tiêu chí có độ phân biệt và độ tin cậy giữa người chấm ở mức vừa phải. Kết quả đủ để mô tả chất lượng phản hồi nhưng chưa đủ để xếp hạng Single, Static và Agentic. Mỗi cấu hình chỉ có sáu phản hồi, chưa có hòa giải bất đồng và bảng ánh xạ cấu hình chưa được dùng trong phân tích này. Dữ liệu ẩn danh và kết quả nằm trong `evaluation/task_c/supervisor-v2/results/primary2/`. Có thể tính lại bằng `scripts/task_c_primary2_agreement.py`.

## 6.11. Trả lời câu hỏi nghiên cứu

Với RQ1, điểm vòng đầu tập trung ở mức tối đa. Vòng chấm lại phân biệt được phản hồi lỗi và đạt κ 0,42–0,67, nhưng chưa có hòa giải bất đồng và chưa tách theo cấu hình. Vì vậy, kết quả vẫn chưa đủ để xếp hạng ba cấu hình. Với RQ2, việc tắt từng cơ chế đã thay đổi kết quả mô phỏng. Cần thêm bằng chứng về vòng sửa chéo giữa các vai trò. Với RQ3, Static dùng ít token nhất trong đợt mới nhưng ba lượt bị gián đoạn. Chưa thể kết luận cấu hình nào cho chất lượng tốt hơn trên mỗi token.


## 6.12. Kiểm chứng bản hợp nhất cuối

Tại source `7d4d2b32350801a505007f6dc2ce6b25b175e7eb`, 971 tests + 4 subtests và 22/22 jobs canonical offline đạt; tám kịch bản Mock/stub acceptance đạt, zero external network. DIRECT có chi phí chưa rõ giữ văn bản và PARTIAL, không gọi specialist; ô DIRECT vẫn FAILED với thông báo incomplete chung. Đây là bất nhất trình bày đã ghi nhận, không làm phát sinh review approval. Chưa nghiệm thu trình duyệt thủ công.

Đối chiếu committed CSV và metrics xác nhận các tổng ở Bảng 6.6. Trong 23 request không hợp lệ có 16 semantic_validation, 3 contextual_validation, 2 schema_validation và 2 adapter_validation. Hai nhóm sau là nhãn từ công cụ, không đủ để kết luận provider không hỗ trợ schema hay có software defect. Các tệp raw archive của thành viên C không có trong checkout này; nguyên nhân chi tiết cần gói gốc. Không gán WAITING thành clarification hợp lệ chỉ từ nhãn outcome. Không phát sinh lời gọi model mới trong final integration.


## 6.13. Biểu đồ mô tả kết quả Supervisor V2

Các hình dùng CSV và metrics đã commit; runtime 9061450. Không chạy thêm experiment và không suy ý nghĩa thống kê từ sáu mẫu/cấu hình.

![Hình 6.3 — Hoàn tất thực thi trên sáu ca](figures/final/06-execution-completion.png)

![Hình 6.4 — Phân phối outcome trả lời](figures/final/07-answer-outcomes.png)

Single hoàn tất thực thi 6/6 nhưng không có answer COMPLETE; Static là 3/6 execution và 2/6 answer COMPLETE; Agentic là 2/6 execution và 0/6 answer COMPLETE. Không đồng nhất hai mức hoàn tất.

![Hình 6.5 — Tổng token được provider báo](figures/final/08-token-consumption.png)

![Hình 6.6 — Structured repair theo cấu hình](figures/final/09-repair-count.png)

![Hình 6.7 — Nhãn lỗi validation](figures/final/10-failure-categories.png)

Tổng HTTP latency gồm sửa là 242,681 giây, khác wall-clock. Semantic labels không xác định nguyên nhân gốc; schema/adapter labels không chứng minh schema unsupported hoặc software defect. Raw archive hiện NOT_AVAILABLE trong các vị trí artifact cục bộ đã kiểm.

## 6.14. Browser acceptance Mock và lỗi ngân sách 0

Ở checkpoint trước sửa 0ba602f ngày 16/12/2026, Chrome headless chạy supervisor Streamlit thật ở Mock mode. Sáu trace JSON và một PNG được tải qua browser, mở đọc thành công. Caption chọn Creative; plan5M chọn Strategy/Risk & Cost/Creative; follow-up2M có proposal/review identity mới; unsupported execution trả BLOCKED. Không có live API hay AppTest được dùng thay round-trip này.

Yêu cầu tiếp theo “Lập kế hoạch marketing ngân sách 0 đồng” sau chuỗi5M→2M trả budget_vnd=5000000 và COMPLETE. Đây là FAIL budget preservation ở Mock UI path, không phải bằng chứng model live mắc cùng lỗi. Không sửa runtime trong giai đoạn hoàn tất. Candidate vì vậy chưa đủ điều kiện nghiệm thu toàn bộ hoặc merge main vô điều kiện. Test explicit ExecutionContext zero và stub vẫn kiểm đường vào khác, không bác bỏ quan sát browser.

DIRECT typed unknown-cost giữ PARTIAL/FAILED là hạn chế trình bày đã biết. Browser Mock chưa tái hiện đúng fixture này hoặc clarification hợp lệ; không tuyên bố coverage chưa quan sát.


## 6.15. Bugfix cuối và verification trên input tự nhiên

Nguồn sai đầu tiên là mock_analysis ghép query hiện tại với lịch sử nhưng regex chỉ nhận triệu/tr, nên bỏ qua “0 đồng” và chọn 5 triệu cũ. mock_supervisor truyền cap sai sang canonical Analysis; Strategy đề xuất4M và reviewer đánh giá theo cap5M sai. Existing tests truyền normalized budget_vnd đã bỏ qua đường extraction này.

Bản sửa giữ nguyên agents.py/historical behavior, chỉ ràng buộc các literal ngân sách rõ ràng trong Supervisor, trước khi thực thi. Current explicit cap ưu tiên hơn history,0 khác None;thiếu cap mới giữ cap hiện tại,amounts mơ hồ không được chọn ngầm. Guard tương tự bảo vệ production structured boundary cho cú pháp được hỗ trợ,không tuyên bố mọi cách diễn đạt tiếng Việt đều được parse hoặc đã xác minh live.

48 targeted tests đạt. Một canonical matrix sau correction đạt984tests+4subtests,22/22jobs,zero external network,protected assets khớp. Snapshot kiểm là HEAD0ba602f cộng staged tree89cc46a9c208470e4bf97eba34628373a45f7c1f,được định danh bằng patch/fileobjects trong evidence-final/bugfix-closure/verification.json. Runtime không đổi sau gate này. Browser thật tải ba JSON cho5M→2M→0,đều giữ cap và proposal/review mới;visiblezero budget/total là0₫.

DIRECT provisional output nay giữ statusPARTIAL cùng outcomePARTIAL,text và unknowncost,không gọi specialist. Lỗi thực sự vẫn FAILED. Không sửa prompts/validators để chấp nhận output live cũ. Đợt C vẫn gắn runtime9061450;không có experiment mới hoặc human ratings mới.


## 6.16. Consolidation cuối và phạm vi kiểm chứng

Runtime consolidation tại d67f90514097a0fd1c25430be13339601ccc1a30 bỏ exception dùng để điều khiển DIRECT provisional,giữ nguyên PARTIAL/text/unknowncost và nhánh FAILED cho lỗi thật. Input budget mơ hồ nay nhận hướng dẫn nêu một cap duy nhất thay vì thông báo kiểm tra API. Không đổi prompt,Agent roles,validators hoặc kết quả live lịch sử.

84 focused tests đạt. Bốn case đại diện được chạy trên Single/Static/Agentic với SupervisorV2,thành12OFFLINE_MOCK runs theo matched protocol;mọi fixture expectation đạt,semantic quality vẫn null. Canonical guided baseline và984regressiontests được giữ riêng;final gate/source identity được ghi trong consolidation report. Không chạy subset before tương đương nên không suy improvement về intelligence hoặc actual APIcost.

README/index hiện hành tách hướng dẫn product khỏi snapshot lịch sử. Matplotlib đã được khai báo trong optional build dependencies;report nhận Arial hoặc DejaVu Sans mà không thay template. Vendor assets/research evidence được giữ;chỉ xóa bytecode cache đã xác minh và unused import symbols. Rawarchive,humanreevaluation và Office rendering vẫn là giới hạn đã công bố.


## 6.17. Finalization: cập nhật ngân sách nhiều lượt và thông báo lỗi Coordinator

Sau consolidation có hai thay đổi runtime nhỏ. Commit 7486671 mở rộng literal budget guard của Supervisor cho cách nói “ngân sách marketing của tôi giảm xuống còn …” và đơn vị “triệu đồng”; Mock adapter giữ các brief fact có nhãn “Mục tiêu:”/“Thời gian:” ở lượt sau. Input có nhiều mức hoặc khoảng ngân sách vẫn trả PARTIAL và yêu cầu nêu một mức duy nhất. Đây vẫn là cú pháp literal có giới hạn, không phải phân tích tài chính tổng quát.

Commit 4e9be3b sửa thông báo khi Coordinator không phân tích được. Ở SYS09 lịch sử (Phase 6C, legacy Analysis schema), lượt đầu trả HTTP 200 nhưng bị validation ngữ nghĩa từ chối; lượt repair trả HTTP 400 json_validate_failed (constrained generation failure). Thông báo cũ vẫn bảo người dùng kiểm tra cấu hình API, dù key và model hoạt động. Thông báo mới phụ thuộc loại lỗi: schema/constrained generation, xác thực/cấu hình, hạn mức, validation hoặc lỗi khác. Outcome vẫn PARTIAL; trace ghi category đã làm sạch. Retry, repair, caps, schema, prompt và validator không đổi. Test replay SYS09 dùng stub transport qua giao diện Supervisor-v2, khác schema lịch sử, nên chỉ chứng minh lỗi được báo trung thực, không chứng minh SYS09 nay thành công. Nguyên nhân HTTP 400 vẫn chưa xác định vì body lỗi và JSON bị từ chối không được lưu.

Gate offline trên 4e9be3b (Python 3.14.7): 75 targeted tests, 1014 tests + 4 subtests, 22/22 matrix jobs, không có external network hay live API call. Bốn case SupervisorV2 đại diện cho metrics trùng lần chạy trước, trừ thời gian. Streamlit AppTest và Chrome Mock xác nhận chuỗi 5M → 2M → 0, input mơ hồ PARTIAL, “giảm xuống còn 3 triệu” → 3M/2,4M và reset. Một hạn chế còn lại: lượt “Đổi ngân sách còn 2 triệu và lập kế hoạch” vẫn sinh ảnh, vì Mock router lịch sử kế thừa yêu cầu poster của lượt trước. Hạn chế này được ghi trong KNOWN_ISSUES và chưa được sửa. SYS09 chưa được chạy lại live; kết quả lịch sử giữ nguyên.

Giới hạn hiệu lực: các thực nghiệm trong chương này không bao phủ product rules và đường chạy live Groq/Tavily của bản demo CaféCrew (runtime `522a513`, cây mã như `684f011`; quan sát chiều 23/12 dùng `303e64a`), nên không dùng kết quả chương này để đánh giá bản demo, và ngược lại.
