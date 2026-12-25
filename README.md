# CaféCrew: Risk-aware Multi-Agent Marketing Assistant

Đồ án CS311. Hệ thống nhiều AI agent tư vấn marketing bằng tiếng Việt cho quán cà phê nhỏ: tìm hiểu khách, lập kế hoạch theo ngân sách, soát rủi ro và viết nội dung. Hệ thống chỉ tư vấn và tạo bản nháp, không tự đăng bài, chạy quảng cáo hay thanh toán.

![Giao diện CaféCrew](docs/ui/screenshots/cafecrew-plan-5m-1920.png)

## Năm agent

| Agent | Việc |
|---|---|
| Coordinator | Hiểu yêu cầu, chọn agent cần làm việc |
| Research | Tìm và đánh giá thông tin, ghi nguồn |
| Strategy | Lập kế hoạch, phân bổ ngân sách |
| Risk & Cost | Phản biện kế hoạch, soát rủi ro và chi phí |
| Creative | Viết nội dung, mô tả hình ảnh |

Python giữ phần không giao cho AI: thứ tự công việc, phép tính tiền, trần ngân sách và kiểm tra mẫu câu trả lời. Mỗi lượt chỉ chạy các agent cần thiết, với tối đa một vòng xin hỗ trợ và một vòng sửa kế hoạch.

## Cài đặt

Cần Python 3.11 trở lên.

```bash
git clone https://github.com/qangming0/Risk-aware-Multi-Agent-Marketing-Assistant.git
cd Risk-aware-Multi-Agent-Marketing-Assistant
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
```

Trên Windows, dùng `py -3 -m venv .venv` và thay `.venv/bin/python` bằng `.venv\Scripts\python.exe`.

## Chạy ứng dụng

**AI thật** (Groq cho chữ, Tavily cho tìm kiếm, có thể tốn phí): sao `.env.example` thành `.env`, điền key, rồi chạy:

```bash
scripts/run_live.sh          # Windows: scripts\run_live.ps1
```

**Không cần key** (xem bản ghi hoặc chế độ thử):

```bash
.venv/bin/python -m streamlit run app_supervisor.py
```

- **Xem bản ghi các lượt chạy AI thật** trên màn hình trống mở lại câu trả lời đã lưu, không gọi API.
- **Chế độ thử** trong Cài đặt nâng cao dùng câu trả lời soạn sẵn để kiểm tra phần mềm, không thể hiện khả năng của AI.

Dòng lệnh:

```bash
.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
```

Không commit `.env`. Ứng dụng có trần số lần gọi, token và chi phí cho mỗi lượt, nhưng không thay được giới hạn chi tiêu trên tài khoản nhà cung cấp.

## Kiểm thử

```bash
.venv/bin/python scripts/offline_validate.py pytest -q
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-matrix
```

Cả hai lệnh chạy không cần mạng hay API key. Thư mục đầu ra của lệnh thứ hai phải chưa tồn tại.

## Kết quả thực nghiệm

Thực nghiệm chính gồm 8 tình huống × 2 cách × 3 lần, tổng cộng 48 lượt. Một agent mắc 37 lỗi, năm agent mắc 66 lỗi: trong thực nghiệm này, một agent làm tốt hơn. Phân tích nằm trong [báo cáo](output/pdf/CS311_Report_Review.pdf), dữ liệu ở [evaluation/threeway](evaluation/threeway/README.md), lỗi còn mở ở [KNOWN_ISSUES](docs/final-integration/KNOWN_ISSUES.md).

## Cấu trúc

| Vị trí | Nội dung |
|---|---|
| `app_supervisor.py`, `cli.py` | Giao diện web và dòng lệnh |
| `app.py` | Giao diện cũ, giữ để tái lập bản đối chứng |
| `marketing_team/` | Engine, năm agent, prompt, kết nối mô hình |
| `ui/`, `static/`, `.streamlit/` | Giao diện, bản ghi demo, font, theme |
| `evaluation/` | Bộ tình huống, chương trình đánh giá và kết quả |
| `tests/` | Bài kiểm thử |
| `scripts/` | Chạy ứng dụng, kiểm thử, tính kết quả, dựng báo cáo |
| `docs/` | Nguồn báo cáo, thiết kế giao diện, lỗi đã biết |
| `output/pdf/` | Báo cáo PDF |
| `slides-beamer/` | Slide bảo vệ (`main.pdf`) và mã LaTeX |

Dựng lại báo cáo: cài `requirements-report.txt`, chạy `scripts/build_task_c_report.py`. Tạo gói nộp: `git archive --format=zip --prefix=CS311/ -o CS311_Final_Submission.zip HEAD`.
