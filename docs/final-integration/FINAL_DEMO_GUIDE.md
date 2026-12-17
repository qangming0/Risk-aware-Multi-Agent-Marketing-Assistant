# Kịch bản demo cuối — Mock, không API

Trình diễn cơ chế phần mềm, không trình diễn live intelligence. Browser Chrome thật đã tải sáu execution JSON và một PNG, mở đọc được. Caption/plan5M/follow-up2M hoạt động; zero-budget sau history từng thất bại,đã được sửa và kiểm browser trong bugfix closure. Matrix mới984tests+4subtests/22jobs gồm natural-language regressions;không dùng test count làm intelligence score.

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
|3|Đổi ngân sách còn 2 triệu và lập kế hoạch|Budget2M,allocation1.6M;“review identity mới,không carry approval cũ”. Lượt này vẫn sinh ảnh: Mock router kế thừa yêu cầu poster của lượt 2 (known issue), nói rõ khi demo|
|4|Lập kế hoạch marketing ngân sách 0 đồng|Sau correction:budget0,allocation0,reviewidentitymới;chỉ làMockfixture,không chứng nhận kinh doanh|
|4b|Hiện chi tiết,Agent Trace|Phân biệt raw compact decision/canonical plan/ROLE_POLICY/HANDOFF/review;event không phải intelligence score|
|5|Tải execution trace JSON;Tải hình ảnh khi có|Mở JSON/PNG sau tải;không chỉ chỉ vào nút|
|6|Mở evidence Research/stub đã lưu|Mở `docs/final-integration/evidence-final/finalization-20261217/m04-evidence-handoff.json` (có sẵn trong fresh clone). Đây là bản sao byte-identical của trace M04 tại source 7d4d2b3, loại EXISTING_STRUCTURED_STUB_LOCAL_EVIDENCE: Coordinator → Research → Strategy → Risk & Cost → Creative, evidence ID `E1`, nguồn `example.test`. Trace ghi `mode: live` vì chạy qua code path live với stub; không có API call thật. Chỉ ra event RESEARCH_HANDOFF/HANDOFF và evidence ID, không gọi đây là live run|
|7|Giải thích revision/re-review|Dùng test_actual_proposal_revision_and_rereview_once và sơ đồ4.2;không tạo proposal sai để ép sự kiện|
|8|Nêu PARTIAL/limits|Unknowncost không được chuyểnzero;DIRECT typed stub giữ PARTIAL và box hiển thị PARTIAL (“Một phần”);không giả vờ browser đã chạy fixture đó|

Research handoff và revision là bằng chứng authored stub hiện có, không đóng vai một browser session/live run mới. Clarification hợp lệ đã có targeted contract evidence nhưng không được chọn trong browser Mock hiện tại. Unsupported execution “Tự động thanh toán và chi tiền” trả BLOCKED,không phải clarification thành công.

## Lỗi đã xác nhận và giới hạn demo

Trước sửa tại0ba602f,sau5M→2M,query0đồngtrả5M/COMPLETE. Historicaltrace tại evidence-final/browser/04-zero* được giữ nguyên. Sau correction, evidence-final/bugfix-closure/03-zero* xác nhận cap0,allocation0 và review identity khác. Guard chỉ đọc literal budget rõ ràng,không chọn ngầm giữa alternatives;ambiguous input giữ PARTIAL thay approve theo cap cũ. Lỗi DIRECT provisional PARTIAL/FAILED cũng đã sửa thành PARTIAL/PARTIAL;true call failure vẫnFAILED.

Finalization 17/12/2026 (source `4e9be3b`, Mock, Python 3.14.7): có thể thêm câu “Ngân sách marketing của tôi giảm xuống còn 3 triệu đồng, lập kế hoạch” → budget 3M, allocation 2.4M, review mới, không ảnh. Khi Coordinator không phân tích được, thông báo nay nêu đúng loại lỗi (ví dụ mô hình không tạo được output đúng cấu trúc) thay vì luôn bảo kiểm tra cấu hình API; outcome vẫn PARTIAL. Demo Mock không tái hiện lỗi này; nếu được hỏi, dùng [SYS09_SCHEMA_FAILURE_NOTE.md](SYS09_SCHEMA_FAILURE_NOTE.md) và test `tests/test_sys09_schema_failure_regression.py`.

Không có claim live intelligence mới hoặc full natural-language financial parsing. Human acceptance và Office deck render vẫn pending.

## Dự phòng và troubleshooting

- Nếu browser/session không lên, kiểm đúng interpreter và app_supervisor.py;restart chỉ phục vụ demo mới,không đổi provider/model để che lỗi.
- Nếu trace download không có,giữ ảnh và errorlog;không tuyên bố round-trip thành công bằng AppTest.
- Nếu mất mạng,trình diễn Mock hoàn toàn local. Có thể dùng screenshot01/02/06 và ba trace đã lưu tại docs/final-integration/evidence-final/browser.
- Nếu source/setup khác candidate,ghi lại SHA và giới hạn;không dùng result lịch sử như mới chạy.
- Không gọi thêm LLM để “lấy kết quả đẹp”. Các output live dùng trong defense giữ đúng9061450source.

## Checklist người trình bày

Trước buổi: bản PDF 38 trang cũ là lịch sử; dùng bản final theo build-validation.json. Kiểm deck16slides,cỡ chữ,đúngMockmode và downloadfolder. Trong buổi: nói rõsoftware/live/human evidence khác nhau. Sau buổi:lưu findings và humanapproval,không tự merge main.
