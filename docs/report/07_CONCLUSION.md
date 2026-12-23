# Chương 7. Giới hạn, hướng phát triển và kết luận

## 7.1. Giới hạn và threats to validity

Phản hồi đúng cấu trúc, tham chiếu đúng mã nguồn hoặc giữ đúng trần ngân sách vẫn có thể tư vấn kém. Điểm AI giúp xác định các trường hợp cần kiểm tra. Với RQ1, ở vòng đầu hai người chấm trùng điểm ở 193 trong 195 cặp, nhưng cả hai đều đánh giá cao cả ba thông báo lỗi. Vòng chấm lại trên ba tiêu chí chính đã phân biệt được phản hồi lỗi, với κ từ 0,42 đến 0,67. Khi bỏ năm phản hồi chấm theo quy tắc, κ chỉ còn 0,28–0,40. Với 18 phản hồi và chưa hòa giải bất đồng, điểm này chỉ dùng để mô tả, không dùng để xếp hạng.

Internal validity: fixtures được viết để kích hoạt cơ chế, vì vậy kết quả ablation có yếu tố thiết kế sẵn. Các agents dùng chung model có thể mắc lỗi tương quan. Matched caps chỉ cân bằng trần tài nguyên; độ dài prompt, số tokens thực và số repairs có thể khác. Thứ tự live runner cố định có thể bị ảnh hưởng bởi quota/time effects.

External validity: 16 case tổng hợp và một development holdout nhỏ không đại diện doanh nghiệp thực. Chưa có đánh giá bởi chủ quán, đo hiệu quả chiến dịch hoặc dữ liệu đa ngành. Nguồn local trong pilot không chứng minh truy cập web thật. Nhãn held-out không tạo tính blind khi tác giả đã biết case.

Giới hạn kết luận nằm ở cỡ mẫu nhỏ, mỗi tổ hợp chỉ chạy một lần và điểm chấm tập trung ở mức tối đa. Khi một cấu hình dừng để hỏi thêm, nó tiêu thụ ít tài nguyên hơn nhưng chưa giải quyết trọn vẹn yêu cầu. So sánh số token cần xét cả trạng thái kết thúc và nội dung được trả về.

Các lần chạy live của bản demo CaféCrew (mục 3.13, 7.4) chỉ là quan sát nhỏ: vài cuộc trò chuyện trên một mô hình, trên mã khác runtime đã đo, và bốn câu trả lời thật được chọn làm ví dụ minh họa theo một quy tắc ghi sẵn. Chúng không phải dữ liệu thực nghiệm, không thay đổi số liệu nào ở Chương 6, và vẫn còn các lỗi nội dung được liệt kê ở mục 7.4.

## 7.2. Hướng phát triển

Hai thành viên nên rà lại ba phản hồi báo lỗi, thống nhất cách dùng mức 0 và N/A, rồi lưu riêng mọi điều chỉnh để đối chiếu với phiếu ban đầu. Vòng thực nghiệm tiếp theo nên cung cấp câu trả lời chuẩn hóa cho câu hỏi làm rõ, sau đó đo tổng chi phí đến khi có đề xuất. Cần lặp lại từng ca để kiểm tra độ ổn định.

Về kỹ thuật, cần xác minh quy trình phối hợp của năm agent khi dùng LLM thật, bao gồm yêu cầu hỗ trợ, sửa phương án và đánh giá lại. Nhóm cần kiểm tra độ mới của nguồn công khai và mức độ từng nguồn hỗ trợ kết luận, đồng thời bổ sung dữ liệu độc lập từ người dùng.

## 7.3. Kết luận

Đồ án cung cấp một prototype tư vấn marketing với năm vai trò logic, điều phối có giới hạn, typed state và risk-aware review. Ma trận offline kiểm tra được hành vi hỗ trợ, sửa phương án và dừng trong các tình huống có kiểm soát. Đây là bằng chứng về cơ chế phần mềm.

Đợt Supervisor v2 cho thấy 9 trong 16 lần sửa giúp phản hồi vượt qua kiểm tra, nhưng 7 lượt vẫn dừng sớm. Nhóm cần ưu tiên phân tích các lỗi ở bước điều phối và bàn giao trước khi tăng ngân sách gọi mô hình. Hai lần chạy trên cùng bộ tình huống dùng mã nguồn khác nhau và không có lần lặp độc lập trong mỗi đợt. Chưa đủ bằng chứng để quy thay đổi cho riêng Supervisor hoặc kết luận kiến trúc nào tạo ra quyết định tốt hơn.


## 7.4. Trạng thái bàn giao release candidate

**Cập nhật 23/12/2026, tối.** Bản demo là CaféCrew (mục 3.13), runtime `522a513`, có cây mã giống `684f011` (bản lần 9 `7f0b12c` cộng bốn bản ghi ví dụ). Bản này khác các runtime đã đo trong thực nghiệm (thực nghiệm C trên `9061450`, gate finalization trên `4e9be3b`) và khác `303e64a`, bản dùng cho quan sát live chiều 23/12. Số liệu ở Chương 6, các bảng và điểm chấm của người giữ nguyên. Gate offline trên runtime này cùng bản cập nhật tài liệu: 292 test mục tiêu đạt; toàn bộ 1212 tests + 4 subtests đạt; ma trận 22/22 jobs đạt; 0 truy cập mạng ngoài; tài sản được bảo vệ khớp hash; Python 3.14.7. Không có live API call trong lần kiểm này.

Độ tin cậy live, quan sát nhỏ trên Groq `openai/gpt-oss-120b` cùng Tavily, không phải kết quả thực nghiệm và không so sánh với Chương 6:

- Lần 6–7 (một kịch bản quán cà phê muối, chiều 23/12): trên bản `19d5275`, 3/3 lượt chạy đủ năm agent nhưng cả ba kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần. Một biến thể sửa sau đó chỉ đạt 2/3 lượt đủ năm agent nên đã được hoàn tác (`docs/final-integration/evidence-final/live-cafecrew-20261223/`).
- Lần 9 (năm yêu cầu khác nhau, bản `7f0b12c`): gpt-oss-120b đạt mọi kiểm tra tự động ở 4/5 yêu cầu (caption; kế hoạch 0 đồng ở Đà Lạt; đánh giá phương án thuê KOL; hỏi lại khi thiếu số liệu). Yêu cầu trà sữa nhiều bước vẫn hỏi lại khi đã đủ số liệu, ở cả lần đầu lẫn lần chạy lại. Bốn câu trả lời thật được chọn làm ví dụ minh họa theo quy tắc ghi trong `docs/final-integration/evidence-final/live-queries/README.md`; yêu cầu trà sữa không có ví dụ.
- Lần 10 (chỉ yêu cầu trà sữa, hai cuộc trò chuyện): một bản vá thử (`b165fa1`) làm mất lỗi đếm tổng hai lần, lỗi lộ giá vốn/ngân sách trong caption và câu hỏi lại về giá vốn/giá bán, nhưng lượt cuối của cả hai cuộc đều dừng ở PARTIAL trong khi lần 9 là COMPLETE. Theo quy tắc đặt trước, bản vá đã được hoàn tác (`522a513`); vì vậy các lỗi của lần 9 dưới đây vẫn được coi là còn mở.

Báo cáo đầy đủ của lần 7–10 được lưu nguyên văn cạnh các bản ghi (`live-queries/README-runs.md`).

Chấm lại của người: đã có cho ba tiêu chí chính (mục 6.10.1, Bảng 6.8), κ 0,42–0,67. Bước hòa giải bất đồng và việc chấm lại tám tiêu chí phụ chưa làm.

Các điểm còn mở của bản demo (danh sách đầy đủ ở `docs/final-integration/KNOWN_ISSUES.md`):

- Yêu cầu nhiều bước có thể hỏi lại số liệu người dùng đã cho (lần 9: hỏi lại giá vốn và giá bán dù tin nhắn đã ghi), và có lúc ghép một ghi chú nội bộ thành câu hỏi sai ngữ pháp.
- Khoản chi của Strategy có thể bị Creative chép lại với tên khác và bị cộng hai lần; một lần chạy ở lần 9 vì vậy ghi sai "Tổng chi đang vượt ngân sách" (8,4 triệu so với trần 12 triệu) và lượt thành PARTIAL.
- Caption có thể để lộ giá vốn, ngân sách hoặc một câu tiếng Anh thừa.
- Khi giảm ngân sách, model có thể đưa các khoản phải trả tiền về 0 đ thay vì phân bổ lại, và để dư phần lớn ngân sách.
- Trong một lần chạy, điều kiện của Risk & Cost gợi ý "khuyến mãi nhỏ" và "thêm nhân viên" dù người dùng đã nêu ngân sách 0 đồng và chỉ có hai người; phần rủi ro thường chung chung, không dùng số của tin nhắn.
- Mô hình so sánh `qwen/qwen3.8-27b` có lượt Strategy không chọn phương án nên Risk & Cost bị chặn, và có văn bản lẫn chữ nước ngoài; đây là một lý do không chọn nó.
- Các điểm cũ vẫn mở: phần nghiên cứu live thường chỉ hoàn thành một phần; Creative có thể bị bộ kiểm tra từ chối (`claim_span`, `user_fact_provenance`); Risk & Cost có thể vẫn kết luận REVISION_REQUIRED sau một vòng sửa; bản ghi dự phòng chiều 23/12 có kết quả PARTIAL, giảm giá cho 40 ly mỗi ngày (bằng số khách hiện nay) và một ngưỡng phi thực tế 0,5 khách mỗi lượt bấm.

**Snapshot 23/12/2026, chiều (giữ nguyên để đối chiếu).** Bản demo là CaféCrew (mục 3.13), runtime `303e64a`, có cây mã giống `19d5275`. Bản này khác các runtime đã đo trong thực nghiệm: thực nghiệm C chạy trên `9061450`, gate finalization chạy trên `4e9be3b`. Số liệu ở Chương 6, các bảng và điểm chấm của người giữ nguyên. Gate offline sau khi hợp nhất bản demo: 258 test mục tiêu đạt; toàn bộ 1178 tests + 4 subtests đạt; ma trận 22/22 jobs đạt; 0 truy cập mạng ngoài; tài sản được bảo vệ khớp hash; Python 3.14.7. Không có truy cập mạng ngoài và không có live API call trong lần kiểm này.

Quan sát live nhỏ trên một kịch bản (Groq `openai/gpt-oss-120b` cùng Tavily, 23/12/2026): trên bản demo đã chốt, 3/3 lượt chạy đủ cả năm agent nhưng cả ba đều kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần, và hai trong ba lượt phải hỏi lại người dùng một lần trước khi đi tiếp. Một biến thể sửa sau đó chỉ đạt 2/3 lượt đủ năm agent (Creative bị bộ kiểm tra từ chối hai lần trong một lượt), nên đã được hoàn tác. Đây không phải kết quả thực nghiệm và không được so sánh với Chương 6. Bản ghi và báo cáo nằm trong `docs/final-integration/evidence-final/live-cafecrew-20261223/`.

Chấm lại của người: đã có cho ba tiêu chí chính (mục 6.10.1, Bảng 6.8), κ 0,42–0,67. Bước hòa giải bất đồng và việc chấm lại tám tiêu chí phụ chưa làm.

Các điểm còn mở của bản demo: phần nghiên cứu live thường chỉ hoàn thành một phần; Creative có thể bị bộ kiểm tra từ chối (`claim_span`, `user_fact_provenance`); Risk & Cost có thể vẫn kết luận REVISION_REQUIRED sau một vòng sửa; bản ghi dự phòng có kết quả PARTIAL, giảm giá cho 40 ly mỗi ngày (bằng số khách hiện nay) và một ngưỡng phi thực tế 0,5 khách mỗi lượt bấm. Danh sách đầy đủ ở `docs/final-integration/KNOWN_ISSUES.md`.

**Snapshot 17/12/2026 (giữ nguyên để đối chiếu).** Tính đến 17/12/2026, runtime của candidate là `4e9be3b`. So với bản dùng cho thực nghiệm live ở Chương 6, candidate bổ sung chặn ngân sách theo literal rõ ràng (`7486671`) và thông báo lỗi Coordinator theo đúng loại lỗi (`4e9be3b`). Gate offline gần nhất chạy lại sau khi chỉ đổi timeout của Streamlit AppTest trong `tests/test_supervisor_ui.py`, không đổi runtime. Kết quả: 1014 tests và 4 subtests đạt, ma trận 22/22 jobs đạt, không có truy cập mạng ngoài, tài sản được bảo vệ khớp hash, Python 3.14.7. Đây là bằng chứng về cơ chế phần mềm ở chế độ Mock, không phải điểm chất lượng tư vấn.

Ở chế độ Mock, ứng dụng đã được diễn tập từ một bản clone mới: cài đặt từ requirements, chạy caption, kế hoạch 5 triệu, đổi còn 2 triệu, ngân sách 0 đồng, tải trace JSON và ảnh PNG trong trình duyệt. Deck đã render bằng LibreOffice Impress 24.2.7 mà không vỡ layout; PowerPoint chưa được kiểm. Kết quả live trong báo cáo vẫn là bằng chứng trên runtime `9061450` với Gemini 3.1 Flash-Lite, khác candidate; nhóm không gọi thêm API ở giai đoạn hoàn thiện.

Các điểm còn mở:

- Lượt “Đổi ngân sách còn 2 triệu và lập kế hoạch” trong Mock vẫn sinh ảnh, vì router Mock lịch sử kế thừa yêu cầu poster của lượt trước. Ngân sách 2 triệu, phân bổ 1,6 triệu và review mới vẫn đúng. Lỗi này được ghi trong KNOWN_ISSUES, chưa sửa.
- SYS09 chưa chạy lại live. Nguyên nhân lỗi HTTP 400 ở bước repair chưa xác định; bản sửa chỉ làm thông báo trung thực hơn, outcome vẫn PARTIAL.
- Đã chấm lại ba tiêu chí chính (mục 6.10.1): κ 0,42–0,67, mức trung bình đến khá. Còn thiếu bước hòa giải bất đồng, nhất là chất lượng quyết định và phản hồi `1a0199`, và chưa chấm lại tám tiêu chí phụ.
- Raw experiment archive gốc của Task C không có trong repository (NOT_AVAILABLE); nhóm không dựng artifacts thay thế.
- Merge vào main và nghiệm thu cuối thuộc về nhóm/người dùng. Không có kết luận Agentic tốt hơn Single/Static.

Vòng chấm lại nên giữ phiếu cũ, tạo phiếu phiên bản mới, yêu cầu người chấm đọc từng output cùng query/context và ghi trích dẫn cho điểm. Hiệu chỉnh trước cách chấm ba output chỉ báo lỗi: mức 0 cho tiêu chí có thể đánh giá nhưng không đáp ứng, N/A khi thực sự không áp dụng/không đủ căn cứ. Hai người chấm độc lập trước khi xem cấu hình/trace, sau đó đối chiếu bất đồng và ghi riêng adjudication. Không thay điểm người bằng điểm Codex. Vòng primary2 đã thực hiện phần chấm độc lập cho ba tiêu chí chính. Quy tắc cho phản hồi lỗi và phản hồi hỏi lại được thống nhất sau khi chấm, nên lần sau cần chốt trước. Bước adjudication vẫn còn mở.


## 7.5. Quyết định bàn giao bảo thủ

Báo cáo, hình và presentation được hoàn tất trên bằng chứng hiện có. Lỗi budget=0 của Mock browser đã được sửa tối thiểu và xác minh qua natural-language regressions,canonical matrix mới và browser round-trip. Raw archive thiếu vẫn mở. Human re-evaluation đã có cho ba tiêu chí chính nhưng chưa hòa giải bất đồng;người dùng/ChatGPT giữ quyết định nghiệm thu. Không cần gọi thêm model chỉ để cải thiện kết quả. Phân tích causal/quality ranking vẫn cần protocol và human evaluation đáng tin nếu nhóm muốn đưa ra claim mạnh hơn. Có thể dùng tài liệu hiện tại để trình bày nghiên cứu bảo thủ, nhưng chưa tuyên bố human acceptance hay tuân thủ các quy định nộp chưa được cung cấp.
