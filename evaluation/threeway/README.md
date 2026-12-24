# So sánh một agent và năm agent trên 8 tình huống

8 tình huống × 2 cách × 3 lần = 48 lượt. Cách B (năm agent, tắt vòng sửa) được bỏ ngày 24/12/2026, trước khi có lượt tính điểm nào,
vì B và C chỉ khác nhau ở những lượt có yêu cầu sửa.

| Cách | Khác nhau ở đâu |
|---|---|
| A | Một agent làm hết trong một yêu cầu (`single.py`, `single_v1.txt`) |
| C | Năm agent đầy đủ, có vòng sửa |

Giống nhau ở cả hai: mô hình, trần 14 request và 8.000 token mỗi câu trả lời, tắt tìm web, bộ lọc đầu vào, phần Python tính tiền,
một lần tự sửa khi sai cấu trúc hoặc sai số, quy tắc hỏi số liệu còn thiếu, cách trình bày câu trả lời. Code trong `marketing_team/` không đổi.

```bash
.venv/bin/python -m evaluation.threeway.run sim   --output artifacts/threeway-sim          # giả lập, 0 đ
.venv/bin/python -m evaluation.threeway.run pilot --output artifacts/threeway-pilot --env-file ../cs311_baseline/.env --confirm-paid
.venv/bin/python -m evaluation.threeway.run lock  --output artifacts/threeway-main --wording proposed --follow-up yes
.venv/bin/python -m evaluation.threeway.run main  --output artifacts/threeway-main --env-file ../cs311_baseline/.env --confirm-paid --detach
.venv/bin/python -m evaluation.threeway.run status --output artifacts/threeway-main
.venv/bin/python -m evaluation.threeway.score form   --output artifacts/threeway-main
.venv/bin/python -m evaluation.threeway.score result --output artifacts/threeway-main --marks cham-diem.json
```

## Giới hạn cần ghi trong báo cáo

- Kết quả so sánh trọn hai hệ thống. Nó không cho biết riêng agent nào hay riêng vòng sửa đóng góp bao nhiêu; số lượt C có sửa chỉ để mô tả.
- Bộ lọc của app xóa số tiền lãi mà nó không truy được nguồn, kể cả số đúng. Tình huống 5 vì vậy được chấm bằng tỉ lệ phần trăm.
- Phiếu chấm giấu tên cách làm, nhưng bố cục có thể gợi ý, ví dụ kết luận "cần điều chỉnh" không bao giờ có ở A.
- Lượt hỏng do key, hạn mức, mất mạng hoặc máy tắt giữa chừng được chạy lại từ đầu và giữ mọi bản ghi. Lượt đã có kết quả không bao giờ chạy lại. Lượt AI trả lời sai cấu trúc vẫn tính 5 lỗi.
