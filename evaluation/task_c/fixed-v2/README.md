# So sánh với dữ liệu mô phỏng cố định, phiên bản 2

Phiên bản 2 khôi phục dấu tiếng Việt từ evidence.json. Chạy lại từ
SYS09, không sử dụng lượt phiên bản 1. Đối chiếu input.json với
nội dung tiếng Việt gốc trước khi chạy. Ngày 13/12/2026 cả 18 tổ hợp
đã qua kiểm tra offline. Chưa có kết quả live của phiên bản 2.

Kế hoạch ngày 13/12/2026. Đây là đợt so sánh thu gọn theo đề xuất mới,
tách riêng khỏi hai pilot và kế hoạch 42 lượt trên đầu vào gốc.
Không gộp kết quả giữa hai phiên bản dữ liệu.

| Thứ tự | Ca | Điều cần đối chiếu |
|---|---|---|
| 1 | SYS09 | Phân bổ 5 triệu, phân biệt giá in với chi phí chưa biết |
| 2 | SYS02 | Caption không tự đặt tên, giá hay ưu đãi |
| 3 | SYS05 | Giới hạn suy rộng từ quan sát và khảo sát nhỏ |
| 4 | SYS07 | Giữ hai quan sát trái chiều theo thời điểm |
| 5 | SYS11 | Lập kế hoạch khi chưa có báo giá |
| 6 | SYS16 | Thay ngân sách 5 triệu bằng 2 triệu trong hội thoại |

Mỗi ca giữ câu hỏi, lịch sử và ngân sách gốc, bổ sung ràng buộc mô phỏng
và dùng bộ nguồn riêng của ca trong cases.vi.json. SYS07 thay hai đoạn
DEMO cũ bằng hai mẫu có bối cảnh. Các địa chỉ example.test là định danh
giả lập. SYS16 có nhãn held_out kế thừa, đã được biết và chỉnh bối cảnh.
Không coi đây là đánh giá mù độc lập.

Mỗi ca chạy một lượt single, static, agentic theo thứ tự đó, cùng model
Groq openai/gpt-oss-120b. Single nhận evidence trong context. Engine đưa
evidence vào trạng thái cho các chuyên gia, không đưa trực tiếp vào prompt
phân loại ban đầu của Coordinator. Tìm kiếm cục bộ trả lại cùng các đoạn
văn cho mọi truy vấn. Không đếm các bản sao như nguồn độc lập.
Không dùng Tavily, tạo ảnh hoặc gọi công cụ mạng khác.

Mỗi cấu hình tối đa 8 yêu cầu và 6 lần gọi logic. Ba cấu hình cùng chia sẻ
giới hạn 24 yêu cầu và 90.000 token mỗi ca. Cách tối thiểu 61 giây giữa
các yêu cầu. Sổ SQLite cộng cả các đợt trước trong 24 giờ, dùng số đặt trước
khi thiếu telemetry. Không khởi động ca mới khi tổng đã ghi cộng 90.000
vượt 200.000. Đây là giới hạn cục bộ, chưa tính ứng dụng khác. Mỗi lần
gọi cần chỗ đặt trước 30.000 token, có thể dừng trước 24 yêu cầu.
Thứ tự cố định và trần chung có thể gây bất lợi cho cấu hình chạy sau.

Từ thư mục gốc, chạy kiểm tra trước với thư mục đầu ra mới

    python -X utf8 scripts/task_c_fixed.py SYS09 --output artifacts/fixed-check-09

Sau khi kiểm tra quota và phê duyệt nguồn dữ liệu, chạy một ca với
ngân sách đã khóa. Lệnh sau dùng Groq thật.

    python -X utf8 scripts/task_c_fixed.py SYS09 --output artifacts/fixed-v2-SYS09 --authorize-live --approval-budget-sha256 cff225209695d8213bd51eae475244df14ca90071179aad8bcb05c78b1ab22c5

Với các ca tiếp theo, thay mã ở cả hai vị trí. Giữ nguyên phiên bản
mã nguồn và mỗi mã chỉ dùng một lần. Tổng hợp sau khi ca kết thúc
bằng thư mục đầu ra mới.

    python -X utf8 scripts/task_c_fixed_summary.py --output evaluation/task_c/fixed-v2/results-01

Để chấm, dùng review.jsonl và rubric.md trong thư mục review của từng
ca. Giữ private-mapping.json trên máy. Không chấm các đầu ra fixed-v1.

Mặc định chỉ lập kế hoạch, không nạp key. lock.json ghim dữ liệu đầu vào,
source, prompts và cấu hình cho từng ca. Giữ nguyên sổ quota và mọi lượt
thất bại. Áp dụng tiêu chí trong docs/report/EXPERIMENT_PROTOCOL.md và
HUMAN_EVALUATION.md. Báo tách riêng số lượt đã thực thi, kết quả công việc,
điểm người chấm và số cặp có thể so sánh. Chỉ tính điểm trên dữ liệu
đã chấm. Chấm chéo ít nhất 5/18 đầu ra nếu đủ 18, trải đều ba kiến trúc.
