# Curated historical evidence

Gói trích xuất ngày 11/12/2026 từ artifacts có sẵn, không chạy experiment mới. `manifest.json` ghi classification và SHA256. Các JSON live giữ public validated deliverables, outcome/status, event kind/agent/step, usage, schema metadata và validation errors; bỏ raw request, raw model messages, reasoning/rationale fields, event detail, credentials, IDs của physical request và private reviewer mapping. File chứa outcome PARTIAL/NEED_SUPPORT/NEED_REVISION/failure vẫn giữ nguyên trạng thái, không nâng thành workflow thành công. Bản trích là derivative, không thay thế bản gốc byte-for-byte.

20 live records là bằng chứng LLM lịch sử theo local execution logs, chưa xác thực qua vendor. Local evidence search khác public Internet search. Offline metric files và role-decision replays là scripted fixtures; không được dùng để kết luận chất lượng semantic. Dry-run entries chỉ inventory originals và hash; không có inference. Xem `../../TEAM_HANDOVER.md` và `../../PROJECT_STATUS_REPORT.md` để hiểu giới hạn.

Bản gốc: `artifacts/<experiment>/` và `evaluation/results/`. Local private copy: `/tmp/cs311-private-handover-20261211/`, có manifest đầy đủ; giữ riêng vì chứa operational/private data. Không public nguyên gói, không dựa `/tmp` làm lưu trữ lâu dài.

Ngoài curated derivatives, Git chứa chính xác bảy original public-output dependencies mà regression tests đọc trực tiếp (một unit, sáu sanitized usage journals). Danh sách/hash/lý do ở `../FILE_INVENTORY.json`. Đã kiểm không có credentials, raw request payload hoặc private reasoning; các byte gốc giữ nguyên. SQLite ledger và private mappings vẫn không commit.
