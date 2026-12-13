# Pilot Groq ngày 13/12/2026

## Đợt 2 sau khi sửa Creative và Strategy

[Nhật ký rút gọn](pilot-groq-02.json) ghi cả lần thất bại trước khi tiếp tục.
Hai đợt dùng cùng model, cùng dữ liệu đầu vào và cấu hình agentic. Đợt 2
giãn yêu cầu ít nhất 61 giây ngay từ đầu. Không ghi nhận HTTP 429.
Tổng cộng 9 yêu cầu, 2 lần sửa, 33.910 token có số liệu đầy đủ.
Trung vị thời gian phản hồi HTTP là 3,76 giây, chưa tính khoảng chờ.

| Ca | Đợt 1 | Đợt 2 | Yêu cầu đợt 2 | Token đợt 2 |
|---|---|---|---:|---:|
| SYS02 | PARTIAL | COMPLETE | 4 | 11.023 |
| SYS09 | PARTIAL | PARTIAL | 5 | 22.887 |

SYS02 qua Creative ngay lần đầu. Coordinator sửa một lần khi tổng hợp.
Caption giữ chỗ cho tên quán nhưng lặp lại trong phần chi tiết. Chưa có
điểm chất lượng từ người chấm.

SYS09 ban đầu khai báo clarification làm phụ thuộc của direct_response.
Sau một lần sửa, dữ liệu vẫn không hợp lệ. Chạy lại cùng sổ quota cho
kết quả Coordinator hợp lệ. Research truy vấn ba lần trên nguồn cục bộ
rỗng, không có bằng chứng sử dụng được và trả PARTIAL. Engine chặn công
việc phụ thuộc. Strategy và Risk & Cost chưa chạy trong đợt 2. Vì vậy
chưa thể đánh giá thay đổi của Strategy bằng LLM thật. Cả hai ca đã kết
thúc về mặt thực thi, chỉ SYS02 hoàn thành yêu cầu người dùng.

Sau đợt 2, bổ sung hướng dẫn sửa Invalid dependency cho Coordinator.
46 kiểm thử offline liên quan đạt. Thay đổi Coordinator chưa được chạy live.
Để kiểm chứng Strategy riêng, có thể dùng ca thử có sẵn bằng chứng cố định
hoặc chạy riêng specialist. Giữ kết quả đó tách khỏi SYS09 gốc.

## Đợt 1 trước khi sửa

Hai ca development dùng cấu hình agentic, model `openai/gpt-oss-120b` và
`role-decision-v1` với `shared-best-effort`. Mỗi ca tối đa 6 yêu cầu
và 5 lần gọi logic tính cả khi chạy lại. Không bật tìm kiếm hay tạo ảnh.
Đây là thử nghiệm trước khi so sánh ba kiến trúc. Giữ nguyên số liệu offline
và không đưa pilot vào 42 lượt chính thức.

## SYS02 — Viết caption giới thiệu cà phê

Cả hai lần Coordinator đều giao đúng nhiệm vụ content. Lần đầu Creative
khai báo claim có văn bản không khớp nguyên văn bản nháp. Khi sửa, model
bỏ trường `assessment.unsupported_claims`. Lần hai Creative trả
`draft.image_prompt` dù không có nhiệm vụ image. Bản sửa thiếu
`assumptions`, `costs`, `limitations`, `material_risk`,
`revision_reason`, `risks` và `unknowns`. Cả hai lần đều PARTIAL.

Đề nghị nhóm B bổ sung ca hồi quy cho cả hai chuỗi lỗi. Kiểm tra prompt
sửa có giữ danh sách trường bắt buộc ở mọi cấp và vẫn ràng buộc nhiệm vụ
content-only. Không tự chèn giá trị cho trường thiếu để coi output là hợp lệ.

## SYS09 — Lập kế hoạch marketing ngân sách 5 triệu

Lần đầu Groq trả HTTP 429 ngay tại Coordinator. Phản hồi báo hạn mức
8.000 token/phút, còn 704 token và yêu cầu chờ 24 giây. Không có số token
sử dụng cho yêu cầu lỗi. Khi resume cùng ledger, công cụ local giãn các
yêu cầu mới cách nhau ít nhất 61 giây thay cho khoảng nghỉ tối thiểu 8 giây
của lượt đầu. Thay đổi này ảnh hưởng thời gian toàn lượt.

Khi chạy lại, Coordinator sửa được lỗi semantic validation. Hai phản hồi
Research hợp lệ về cấu trúc, với kết quả công việc PARTIAL. Strategy gặp
semantic validation ở StrategyDecisionV1. Nhật ký chỉ ghi value_error ở
cấp đối tượng. Hệ thống hết lượt gửi trước khi có thể sửa, chưa tới
Risk & Cost. Kết quả cuối là PARTIAL.

## Đối chiếu cả hai lần chạy

Hai ca đều chưa hoàn thành. Tổng 12 yêu cầu, gồm 3 yêu cầu sửa.
Groq báo 44.888 token trên 11/12 yêu cầu. Trung vị thời gian phản hồi
HTTP là 3,59 giây, chưa tính thời gian chờ giữa các lần gọi.
Chưa có điểm người chấm. Chưa đủ dữ liệu so sánh các kiến trúc.

Tệp [pilot-groq-01.json](pilot-groq-01.json) chỉ chứa các trường
thống kê, mã nhận diện và sự kiện đã chọn. Có thể tái tạo từ dữ liệu
local bằng `python -X utf8 scripts/task_c_pilot_summary.py artifacts/c-pilot-01 artifacts/pilot-check.json`.
Giữ bản gốc trong artifacts. Trước lượt tiếp theo cần kiểm tra lỗi
Strategy, giao thức sửa Creative và tính cả khoảng nghỉ vào thời hạn mỗi ca.
