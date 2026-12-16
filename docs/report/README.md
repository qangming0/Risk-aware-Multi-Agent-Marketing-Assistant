# Báo cáo task C

Current build command: `python scripts/build_task_c_report.py`;Linux defaults to DejaVu Sans,Windows to Arial;--font-dir accepts either pair. Use output/pdf/build-validation.json for current page count/hash. Current setup/index: [final integration index](../final-integration/README.md). Counts and readiness statements below are dated snapshots,not new source acceptance.


## Release candidate integration — 16/12/2026

Current CLI/Streamlit uses supervisor-v2; launch `python -m streamlit run app_supervisor.py` in Mock mode. Historical `app.py` remains available for reproducibility. Chapters 3–4 now describe compact Coordinator/adapter and bounded collaboration. Unified source `7d4d2b3` passed 971 tests +4 subtests and22/22 offline jobs;8/8 Mock/stub acceptance. Live C results remain tied to9061450. The dated counts/statuses below are historical snapshots. Human re-evaluation, raw archive transfer and A03 final PDF/manual review remain pending. See [candidate handover](../final-integration/RELEASE_CANDIDATE_HANDOVER.md).


**Ngày 16/12/2026.** Đã thực hiện 18 lượt mới trên Supervisor v2. Xem [kết quả và hướng dẫn C03](../../evaluation/task_c/supervisor-v2/README.md). Điểm cá nhân lưu trên máy người chấm. Bản PDF hiện tại đã có điểm của hai thành viên ở mục 6.10 và đang chờ rà soát A03.

**Ngày 13/12/2026.** Nhóm đã chuyển đợt so sánh sang [Gemini Free Tier](../../evaluation/task_c/gemini-v1/README.md).
Đã đạt 721 kiểm thử ngoại tuyến, gồm hai kiểm thử mới cho Gemini. Chưa có điểm chấm độc lập.

**Trước khi thêm Gemini.** Cả 719 kiểm thử offline đã đạt trên
Streamlit 1.67.0, không phát hiện truy cập mạng ngoài. Dùng
`python -m pip install -r requirements-task-c.txt` để cài các thư viện
kiểm thử và báo cáo. Nếu Windows giới hạn đường dẫn, tạo môi trường
ảo ở đường dẫn ngắn. Xem `evaluation/task_c/fixed-v2/verification.json`.
PDF đã tích hợp hai pilot. Số liệu 708/712 và kế hoạch 42 lượt bên
dưới là mốc cũ, giữ để đối chiếu.

Kế hoạch thu gọn dùng [6 ca bằng chứng cố định](../../evaluation/task_c/fixed-v2/README.md)
và ba kiến trúc, tổng cộng 18 lượt. Bộ dữ liệu này có nguồn mô phỏng
và được báo cáo riêng với dữ liệu gốc. Hai kiểm thử luồng bằng chứng
đã đạt offline trên 18 tổ hợp. [Đợt SYS09 phiên bản 1](../../evaluation/task_c/fixed-v1/README.md)
đã bị loại vì lỗi mã hóa tiếng Việt. Dry-run không được tính là kết quả live.

**Cập nhật 13/12/2026.** Đã kết nối Groq và chạy thử SYS02, SYS09.
Xem [biên bản pilot](../../evaluation/task_c/PILOT_GROQ.md).
Bảng trạng thái bên dưới là mốc 12/12 trước pilot.
Tại mốc đó, nhóm chưa tiến hành so sánh chính thức và chấm độc lập.

Nhánh local: `feature/member-3-experiments-report`, dựa trên A/B `ba356af`.
Các commit Task C nằm trên nhánh riêng. File phân công gốc không bị sửa.

## Trạng thái bàn giao

| Task | Trạng thái | Đầu ra / điều kiện còn thiếu |
|---|---|---|
| C01 | Hoàn thành protocol v1 | EXPERIMENT_PROTOCOL.md, HUMAN_EVALUATION.md, protocol-lock.json, case-catalog.csv |
| C02 | Hai đợt Gemini, mỗi đợt 18 lượt | [Supervisor v2](../../evaluation/task_c/supervisor-v2/results/comparison.csv) dùng 60 yêu cầu, 143.164 token |
| C03 | [Tổng hợp hai phiếu](../../evaluation/task_c/supervisor-v2/results/human-summary.json) | 193/195 cặp trùng điểm. Cần lưu ý ba phản hồi báo lỗi được chấm tối đa |
| C04 | 144 lượt mô phỏng và hai đợt Gemini | Chương 6 phân tích riêng từng phiên bản |
| C05 | Có Introduction/Related Work và 6 nguồn | Đối chiếu metadata/abstracts; chưa phải systematic review |
| C06 | Đã tích hợp kết quả Gemini và hai nguồn đánh giá | Mục 6.10 phân tích điểm chấm của nhóm |
| C07 | Đã xuất PDF dự thảo | Chờ thành viên A rà soát theo A03 |

PDF: `output/pdf/CS311_Report_Review.pdf`. Không gọi đây là bản cuối sẵn sàng nộp.
Người dùng chưa có template và cho phép thiết kế rõ ràng/dễ đọc; dùng A4, font Arial hỗ trợ tiếng Việt,
mục lục tự tạo, số trang, bảng có header lặp và hình độ phân giải cao. Không tự đặt tên/MSSV/giảng viên.

## Tái lập offline và PDF

Chạy từ root repo, PowerShell:

```powershell
$env:PYTHONUTF8 = '1'
.venv/Scripts/python -m pip install -r requirements-report.txt
.venv/Scripts/python scripts/task_c_experiments.py --output artifacts/task-c-rerun-01
.venv/Scripts/python scripts/offline_validate.py pytest tests/test_task_c_reporting.py -q
.venv/Scripts/python scripts/build_task_c_report.py
```

Matrix từ chối ghi đè output đã tồn tại. Evidence đã bàn giao ở `evaluation/task_c/`.
PDF builder đọc bộ kết quả bàn giao cố định; muốn cập nhật số liệu cần review/chỉnh nội dung Results
và source summary trước khi build, không thay kết quả âm thầm. `--font-dir` nhận thư mục chứa
arial.ttf/arialbd.ttf; Linux cần cung cấp font hợp lệ, không bundle font có bản quyền vào repo.
Preview ở `output/pdf/preview/`, metadata/hashes ở `output/pdf/build-validation.json`.

## Chuẩn bị live (không tự gọi API)

`evaluation/task_c/live-dry-run/dry-run.json` là kế hoạch mẫu Groq/openai/gpt-oss-120b,
role-decision-v1, shared-best-effort, single/static/agentic, 14 ca, 1 repetition.
Đây là model ID kế thừa pilot, chưa xác minh tài khoản hiện tại có quyền sử dụng.
Provider/model chưa được người dùng chọn để chạy thật. Dry-run không phải bằng chứng live hay quyền chi phí.
`proposed-live-budget.json` là trần phần mềm, không phải quota vendor.
Dry-run cho biết token reservation tối đa 10.080.000 lớn hơn trần 8.000.000;
đợt có thể dừng sớm nếu dùng nhiều request. Pacing floor khi dùng hết request khoảng 32.695 giây.
Cần pilot để chọn trần phù hợp và đóng băng revision mới trước đợt chính; không tăng budget giữa một experiment.

Lệnh tái lập dry-run (output phải mới):

```powershell
.venv/Scripts/python -X utf8 -m evaluation.live --suite system --provider groq --model openai/gpt-oss-120b --interface-version role-decision-v1 --groq-compatibility shared-best-effort --configuration single --configuration static --configuration agentic --protocol matched --split all --case SYS01 --case SYS02 --case SYS03 --case SYS04 --case SYS05 --case SYS06 --case SYS07 --case SYS08 --case SYS09 --case SYS10 --case SYS11 --case SYS13 --case SYS15 --case SYS16 --limit 14 --per-case-requests 12 --per-case-logical-calls 8 --budget evaluation/task_c/proposed-live-budget.json --dry-run --output artifacts/task-c-live-plan-02
```

Khi đủ điều kiện: dùng runner `evaluation.live` với ledger và budget hash của chính plan đã chốt;
giữ outputs, attempts, usage và failures. Đọc `evaluation/live/README.md` về execution/resume.
Không gửi API key qua chat hay đưa key vào report.

## Human review và đồng thuận

Runner live xuất review.jsonl/rubric.md và mapping riêng; chỉ đưa hai file review cho người chấm.
Giữ mapping trong artifacts (Git ignored), mỗi reviewer dùng file riêng. Sau khi có điểm thật:

```powershell
.venv/Scripts/python -X utf8 scripts/task_c_agreement.py artifacts/reviewer-a.jsonl artifacts/reviewer-b.jsonl --output artifacts/agreement.json
.venv/Scripts/python -X utf8 -m evaluation.live --analyze artifacts/official-live-run --annotations artifacts/reviewer-a.jsonl --analysis-output artifacts/analysis-a
```

Agreement tool chỉ so sánh cùng output_id, loại cặp null khỏi mẫu số và giữ disagreements;
không tự tạo semantic quality, không thay adjudication bằng trung bình âm thầm.
Kết quả chấm Supervisor v2 được lưu riêng với đợt Gemini v1.

## Kiểm tra và các phần cần bổ sung

9/9 matrix jobs exit 0, mỗi job 16/16 fixture expectations passed, guard network attempts 0.
3 tests mới cho summary/agreements đều pass. Full suite cuối phiên: 708 passed, 4 failed (2 raw-byte CRLF, 2 UI);
xem Chương 6 và validation.json, không xem 144 fixture passes là thay thế regression suite.
Không chỉnh source production hoặc frozen expected hashes trong task C.

Trang bìa đã có thông tin nhóm 8, Trường Đại học Công nghệ Thông tin (UIT),
lớp CS311.R11 và giảng viên Đặng Văn Thìn. Trước khi nộp, thành viên A cần
rà soát PDF theo FINAL_REVIEW_CHECKLIST.md.
Chỉ push sau khi người dùng cho phép.
