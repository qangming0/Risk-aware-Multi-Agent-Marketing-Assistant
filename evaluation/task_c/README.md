# Các đợt thử trước thực nghiệm chính

| Đường dẫn | Nội dung |
|---|---|
| `summary.csv`, `summary.json` | 144 lượt chạy giả lập: 9 cấu hình × 16 tình huống |
| `case-catalog.csv`, `protocol-lock.json` | Danh mục tình huống và mã băm đã khóa trước khi chạy |
| `fixed-v2/` | Sáu tình huống có bằng chứng mô phỏng, dùng chung cho hai đợt Gemini |
| `gemini-v1/` | Đợt Gemini đầu tiên, 18 lượt |
| `supervisor-v2/` | Đợt Supervisor v2, 18 lượt, kèm điểm chấm đã ẩn danh |

Chạy lại phần giả lập, không cần API key (thư mục đầu ra phải mới):

```bash
.venv/bin/python scripts/task_c_experiments.py --output artifacts/task-c-rerun
```

Quy tắc thực nghiệm: [EXPERIMENT_PROTOCOL.md](../../docs/report/EXPERIMENT_PROTOCOL.md). Hướng dẫn chấm: [HUMAN_EVALUATION.md](../../docs/report/HUMAN_EVALUATION.md). Thực nghiệm chính 48 lượt nằm ở [threeway](../threeway/README.md).
