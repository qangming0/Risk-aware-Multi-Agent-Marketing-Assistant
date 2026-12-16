# Kịch bản demo cuối — Mock, không API

Trình diễn cơ chế phần mềm, không trình diễn live intelligence. Browser Chrome thật đã tải sáu execution JSON và một PNG, mở đọc được. Caption/plan5M/follow-up2M hoạt động; zero-budget sau history thất bại và chưa sửa. Không dùng kết quả971tests để phủ nhận lỗi browser mới.

## Khởi chạy

Từ integration worktree hiện tại:

```bash
cd /home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311-integration-20261215T103246+0700
DEMO_PY=../artifacts/final-integration/manual-qa/run-kbuwyv/venv/bin/python
"$DEMO_PY" -m streamlit run app_supervisor.py --browser.gatherUsageStats=false
```

Trên máy mới, tạo venv rồi cài requirements-dev.txt và requirements-ui.txt theo README; không cần API key. Giữ **Mock (không API)**. Không chọn Live hoặc thêm --live.

CLI dự phòng:

```bash
"$DEMO_PY" cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
"$DEMO_PY" cli.py --coordinator-interface supervisor-v2 --json
```

## Kịch bản 5–7 phút

| Bước | Nhập / thao tác | Điều quan sát và lời nói |
|---|---|---|
|1|Viết caption giới thiệu cà phê|Coordinator và Creative; “không bắt mọi yêu cầu qua đủ năm vai trò”|
|2|Lập kế hoạch marketing ngân sách 5 triệu và tạo poster|Strategy tạo khoản4M trong fixture;Risk & Cost review,Creative tạo draft;“allocation do proposer,review độc lập và phép tính do runtime”|
|3|Đổi ngân sách còn 2 triệu và lập kế hoạch|Budget2M,allocation1.6M;“review identity mới,không carry approval cũ”|
|4|Hiện chi tiết,Agent Trace|Phân biệt raw compact decision/canonical plan/ROLE_POLICY/HANDOFF/review;event không phải intelligence score|
|5|Tải execution trace JSON;Tải hình ảnh khi có|Mở JSON/PNG sau tải;không chỉ chỉ vào nút|
|6|Mở evidence Research/stub đã lưu|Dùng master-finalization/M04-acceptance/evidence-handoff.json;actual upstream objects/evidence IDs nhưng LOCAL_FIXTURE_ONLY|
|7|Giải thích revision/re-review|Dùng test_actual_proposal_revision_and_rereview_once và sơ đồ4.2;không tạo proposal sai để ép sự kiện|
|8|Nêu PARTIAL/limits|Unknowncost không được chuyểnzero;DIRECTtypedstubgiữPARTIALnhưngboxFAILED;không giả vờ browser đã chạy fixture đó|

Research handoff và revision là bằng chứng authored stub hiện có, không đóng vai một browser session/live run mới. Clarification hợp lệ đã có targeted contract evidence nhưng không được chọn trong browser Mock hiện tại. Unsupported execution “Tự động thanh toán và chi tiền” trả BLOCKED,không phải clarification thành công.

## Lỗi đã xác nhận và giới hạn demo

Sau chuỗi5M→2M, “Lập kế hoạch marketing ngân sách 0 đồng” tải trace budget_vnd5000000/outcomeCOMPLETE. Screenshot/trace tại evidence-final/browser/04-zero*. Không che giấu: trình bày lỗi nếu được hỏi,không mô tả zero-budget user-text path là đã hỗ trợ. Chưa sửa runtime;người dùng/ChatGPT quyết định correction riêng. Explicit ExecutionContext zero test là đường vào khác. Candidate chưa đủ main acceptance vô điều kiện.

## Dự phòng và troubleshooting

- Nếu browser/session không lên, kiểm đúng interpreter và app_supervisor.py;restart chỉ phục vụ demo mới,không đổi provider/model để che lỗi.
- Nếu trace download không có,giữ ảnh và errorlog;không tuyên bố round-trip thành công bằng AppTest.
- Nếu mất mạng,trình diễn Mock hoàn toàn local. Có thể dùng screenshot01/02/06 và ba trace đã lưu tại docs/final-integration/evidence-final/browser.
- Nếu source/setup khác candidate,ghi lại SHA và giới hạn;không dùng result lịch sử như mới chạy.
- Không gọi thêm LLM để “lấy kết quả đẹp”. Các output live dùng trong defense giữ đúng9061450source.

## Checklist người trình bày

Trước buổi: bản PDF 38 trang cũ là lịch sử; dùng bản final theo build-validation.json. Kiểm deck16slides,cỡ chữ,đúngMockmode và downloadfolder. Trong buổi: nói rõsoftware/live/human evidence khác nhau. Sau buổi:lưu findings và humanapproval,không tự merge main.
