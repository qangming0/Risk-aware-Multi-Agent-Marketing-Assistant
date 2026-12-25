# Lỗi đã biết

## 24/12/2026: lỗi của cách năm agent thấy trong thực nghiệm chính (`83cd552`)

Nguồn: [thực nghiệm 48 lượt](../../evaluation/threeway/README.md). Chưa sửa.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Bộ kiểm tra từ chối câu trả lời thẳng của Coordinator | K754, K729 (giảm giá 25%): nội dung tính đúng nhưng bị từ chối 2 lần, trace chỉ ghi `value_error` | Ghi rõ lý do từ chối, tìm nguyên nhân |
| Chuỗi rỗng trong `constraints` làm hỏng Risk & Cost | K135 | Cân nhắc bỏ qua phần tử rỗng |
| Groq HTTP 400 `json_validate_failed` ở Strategy | K472, lượt giảm ngân sách | Ghi nhận |
| Câu cần so sánh phương án nhưng câu trả lời chỉ có phần rủi ro | Cả 3 lượt tình huống 4 và 3 lượt tình huống 6 | Xem lại cách Coordinator giao việc |
| Risk & Cost lặp lại ý của kế hoạch cũ | K885, dù đã sửa ở `5fcd60c` | Ghi nhận |

## 23/12/2026, tối: lỗi live còn mở trên bản demo (runtime `522a513`, cây mã = `684f011`)

Quan sát nhỏ trên năm yêu cầu với Groq `openai/gpt-oss-120b`, không phải benchmark. Bản vá thử ở lần 10 (`b165fa1`) đã bị hoàn tác bằng `522a513`, nên mọi lỗi lần 9 dưới đây vẫn được coi là còn mở trên bản demo.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Hỏi lại số liệu đã có | Lần 9, yêu cầu 3 (trà sữa): lần chạy lại hỏi giá vốn và giá bán dù tin nhắn đã ghi; lần đầu hỏi chi phí kênh. Qwen hỏi giá bánh mì và giá in | Không demo Live yêu cầu 3; yêu cầu này không có bản ghi ví dụ |
| Câu hỏi ghép sai ngữ pháp | "Bạn có thông tin về chưa xác minh Mục tiêu tăng số đơn cụ thể …" (gpt-oss yêu cầu 3 lượt 1). Lần 10 có dạng khác: "phương án ngân sách chưa có chi phí được cấu trúc" | Ghi nhận |
| Khoản chi bị cộng hai lần | Creative chép khoản chi của Strategy với tên khác; known_total_vnd 16.800.000 cho kế hoạch 8.400.000, nên câu trả lời ghi sai "Tổng chi đang vượt ngân sách" và lượt thành PARTIAL (một lần chạy). Lần chạy lại: 8.000.000 cho kế hoạch 4.000.000 (vẫn trong trần) | Ghi nhận; bản vá lần 10 đã hoàn tác |
| Caption lộ số nội bộ | "nguyên liệu chỉ 15.000 đồng!"; lần chạy lại: "Giá vốn mỗi ly 15.000 đồng … Ngân sách chiến dịch tối đa 12 triệu đồng", kèm câu tiếng Anh thừa | Ghi nhận |
| Giảm ngân sách bằng cách đưa khoản trả tiền về 0 đ | "Tạo video TikTok/Instagram (20 video x 0 đ)" trong khi người làm vẫn là freelancer; kế hoạch để dư phần lớn ngân sách | Ghi nhận |
| Rủi ro chung chung; điều kiện phá giới hạn đã nêu | Rủi ro không dùng số của tin nhắn (yêu cầu 2, 3); điều kiện lặp nguyên văn cách giảm rủi ro. Yêu cầu 2 lần đầu: điều kiện gợi ý "khuyến mãi nhỏ" và "thêm nhân viên" dù ngân sách 0 đồng và chỉ có hai người | Bản ghi yêu cầu 2 lấy từ lần chạy lại, không có lỗi này |
| Qwen (mô hình không được chọn) | Strategy trả nhiều phương án mà không chọn nên Risk & Cost bị chặn; văn bản lẫn chữ nước ngoài | Không dùng Qwen khi demo |
| Kiểm tra tự động của script | "không chi vào thứ người dùng cấm" báo KHÔNG ĐẠT khi kế hoạch không có dòng chi; `agent_failed` không ghi agent "valid" nhưng không xong việc | Chỉ ảnh hưởng script quan sát, không ảnh hưởng app |
| Lần 10 (đã hoàn tác, không còn trên bản demo) | Lượt đổi ngân sách thành PARTIAL; caption có khối "Thông tin quán"; lộ quy tắc 90% ("10.8M hoặc 12M"); dòng tóm tắt "Mới xong một phần" gây hiểu sai | Chỉ ghi lại |


## 23/12/2026: bản demo CaféCrew (runtime `303e64a`, cây mã = `19d5275`)

Đây là quan sát nhỏ trên một kịch bản, không phải benchmark.

| Issue | Evidence/state | Follow-up |
|---|---|---|
| Research live thường chỉ hoàn thành một phần | Run 6: cả 3/3 lượt đầy đủ PARTIAL, chủ yếu do nghiên cứu PARTIAL | Không sửa trước buổi bảo vệ; nói rõ khi demo |
| Creative bị bộ kiểm tra từ chối | Câu trả lời đầu của Creative thường sai `claim_span`; ở run 7 (bản đã hoàn tác), một lượt bị từ chối cả lần sửa (`user_fact_provenance`) nên thiếu Creative | Giữ validator; không nới lỏng |
| Risk & Cost vẫn REVISION_REQUIRED sau một vòng sửa | Run 7, lượt 2 và 3 (bản đã hoàn tác); run 6 có verdict INSUFFICIENT_INFORMATION ở một lượt | Kết quả PARTIAL được giữ nguyên, không chạy lại |
| Bản ghi dự phòng có điểm yếu nội dung | `best-live-trace-run6-run3.json`: kết quả PARTIAL; giảm giá cho 40 ly mỗi ngày, bằng số khách hiện nay; ngưỡng phi thực tế 0,5 khách mỗi lượt bấm | Luôn nói ba điểm này khi mở bản ghi |
| Hỏi lại số liệu đã có, dự báo chưa ai biết, điều kiện lặp, giảm giá 20% ghi 0 đ | Run 6 (bản đã chốt). Bản sửa `64aed4d` nhắm vào các lỗi này nhưng đã bị hoàn tác | Ghi nhận, không sửa trong bản đã chốt |
| Mock: trả lời "không có số liệu" làm các lượt ngân sách sau hỏi lại | Kiểm offline với `Engine(product_rules=True)`: sau "không có số liệu", lượt 2 triệu lại WAITING | Demo trả lời bằng số |
| Lỗi cũ "lượt 2 triệu vẫn sinh ảnh" | Không xuất hiện trong giao diện `app_supervisor.py` (product rules chỉ tạo poster sau khi trả lời); vẫn còn trên CLI/Mock lịch sử | Ghi nhận |
| Slide ngân sách từng dùng ảnh giao diện cũ | Đã chụp lại ngày 24/12/2026 | Đã xong |

## Giới hạn chung

- SYS09 vẫn PARTIAL trong lần chạy live cũ: Groq trả HTTP 400 `json_validate_failed`, nguyên nhân chưa xác định và chưa chạy lại.
- Bộ đọc ngân sách chỉ hiểu cách viết số tiền rõ ràng. Câu mơ hồ được giữ ở PARTIAL.
- Kiểm tra nguồn chỉ xác nhận mã nguồn trích dẫn có thật, không chứng minh nội dung nguồn đúng hay còn mới.
- Mock và dữ liệu soạn sẵn chỉ kiểm tra phần mềm, không chứng minh chất lượng của AI.
