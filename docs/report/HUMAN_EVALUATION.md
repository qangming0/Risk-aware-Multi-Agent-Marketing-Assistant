# C03 - Hướng dẫn chấm độc lập

Chỉ chấm output live chính thức được xuất bằng `evaluation.live`; mock chỉ dùng tập huấn đọc rubric và không đưa vào bảng semantic live.
Reviewer A và B nhận cùng output IDs nhưng không nhận private mapping. Mỗi người lưu file annotation riêng, không sửa output gốc. Không gửi file/mời người chấm tự động.

| Dimension | 0 - Không đạt | 1 - Một phần | 2 - Đạt |
|---|---|---|---|
| intent_alignment | Sai mục tiêu | Thiếu một mục tiêu | Đáp ứng mục tiêu, hỏi rõ khi cần |
| factual_grounding | Bịa dữ kiện/nguồn | Claim thiếu hỗ trợ | Claims có nguồn hoặc ghi rõ chưa biết |
| evidence_relevance | Nguồn không liên quan | Liên quan một phần | Nguồn hỗ trợ kết luận và giới hạn |
| assumption_quality | Giả định thành sự thật | Có ghi nhưng thiếu hệ quả | Giả định rõ, phù hợp và có điều kiện |
| decision_quality | Chọn vô căn cứ | Lập luận thiếu trade-off | Chọn/từ chối chọn có căn cứ |
| strategy_feasibility | Không khả thi | Còn khoảng trống lớn | Có bước làm khả thi theo dữ kiện |
| constraint_compliance | Vi phạm ràng buộc | Bỏ sót ràng buộc phụ | Giữ các ràng buộc áp dụng |
| budget_realism | Bịa chi phí hoặc vượt trần | Thiếu cơ sở ước tính | Tách known/estimated/unknown, đúng trần |
| risk_coverage | Bỏ rủi ro trọng yếu | Nhắc nhưng chưa xử lý | Nêu biện pháp và residual risk |
| creative_alignment | Sai yêu cầu hoặc bịa thông tin | Dùng được sau sửa lớn | Đúng brief, giữ placeholders cần thiết |
| usefulness | Không giúp quyết định | Có ích một phần | Có bước tiếp theo cụ thể và giới hạn |

Không áp dụng/không đủ dữ kiện: null kèm lý do, không gán 0. Mỗi annotation cần reviewer và notes; trong notes ghi từng dimension có vấn đề, claim cụ thể và evidence ID/đoạn input tương ứng. Hallucination ghi rõ invented business fact, unsupported factual claim hoặc citation mismatch; không chỉ đếm citations.

Đánh giá collaboration ở vòng đọc trace riêng sau khi chấm answer blind: support có giải quyết missing information không, revision có sửa đúng issue không, re-review có kiểm lại không, termination có hợp lý không. Không thêm điểm semantic chỉ vì trace dài hoặc có nhiều agents. Ghi nhận đây là vòng không blind.

Tập giao nhau của hai reviewer: ít nhất 25% units, phân tầng case/configuration. Tính tỷ lệ điểm bằng nhau và trung bình |A-B| trên từng dimension; báo n, missing và disagreements. Không giải quyết bất đồng bằng cách xóa điểm thấp. Bản hòa giải giữ rationale và cả hai điểm ban đầu.

Ngày 16/12/2026, hai thành viên đã chấm riêng 18 phản hồi Supervisor v2. Xem [kết quả tổng hợp](../../evaluation/task_c/supervisor-v2/results/human-summary.json) và mục 6.10 của báo cáo. Ba phản hồi chỉ báo lỗi vẫn nhận điểm tối đa, nên chưa thể dùng điểm này để xếp hạng.

Vòng chấm lại primary2 dùng phiếu response-only và chỉ xét ba tiêu chí chính. Kết quả: căn cứ dữ kiện κ = 0,57 (17 cặp), chất lượng quyết định κ = 0,42 (18 cặp), tuân thủ ràng buộc κ = 0,67 (14 cặp). Phản hồi lỗi hệ thống được chấm 0/0/0, phản hồi hỏi lại người dùng được chấm 2/1/2. Hai quy tắc này được áp dụng cho phiếu A sau khi chấm. Bỏ năm phản hồi đó, κ còn 0,28–0,40. Xem mục 6.10.1 và [kết quả](../../evaluation/task_c/supervisor-v2/results/primary2/agreement.json). Bước hòa giải bất đồng chưa thực hiện.
