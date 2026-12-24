# Nhật ký kỹ thuật và các snapshot cũ của báo cáo

Các mục dưới đây được chuyển nguyên văn từ báo cáo tại commit `0c37904` khi báo cáo được viết lại cho gọn (24/12/2026). Đây là ghi chép lịch sử: số mục là số cũ, và câu "chưa có đánh giá lại của con người" ở mục 5.8 cũ đã lỗi thời (xem mục 6.10.1 của báo cáo).

<!-- nguồn: docs/report/05_METHODOLOGY.md tại 0c37904 -->

## 5.7. Kiểm chứng release candidate cuối

Bản hợp nhất A/B/C được kiểm tại commit `7d4d2b32350801a505007f6dc2ce6b25b175e7eb`, gồm sửa DIRECT và evidence-review sau 9061450. Canonical offline matrix chạy một lần: 971 tests và 4 subtests đạt, 22/22 jobs đạt, không có external network và protected assets khớp manifest. Tám kịch bản acceptance Mock/structured-stub đạt; UI dùng AppTest, không phải manual browser acceptance. Các kết quả này kiểm implementation, không là một lần thực nghiệm LLM mới. Đợt Supervisor v2 của C vẫn dùng runtime 9061450; không gán kết quả live cũ cho source release candidate.

<!-- nguồn: docs/report/05_METHODOLOGY.md tại 0c37904 -->

## 5.8. Đối chiếu cấu hình và audit đánh giá

![Hình 5.1 — Single, Static và Agentic trong đợt C](../report/figures/final/05-configurations.png)

Matched comparison có sáu mẫu mỗi cấu hình, một lần chạy mỗi mẫu; cùng trần không có nghĩa cùng chi phí thực. Đợt này giữ local simulated evidence, không đo chất lượng web mới. File human-summary.json loại N/A theo từng dimension: paired scores có 195 cặp, còn common-case denominator giữa ba cấu hình là 4 cho intent, 5 cho feasibility và 6 cho các dimension khác. Không dùng mọi 18 phản hồi làm mẫu số chất lượng chung.

Audit cuối giữ nguyên 391 điểm tối đa và ba output chỉ báo lỗi. Nhóm đã chuẩn bị phiếu response-only mới, hướng dẫn 0/N/A và calibration; chưa có đánh giá lại của con người. Phiếu không bao gồm cấu hình/trace/điểm cũ nhưng nội dung vẫn có thể làm lộ vai trò. Không tạo điểm AI thay thế.

<!-- nguồn: docs/report/06_RESULTS_DISCUSSION.md tại 0c37904 -->

## 6.12. Kiểm chứng bản hợp nhất cuối

Tại source `7d4d2b32350801a505007f6dc2ce6b25b175e7eb`, 971 tests + 4 subtests và 22/22 jobs canonical offline đạt; tám kịch bản Mock/stub acceptance đạt, zero external network. DIRECT có chi phí chưa rõ giữ văn bản và PARTIAL, không gọi specialist; ô DIRECT vẫn FAILED với thông báo incomplete chung. Đây là bất nhất trình bày đã ghi nhận, không làm phát sinh review approval. Chưa nghiệm thu trình duyệt thủ công.

Đối chiếu committed CSV và metrics xác nhận các tổng ở Bảng 6.6. Trong 23 request không hợp lệ có 16 semantic_validation, 3 contextual_validation, 2 schema_validation và 2 adapter_validation. Hai nhóm sau là nhãn từ công cụ, không đủ để kết luận provider không hỗ trợ schema hay có software defect. Các tệp raw archive của thành viên C không có trong checkout này; nguyên nhân chi tiết cần gói gốc. Không gán WAITING thành clarification hợp lệ chỉ từ nhãn outcome. Không phát sinh lời gọi model mới trong final integration.

<!-- nguồn: docs/report/06_RESULTS_DISCUSSION.md tại 0c37904 -->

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

<!-- nguồn: docs/report/07_CONCLUSION.md tại 0c37904 -->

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

