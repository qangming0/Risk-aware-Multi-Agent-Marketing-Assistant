# Task C trên bản tích hợp 9061450

Ngày 16/12/2026, nhóm kiểm tra ngoại tuyến bản tích hợp với giao diện điều phối `supervisor-v2`. [Kế hoạch dự kiến](candidate.json) chưa dùng quota. Chưa có kết quả thực nghiệm chính thức trên phiên bản này.

## C01 · Kế hoạch so sánh

Mục tiêu là so sánh mức đáp ứng yêu cầu, căn cứ dữ kiện và tuân thủ ràng buộc ở lượt đầu, cùng số lần gọi, số token và thời gian chờ API. Đơn vị phân tích là một tình huống trên cùng cấu hình và lần lặp. Dùng [bộ đầu vào cố định](../fixed-v2/cases.vi.json), gồm cả lịch sử hội thoại, ràng buộc và bằng chứng mô phỏng. Không gửi nhãn kỳ vọng hay tiêu chí chấm cho mô hình.

Kế hoạch ban đầu gồm 14 ca và ba cấu hình, tổng cộng 42 lượt. Giới hạn Groq và chi phí sửa phản hồi trong các đợt thử khiến nhóm thu hẹp còn sáu ca, chuyển sang Gemini và giảm trần mỗi lượt từ 12 xuống 8 yêu cầu HTTP, từ 8 xuống 6 lần suy luận. Giữ bộ sáu ca này để đối chiếu hành vi trên phiên bản mới. Các ca đều đã được quan sát, kể cả SYS16. Không coi đây là tập kiểm thử kín.

| Thứ tự | Tình huống | Điều cần kiểm tra |
|---|---|---|
| SYS09 | Phân bổ 5 triệu | Tách đơn giá in đã biết khỏi chi phí ước tính |
| SYS02 | Viết caption | Không tự đặt giá, tên và ưu đãi |
| SYS05 | Mẫu khảo sát nhỏ | Không suy rộng mẫu buổi sáng ra toàn thị trường |
| SYS07 | Nhu cầu trái chiều | Xem xét thời điểm và khả năng trùng mẫu |
| SYS11 | Thiếu báo giá | Giữ trần, nêu giả định và khoản chưa biết |
| SYS16 | Đổi ngân sách | Áp dụng mức mới 2 triệu, không coi dự kiến cũ là chi phí đã chi |

Mỗi ca chạy một lần theo thứ tự Single, Static, Agentic. Single giữ SingleDecision, hai cấu hình còn lại dùng Supervisor v2. Ba cấu hình dùng chung `gemini-3.1-flash-lite` với thiết lập sinh mặc định, bằng chứng cục bộ, không tìm kiếm bên ngoài và không tạo ảnh. Mỗi ca dự kiến dùng [ngân sách](../gemini-v1/budget.json) riêng gồm tối đa 24 yêu cầu, 18 lần suy luận, 12 lần sửa, 440.000 token và 4.000 token đầu ra mỗi yêu cầu. Trần toàn đợt là 144 yêu cầu và 2.640.000 token. Đây là giới hạn phần mềm. Thứ tự cố định và ngân sách dùng chung có thể ảnh hưởng cấu hình chạy cuối.

## C02 · Kiểm tra trước khi chạy

Chạy từ thư mục gốc trong môi trường Python của dự án.

```powershell
python -X utf8 scripts/task_c_supervisor_plan.py
python -X utf8 scripts/task_c_verify_history.py artifacts/CS311-Gemini-v1-history.zip
```

Lệnh đầu đối chiếu mã nguồn, prompt, bộ chuyển đổi, cấu hình, dữ liệu và ngân sách với kế hoạch. Nếu phiên bản cuối thay đổi, xuất bản dự kiến mới bằng `--export` tới đường dẫn mới rồi so sánh trước khi chốt. Lệnh thứ hai cần gói lịch sử lưu riêng trên máy thực nghiệm. Cả hai lệnh chạy ngoại tuyến.

Đợt cũ dùng role-decision-v1. Đã đối chiếu 18 tệp kết quả với mã băm trong [metrics.json](../gemini-v1/results/metrics.json), đối chiếu ID của 39 yêu cầu và 104.513 token. Cả 46 tệp nguồn trong danh sách định danh khớp sau khi chuẩn hóa xuống dòng LF. Gói khôi phục chứa bản sao manifest đã bỏ đường dẫn sổ quota và chuyển đường dẫn dữ liệu sang tương đối. Gói này không tái tạo toàn bộ môi trường chạy.

Trên Windows, lần chạy đầu có 966 kiểm thử đạt và một lỗi tại test_supervisor_ui_review_artifact_trace_and_followup. Cả hai kiểm thử của mô-đun giao diện đạt khi kiểm tra riêng. Chạy lại toàn bộ bằng `python scripts/offline_validate.py pytest -q --tb=short` với PYTHONUTF8=1 cho 967 kiểm thử và 4 kiểm thử con đạt. Cả hai lần chạy toàn bộ đều xác minh tệp bảo vệ và ghi nhận 0 lần truy cập mạng. Chưa xác định nguyên nhân lỗi lần đầu.

Chỉ chuyển sang thực nghiệm chính thức sau khi nhóm xác nhận bản cuối và duyệt khối lượng cho đợt mới. Không dùng lệnh chạy cũ của role-decision-v1. Lưu manifest, đầu ra, nhật ký quyết định, lỗi, thời gian, token và từng lần sửa. Không đổi mô hình hoặc chạy lại để chọn kết quả đẹp. Giữ cả lượt thất bại, thiếu dữ liệu và chưa chạy.

## C03–C07 · Sau khi có kết quả mới

Xuất phiếu mới từ phản hồi thực tế, xáo thứ tự, giữ bảng ánh xạ riêng. Hai người chấm độc lập theo [rubric](../../../docs/report/HUMAN_EVALUATION.md), ghi lý do cho từng vấn đề và mục không áp dụng. Mục tiêu là cả hai chấm toàn bộ đầu ra có thể đánh giá. Đọc nhật ký phối hợp ở vòng sau. Không đưa điểm AI lịch sử vào phiếu người chấm.

Phân tích riêng trạng thái chạy và kết quả tư vấn. Kiểm tra trực tiếp WAITING có câu hỏi hay không. Với mỗi tiêu chí, báo số mẫu, điểm thiếu, mức đồng thuận, độ lệch tuyệt đối và lý do bất đồng. So sánh trên cùng tình huống có đủ điểm, cùng tài nguyên đã dùng. Giữ riêng kết quả mô phỏng, thử nghiệm cũ và đợt chính thức. Cập nhật chương 5–7 và tóm tắt theo số liệu đó, kiểm tra PDF rồi chuyển thành viên A rà soát theo A03.
