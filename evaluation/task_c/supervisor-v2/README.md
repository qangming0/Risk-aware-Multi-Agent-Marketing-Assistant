# Đợt Supervisor v2 (16/12/2026)

18 lượt với Gemini 3.1 Flash-Lite trên [sáu tình huống](../fixed-v2/README.md), theo [kế hoạch khóa trước khi chạy](candidate.json), mã `9061450`. Cách đọc kết quả nằm ở [Chương 6](../../../docs/report/06_RESULTS_DISCUSSION.md).

| File | Nội dung |
|---|---|
| `results/comparison.csv` | Trạng thái, số yêu cầu và token của từng lượt |
| `results/metrics.json` | Số liệu tổng hợp |
| `results/experiment-summary.json` | Trạng thái và các loại lỗi |
| `results/human-summary.json`, `results/human-audit-summary.json` | Điểm hai thành viên chấm lần đầu: 193/195 cặp trùng, 391/393 điểm ở mức tối đa nên không dùng để xếp hạng |
| `results/primary2/` | Vòng chấm lại ba tiêu chí chính, điểm đã ẩn danh và kết quả κ |

Tính lại κ khi có hai phiếu gốc (phiếu có tên người chấm nên không đưa vào kho):

```bash
.venv/bin/python scripts/task_c_primary2_agreement.py reviewer-A-primary2.jsonl reviewer-B.jsonl --output agreement.json
```
