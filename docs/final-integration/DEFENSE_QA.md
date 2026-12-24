# Câu hỏi bảo vệ — 47 câu

Các trả lời dưới đây bám evidence hiện có. Không thay human acceptance hoặc dữ liệu gốc.

> **Cập nhật 24/12/2026:** kết quả chính của báo cáo là thực nghiệm 48 lượt, xem câu 41–47 ở cuối. Các câu 10, 11, 13, 14, 18, 20, 24 và 26 nói về đợt thử 18 lượt ngày 16/12.

1. **Vì sao Multi-Agent thay Single-Agent?** Để phân tách nhiệm vụ, proposal, review và evidence handoff, giúp quan sát phối hợp. Đây là giả thuyết nghiên cứu; kết quả chưa chứng minh chất lượng tốt hơn Single.

2. **Vì sao năm Agent?** Năm vai trò tương ứng hiểu yêu cầu, tìm nguồn, xây phương án, phản biện và tạo nội dung. Không cần năm model hay năm process, cũng không bắt mọi yêu cầu dùng đủ năm vai trò.

3. **Scheduler Python có làm hệ thống mất tính agentic?** Model vẫn chọn task, phương án, support và critique theo ngữ nghĩa. Python giới hạn quyền, kiểm invariant và dừng vòng lặp; arithmetic không được gọi là intelligence.

4. **Coordinator mới khác bản lịch sử thế nào?** CoordinatorDecisionV2 chỉ liệt kê task được chọn, input source và nhu cầu evidence. Runtime tạo canonical graph. Analysis tám boxes và dependencies cũ được giữ riêng để tái lập baseline.

5. **Actual collaboration là gì?** Agent sau nhận và dùng sản phẩm thực tế của bước trước: evidence, proposal hoặc reviewer feedback. Stub tests kiểm được các đối tượng handoff; chúng không tự chứng minh cộng tác live thành công.

6. **Vì sao Risk & Cost độc lập?** Tách proposer khỏi reviewer để kiểm phương án và yêu cầu correction. Các vai trò có thể dùng cùng model, nên không độc lập thống kê và vẫn có thể mắc lỗi tương quan.

7. **Ngăn loop vô hạn thế nào?** Mỗi lượt có tối đa một Research support round, một revision/re-review và một structured repair cho mỗi logical call, cộng request/call/deadline caps. Khi chưa đủ căn cứ, trả PARTIAL hoặc WAITING.

8. **Xử lý hallucination thế nào?** Dùng typed contracts, evidence IDs, provenance/context guards, claim screening và unknowns. Những kiểm tra hữu hạn này không chứng minh toàn bộ prose đúng hoặc nguồn thực sự entail mọi claim.

9. **Khi budget đổi thì sao?** Browser Mock quan sát được 5M → 2M với allocation và review identity mới. Bản trước sửa lấy5M từ history khi query0đồng không được regex nhận. Supervisor literal guard đã sửa;natural-language test và browser xác nhận5M→2M→0. Chỉ các literal rõ ràng được hỗ trợ,không tuyên bố parser tiếng Việt tổng quát.

10. **Vì sao live thất bại?** Metrics ghi 23 invalid responses: 16 semantic, 3 contextual, 2 schema và 2 adapter validation. Raw archive chưa có cục bộ để xác định nguyên nhân sâu từng field.

11. **Single có đáng tin hơn trong experiment này?** Single có 6/6 execution-completed, Static 3/6, Agentic 2/6. Nhưng Single vẫn trả sáu PARTIAL, không có answer COMPLETE. Không suy chất lượng hoặc quan hệ nhân quả chung từ sáu ca.

12. **1212 bài kiểm thử đạt (bản demo `522a513`) có chứng minh AI thông minh không?** Không. Chúng kiểm contract, scheduling, guards và fixtures. Browser đã phát hiện gap input tự nhiên;bugfix thêm regression cho đường đó. Số test vẫn không là semantic quality score.

13. **Human evaluation có đáng tin?** Có 391/393 điểm hợp lệ ở mức tối đa và ba error-only outputs được chấm tối đa. Agreement cao không đảm bảo validity; cần calibration và chấm lại trước khi xếp hạng.

14. **Vì sao chưa kết luận Agentic superiority?** Cỡ mẫu nhỏ, case đã biết, mỗi tổ hợp chỉ chạy một lần, model dùng chung, confounds về thứ tự/tài nguyên và human scores thiếu độ phân biệt.

15. **Đóng góp chính là gì?** Compact supervisor, adapter theo role, independent review, bounded handoff/support/revision và evidence-preserving evaluation. Phân tích negative results cũng là đóng góp thực nghiệm trung thực.

16. **Nếu có thêm thời gian sẽ ưu tiên gì?** Lỗi Mock budget đã được sửa và kiểm chứng. Ưu tiên chuyển giao raw archive,Office deck review và calibrated human review. Live mới chỉ chạy nếu có mục tiêu khoa học, protocol và approval riêng.

17. **Execution completion khác answer completion thế nào?** Execution-completed là unit đã kết thúc quy trình. COMPLETE là answer đạt điều kiện runtime; cả hai đều không chứng nhận factuality hoặc hiệu quả chiến dịch.

18. **Có đo fresh web search không?** Đợt C dùng local simulated evidence. Historical Tavily retrieval được giữ riêng, không chứng minh độ mới hoặc chất lượng downstream của đợt này.

19. **Compact schema có giảm token không?** Có phép đo UTF-8 schema bytes nhỏ hơn, chưa có tokenizer savings được đo. Không chuyển phần trăm giảm bytes thành phần trăm giảm token hoặc chi phí.

20. **So sánh có công bằng không?** Cùng model, facts, evidence và ceilings giúp kiểm soát một phần. Single có interface khác theo kiến trúc; thứ tự cố định, shared case cap, prompt length và số bước vẫn là confounds.

21. **Research có thể bịa nguồn không?** Runtime chặn reference ID không tồn tại và một số grounding violations. Nguồn tồn tại không đủ chứng minh claim được nguồn hỗ trợ hoặc nguồn còn mới.

22. **Vì sao không review mọi thứ?** Role selection giúp tránh công việc không cần thiết. Material cost/risk cần independent review; caption đơn giản không cần ép Strategy. MVP ghi deferred rõ khi có nhiều review subjects.

23. **Unknown cost được xử lý thế nào?** Giữ None/UNKNOWN; không đổi thành zero và không approve affordability khi thiếu căn cứ. User proposal free text chưa parse được costs thì giữ kết luận có điều kiện/PARTIAL.

24. **Repair thành công bao nhiêu lần?** C ghi nhận 9/16 repairs vượt qua kiểm tra, 7 vẫn lỗi. Đây là kết quả validation, không phải quality score hoặc bằng chứng đầy đủ của cross-agent revision.

25. **Có thể kết luận provider không hỗ trợ schema không?** Không chỉ từ HTTP400 lịch sử hoặc schema_validation label. Cần exact request, response và diagnostic để phân biệt submission, generation và local validation.

26. **Có rerun để lấy kết quả đẹp không?** Completion không gọi API hoặc chạy experiment mới. C records giữ một attempt cho mỗi case/configuration; failed, PARTIAL và WAITING được bảo toàn.

27. **Final candidate đã được con người chấp nhận chưa?** Chưa. Browser automation và assistant PDF review không thay human approval. Zero-budget đã sửa;archive,re-evaluation và Office rendering vẫn là giới hạn cụ thể.

28. **Có thể nộp hoặc merge main chưa?** Tài liệu có thể trình bày nghiên cứu theo kết luận bảo thủ. Engineering bugfix đã qua gate;vẫn cần người dùng nghiệm thu; chưa được tự merge main hoặc tuyên bố tuân thủ quy định nộp chưa được cung cấp.

## Bổ sung 23/12/2026: bản demo CaféCrew

29. **Vì sao bản demo khác bản đã đo, và như vậy có trung thực không?** Bản demo là CaféCrew, runtime `522a513`, có cây mã giống `684f011` (bản lần 9 `7f0b12c` cộng bốn bản ghi ví dụ; quan sát chiều 23/12 dùng `303e64a`). Chương 6 đo trên `9061450` (thực nghiệm C) và `4e9be3b` (gate finalization). Nhóm nói rõ sự khác biệt này ở mọi nơi và không chuyển số liệu thực nghiệm sang bản demo. Bản demo thêm giao diện, product rules và đường chạy live Groq/Tavily, nên nó là một runtime khác, không phải bằng chứng cho Chương 6.

30. **Vì sao số tiền do Python tính?** Model dễ cộng sai hoặc viết lại số. Model chỉ đưa số lượng, đơn vị, đơn giá, phần trăm giảm và số ngày; `plan_numbers` tính từng khoản, tổng, lãi gộp mỗi ly và số ly cần bán thêm. Kế hoạch vượt ngân sách bị trả lại để sửa một lần. Phép tính đúng chỉ chứng minh số học theo giả định, không chứng minh giá thị trường hay hiệu quả chiến dịch.

31. **Product rules làm gì?** Đây là luật opt-in, chỉ bật cho `app_supervisor.py`. Khi thiếu giá vốn, giá bán hoặc số khách hiện nay, ứng dụng hỏi lại tối đa một lượt và hiện bản nháp kế hoạch chưa duyệt; poster chỉ được tạo sau khi người dùng trả lời. Các dự báo chưa ai biết trước được ghi thành việc cần đo khi chạy thử. CLI và các bộ đánh giá không bật luật này.

32. **Live và Mock khác nhau thế nào, chi phí API được kiểm soát ra sao?** Mock là chế độ kiểm thử offline, miễn phí, không phải AI thật (xem câu 35). Live gọi Groq (chữ) và Tavily (tìm kiếm). Mỗi lượt Live hiện chi phí dự kiến và tối đa. Phiên có giới hạn chi tiêu API riêng (`CAFECREW_SESSION_LIMIT_VND`), tách khỏi ngân sách marketing; lượt nào có thể vượt giới hạn thì không được gửi. Key chỉ nằm trong `.env` trên máy, không bao giờ hiện trên màn hình hay vào ZIP.

33. **"3/3 lượt đủ năm agent nhưng PARTIAL" nghĩa là gì, và không nghĩa là gì?** Trên bản demo đã chốt, ba lượt chạy thật trên cùng một kịch bản đều có đủ Coordinator, Research, Strategy, Risk & Cost và Creative. Cả ba kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần, và hai lượt phải hỏi lại người dùng một lần. Câu này không nói hệ thống ổn định nói chung, không nói kế hoạch đã được duyệt, và không phải kết quả thực nghiệm. Ba lượt trên một kịch bản là quá ít để kết luận.

34. **Vì sao biến thể `64aed4d` bị hoàn tác?** Nhóm đặt quy tắc trước khi chạy: chỉ giữ bản mới nếu cả ba lượt đầy đủ có đủ năm agent. Bản `64aed4d` sửa thêm nội dung (không hỏi lại số đã cho, tính tiền giảm giá, đánh dấu dự báo phi thực tế), nhưng chỉ đạt 2/3: ở một lượt, Creative bị bộ kiểm tra từ chối hai lần. Vì vậy nhóm hoàn tác bằng `303e64a`, đưa code về đúng `19d5275`, và ghi kết quả đó như một kết quả âm trong `evidence-final/live-cafecrew-20261223/README.md` (báo cáo đầy đủ: `REPORT-run7-64aed4d-reverted.md` cùng thư mục).

## Bổ sung 23/12/2026 (tối): Live trước, mô hình, ví dụ, bản ghi

35. **Vì sao demo mở đầu bằng Live, Mock chứng minh gì và không chứng minh gì?** Câu hỏi của hội đồng là agent có làm đúng việc không, và chỉ Live cho thấy điều đó. Mock không gọi model: câu nhận xét là câu mẫu có nhãn `[Mock]`, chỉ phép tính lãi gộp, hòa vốn, tổng chi lấy từ số người dùng nhập (`marketing_team/mock_demo.py`). Mock chứng minh luồng phần mềm, các cổng kiểm tra (hỏi lại khi thiếu số, chặn yêu cầu ngoài phạm vi, ngân sách mơ hồ thành PARTIAL) và số học. Nó không chứng minh agent suy luận tốt. Vì vậy Mock chỉ là đường kiểm thử offline và phương án cuối cùng.

36. **Vì sao chọn `openai/gpt-oss-120b` mà không phải `qwen/qwen3.8-27b`?** Quy tắc được đặt trước khi đọc câu trả lời: mô hình có agent lỗi ở nhiều yêu cầu hơn thì thua; nếu không, mô hình có nhiều câu CÓ hơn trên năm câu hỏi chấm thì thắng. Trên năm yêu cầu ở lần 9: gpt-oss-120b 17 câu CÓ, Qwen 16; đạt mọi kiểm tra tự động 4/5 so với 2/5; ở Qwen có 2 yêu cầu mà Strategy không chọn phương án nên Risk & Cost bị chặn. Tiền chữ Groq của Qwen gấp khoảng 5 lần (12.170 đ so với 2.279 đ cho cùng năm yêu cầu). Đây là một lần chọn mô hình trên năm yêu cầu, một lượt chấm không có người chấm độc lập, không phải benchmark.

37. **Bốn câu trả lời ví dụ được chọn thế nào?** Quy tắc ghi trong `evidence-final/live-queries/README.md`: với mỗi yêu cầu của mô hình được chọn, lấy cuộc trò chuyện không có agent lỗi, đạt mọi kiểm tra tự động, không có KHÔNG ở các câu (1) đúng yêu cầu, (3) giữ giới hạn, (5) phép tính, và có nhiều câu CÓ nhất. Mọi lần chạy, kể cả lần không đạt, đều được liệt kê kèm tiền. Các tệp chép nguyên văn. Chúng là ví dụ minh họa được chọn, không phải số liệu thực nghiệm, và không nằm trong Chương 6.

38. **Vì sao yêu cầu 3 (trà sữa, đổi ngân sách 12 → 4 triệu) không có ví dụ?** Ở lần 9, cả hai lần chạy đều không đạt kiểm tra "không hỏi lại khi đã đủ số liệu"; một lần còn ghi sai "Tổng chi đang vượt ngân sách" vì khoản chi bị cộng hai lần. Lần 10 thử một bản vá: hai cuộc trò chuyện không còn ba lỗi đếm tổng, lộ giá vốn trong caption và hỏi lại giá vốn, nhưng lượt cuối của cả hai đều PARTIAL trong khi lần 9 là COMPLETE. Theo quy tắc đặt trước, bản vá bị hoàn tác (`522a513`). Nhóm không chạy thêm để tìm một lần đẹp, nên yêu cầu này được ghi là điểm yếu đã biết và không dùng khi demo Live.

39. **"Bản ghi các lượt chạy AI thật" là gì?** Là trace JSON của các lượt Live đã chạy, lưu trong `evidence-final/live-cafecrew-20261223/` và `evidence-final/live-queries/`. Ứng dụng đọc lại và hiện câu trả lời như lúc chạy, có khung "Bản ghi một lượt chạy AI thật", không gọi API (`ui/recordings.py`). Khi dùng, người trình bày nói rõ đó là bản ghi. Bản ghi chiều 23/12 là PARTIAL, có giảm giá cho 40 ly mỗi ngày và một ngưỡng 0,5 khách mỗi lượt bấm.

40. **Các con số lần 9 có thể đưa vào Chương 6 không?** Không. Đó là quan sát nhỏ trên năm yêu cầu, chạy trên mã khác runtime đã đo, chỉ có một lượt chấm và không có người chấm độc lập. Chúng chỉ dùng để chọn mô hình, chọn ví dụ và nêu lỗi còn mở (mục 7.2).

## Bổ sung 24/12/2026: thực nghiệm chính

41. **Kết quả chính là gì?** Trên 8 tình huống, mỗi tình huống 3 lần, một agent có 37 lỗi, năm agent có 66 lỗi. Năm agent thắng 2, thua 6. Theo luật chốt trước khi chạy, một agent tốt hơn trong 8 tình huống này.

42. **Vậy đồ án làm năm agent để làm gì?** Mục tiêu là tìm hiểu các agent phối hợp thế nào, không phải chứng minh nhiều agent luôn thắng. Thực nghiệm chỉ ra chỗ hỏng cụ thể: 4 lượt không ra câu trả lời, giao việc thiếu ở câu thuê KOL, dừng khi chưa xong. Khoảng hai phần ba số câu có trả lời (30/44) chỉ mắc từ 0 đến 2 lỗi.

43. **Nhóm có sửa hệ thống để lấy kết quả đẹp không?** Nhóm sửa hai lỗi của cách năm agent sau khi chạy thử, trước khi khóa đề, và ghi rõ trong báo cáo. Hai chỗ sửa chỉ giúp cách năm agent, nhưng cách này vẫn thua. Sau khi khóa thì không sửa code, đề hay điểm.

44. **Nếu bỏ tình huống 5 thì sao?** Năm agent còn 51 lỗi, một agent còn 36 lỗi, nên vẫn cùng hướng. Đây chỉ là con số đọc kèm; luật đã khóa không cho bỏ tình huống nào.

45. **Một người chấm thì có tin được không?** Đây là hạn chế lớn. Phiếu giấu tên cách làm và có đáp án viết trước. AI (Claude) chấm lại cho tổng gần giống (35 và 64), nhưng chỉ trùng 119/187 mục (63,6%), κ 0,26. Vì vậy điểm từng mục chưa ổn định, và AI không phải người chấm thứ hai.

46. **Vì sao trước đây giảm từ 42 xuống 18 lượt?** Ngày 13/12 tài khoản Groq chỉ được 8.000 token mỗi phút, chạy thử bị chặn và nhiều kết quả phải sửa, nên nhóm thu gọn và chuyển sang Gemini. Đến 15/12 hạn mức đã là 250.000 token mỗi phút; đợt 16/12 vẫn giữ sáu tình huống để so với đợt đầu.

47. **Kết quả này có áp dụng cho bản demo không?** Không áp dụng trực tiếp. Thực nghiệm chạy trên `83cd552`, có thêm hai sửa lỗi so với bản demo `522a513`, và tắt tìm web.
