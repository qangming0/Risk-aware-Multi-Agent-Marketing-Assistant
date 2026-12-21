# Task C trên bản tích hợp 9061450

Ngày 16/12/2026, cả 18 lượt dùng giao diện điều phối `supervisor-v2` đã được thực hiện theo [kế hoạch lưu trước khi chạy](candidate.json). Trạng thái PROPOSED_OFFLINE_ONLY trong tệp là trạng thái tại thời điểm lập kế hoạch. Dữ liệu thực thi mới nằm trong [bảng kết quả](results/comparison.csv) và [nhật ký tổng hợp](results/metrics.json). Đợt này dùng mã thực thi tại 9061450 trên nhánh C ở 10b077f. Nếu bản tích hợp thay đổi, cần kiểm tra lại trước khi áp dụng kết luận.

## Chấm C03

Ngày 16/12/2026, [hai phiếu đã được tổng hợp](results/human-summary.json). Có 193/195 cặp trùng điểm và 391/393 điểm hợp lệ ở mức tối đa. Ba phản hồi số 8, 16 và 17 chỉ báo lỗi nhưng đều nhận điểm tối đa. Giữ nguyên dữ liệu ban đầu và không dùng điểm để xếp hạng cấu hình. Xem mục 6.10 trong [chương kết quả](../../../docs/report/06_RESULTS_DISCUSSION.md).

Vòng chấm lại primary2 (ba tiêu chí chính) nằm trong [results/primary2](results/primary2/agreement.json), gồm điểm đã ẩn danh và kết quả κ. Tính lại bằng `python -X utf8 scripts/task_c_primary2_agreement.py reviewer-A-primary2.jsonl reviewer-B.jsonl --output evaluation/task_c/supervisor-v2/results/primary2/agreement.json --scores-out evaluation/task_c/supervisor-v2/results/primary2/scores-anonymized.jsonl`. Xem mục 6.10.1.

**[Tải phiếu trắc nghiệm tiếng Việt](cham-trac-nghiem.html)** và mở bằng trình duyệt. Bản này lưu riêng với [phiếu điểm cũ](cham-diem.html). Trên máy chủ cục bộ, mở lại trang hoặc nhấn Ctrl+F5 để dùng trắc nghiệm.

Chọn một nhận định cho mỗi câu hỏi. Mỗi lựa chọn ghi điểm và chuyển sang tiêu chí chưa chấm tiếp theo. Có hai lý do cho N/A, gồm không áp dụng và thiếu dữ kiện. Cả hai đều để trống điểm. Bấm số tiêu chí để đổi lựa chọn. Mở **Nhận xét từ lựa chọn** để xem các câu đã chọn. Có thể ghi thêm ví dụ hoặc trích dẫn nếu muốn.

Tệp **Sao lưu** của bản trắc nghiệm có đuôi `-backup-quiz.json`. Khi chấm xong, tải `reviewer-A-quiz.jsonl` hoặc `reviewer-B-quiz.jsonl` để tổng hợp. Các nhận xét do biểu mẫu ghép từ lựa chọn của người chấm, phần viết thêm là tùy chọn. Giữ hai phiếu ở máy riêng và không đưa tệp có tên người chấm lên kho công khai.

Người chấm A và B dùng máy hoặc hồ sơ trình duyệt riêng. Chọn vai trò và nhập họ tên. Sau khi hoàn thành cả 18 phản hồi, chọn **Tổng hợp và xuất** rồi **Tải phiếu JSONL**. Không đọc bảng kết quả theo cấu hình trước khi hoàn thành phiếu.

Trên máy thực nghiệm có thể dùng `python -X utf8 scripts/task_c_review_server.py` rồi mở http://127.0.0.1:8311/. Phiếu web và tệp HTML lưu tiến độ ở hai nơi khác nhau. Dùng **Mở bản lưu** khi chuyển giữa hai nơi.

Sau khi tải phiếu, dùng các lệnh sau từ thư mục gốc với đường dẫn thực của người chấm. Bảng ánh xạ riêng trong artifacts chỉ có trên máy thực nghiệm. Khi mới có một người chấm, bỏ đường dẫn thứ hai để tính các điểm hiện có, giữ mức đồng thuận trống.

```powershell
python -X utf8 scripts/task_c_human_summary.py reviewer-A-quiz.jsonl reviewer-B-quiz.jsonl --output artifacts/c03-summary.json
```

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

Sau khi thêm hai kiểm thử C03, lần chạy toàn bộ đầu tiên có 968 kiểm thử đạt và một lỗi AppTest quá 3 giây tại tests/test_supervisor_ui.py dòng 15. Lần chạy lại sau khi kết thúc thực nghiệm đạt 969 kiểm thử cùng 4 kiểm thử con. Không sửa mã giao diện hoặc ngưỡng chờ. Cả hai lượt đều không có kết nối mạng ngoài trong tiến trình kiểm thử.

Ví dụ kiểm tra ca SYS09 và tổng hợp lại kết quả có sẵn trên máy thực nghiệm vào thư mục mới. Không thêm cờ gọi API khi chỉ kiểm tra kế hoạch.

```powershell
python -X utf8 scripts/task_c_fixed.py SYS09 --provider gemini --supervisor-v2 --output artifacts/check-v2-SYS09
python -X utf8 scripts/task_c_fixed_summary.py --version supervisor-v2 --output artifacts/summary-v2
```

Đã lưu đầu ra, nhật ký, định danh nguồn, cấu hình và lỗi vào gói cục bộ artifacts/CS311-supervisor-v2.zip. Công cụ scripts/task_c_archive.py xác minh 117 tệp. Không đưa gói này vào bộ phiếu người chấm. Không chạy lại những lượt chưa hoàn tất để chọn kết quả tốt hơn.

## C03–C07 · Sau khi có kết quả mới

Xuất phiếu mới từ phản hồi thực tế, xáo thứ tự, giữ bảng ánh xạ riêng. Hai người chấm độc lập theo [rubric](../../../docs/report/HUMAN_EVALUATION.md), ghi lý do cho từng vấn đề và mục không áp dụng. Mục tiêu là cả hai chấm toàn bộ đầu ra có thể đánh giá. Đọc nhật ký phối hợp ở vòng sau. Không đưa điểm AI lịch sử vào phiếu người chấm.

Phân tích riêng trạng thái chạy và kết quả tư vấn. Kiểm tra trực tiếp WAITING có câu hỏi hay không. Với mỗi tiêu chí, báo số mẫu, điểm thiếu, mức đồng thuận, độ lệch tuyệt đối và lý do bất đồng. So sánh trên cùng tình huống có đủ điểm, cùng tài nguyên đã dùng. Giữ riêng kết quả mô phỏng, thử nghiệm cũ và đợt chính thức. Cập nhật chương 5–7 và tóm tắt theo số liệu đó, kiểm tra PDF rồi chuyển thành viên A rà soát theo A03.
