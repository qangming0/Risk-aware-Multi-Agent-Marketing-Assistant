# So sánh ba cách làm trên 8 tình huống

| Cách | Khác nhau ở đâu |
|---|---|
| A | Một agent làm hết trong một yêu cầu (`single.py`, `single_v1.txt`) |
| B | Năm agent; Risk & Cost vẫn kiểm tra, yêu cầu sửa được ghi lại nhưng không thực hiện (`cross_agent_feedback=False`) |
| C | Năm agent đầy đủ, có vòng sửa |

Giống nhau ở cả ba: mô hình, trần 14 request và 8.000 token mỗi câu trả lời, tắt tìm web, bộ lọc đầu vào, phần Python tính tiền,
một lần tự sửa khi sai cấu trúc hoặc sai số, quy tắc hỏi số liệu còn thiếu, cách trình bày câu trả lời. Code trong `marketing_team/` không đổi.

```bash
.venv/bin/python -m evaluation.threeway.run sim   --output artifacts/threeway-sim          # giả lập, 0 đ
.venv/bin/python -m evaluation.threeway.run pilot --output artifacts/threeway-pilot --env-file ../cs311_baseline/.env --confirm-paid
.venv/bin/python -m evaluation.threeway.run lock  --output artifacts/threeway-main --wording proposed --follow-up yes
.venv/bin/python -m evaluation.threeway.run main  --output artifacts/threeway-main --env-file ../cs311_baseline/.env --confirm-paid
.venv/bin/python -m evaluation.threeway.score form   --output artifacts/threeway-main
.venv/bin/python -m evaluation.threeway.score result --output artifacts/threeway-main --marks cham-diem.json
```

## Giới hạn cần ghi trong báo cáo

- Python bắt Strategy sửa kế hoạch vượt ngân sách trước khi Risk & Cost đọc, ở cả B và C. Vì vậy vòng sửa của C chủ yếu
  dành cho lỗi khác, và B với C chỉ khác nhau ở những lượt có yêu cầu sửa.
- Bộ lọc của app xóa số tiền lãi mà nó không truy được nguồn, kể cả số đúng. Tình huống 5 vì vậy được chấm bằng tỉ lệ phần trăm.
- Phiếu chấm giấu tên cách làm, nhưng bố cục có thể gợi ý, ví dụ kết luận "cần điều chỉnh" không bao giờ có ở A.
- Lượt hỏng do key, hạn mức hoặc mất mạng được chạy lại một lần và giữ cả hai. Lượt AI trả lời sai cấu trúc vẫn tính 5 lỗi.
