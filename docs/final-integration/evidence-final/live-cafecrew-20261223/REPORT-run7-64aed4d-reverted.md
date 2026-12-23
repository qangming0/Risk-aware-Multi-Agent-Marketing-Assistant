# CS311 CaféCrew · Lần 7 (23/12/2026): bản sửa nội dung cuối, ba lượt chạy thật trên Groq, quay lại 19d5275

## 0. Kết luận

**Quay lại 19d5275 (commit hoàn tác `303e64a`, là commit cuối cùng trên feature/ui-redesign; `git diff 19d5275 HEAD` rỗng), vì lượt đầy đủ thứ 2 thiếu Creative: cả hai câu trả lời Creative đều bị bộ kiểm tra từ chối (lần đầu `claim_span`, lần sửa `user_fact_provenance`), không phải lỗi 429, hạn mức, key hay mạng.** Trong 3 lượt đầy đủ, chỉ **2/3** lượt có đủ 5 agent (lượt 1 và lượt 3).

Bản mới đã thử là `64aed4d` (vẫn còn trong lịch sử). Code đã đóng băng ở `303e64a`, có nội dung giống hệt 19d5275.

## 1. Phần A, B, C

### Phần A: cài bản vá (0 đ)

- `git fetch`: nhánh feature/ui-redesign, cây sạch, HEAD = origin = `19d5275cb57d1b66c6dc7785e99d6f1e3396db22`.
- sha256 của file vá: `595b2199985711d47ffab39f02c2ba0d20e32d95566b5e2e011981d7e9b0c261`, khớp. Đã đọc hết bản vá trước khi áp: chỉ sửa đúng 14 file được phép (13 file sửa, 1 file mới `tests/test_final_answer_quality.py`), không gọi mạng, không đụng tới key.
- `git apply --check` rồi `git apply`: thành công.
- `scripts/offline_validate.py pytest -q`: **1209 passed**, 0 lượt gọi mạng (`external_network_attempts: 0`).
- `scripts/run_offline_matrix.py --output artifacts/matrix-20261223T161914+0700`: **22/22** job exit 0, 0 lượt gọi mạng.
- Commit `64aed4d01197c8edc8fa27afec7ddbe3d431c68f` "fix(live): plan first, no repeated questions, count discounts, mark impossible forecasts", đã push lên origin/feature/ui-redesign (`19d5275..64aed4d`). **NEW = 64aed4d.**

### Phần B: phát lại câu trả lời thật của lần 6 (0 đ)

Lệnh: `replay --from artifacts/live-3runs-20261223T155714+0700 --output artifacts/replay-20261223T162028+0700`. Exit code **0**, không có lỗi Python. 0 request, 0 đ. Quét key: CLEAN.

| Bản ghi lần 6 | Số câu trả lời thật | Kết quả phát lại | Agent xong | Bước khác với lúc chạy thật |
|---|---|---|---|---|
| run-1/trace-turn-1.json | 5 | PARTIAL | đủ 5 | Không bước nào đổi valid/invalid. Risk: "Acceptance with open gaps lowered to INSUFFICIENT_INFORMATION" |
| run-2/trace-turn-1.json | 5 | PARTIAL | đủ 5 | StrategyDecisionV1: valid → **invalid_output**: "The selected option costs 5.900.000 đ but the budget is 5.000.000 đ … Voucher giảm 20% … (giảm 20%: 300 voucher x 7.000 đ) = 2.100.000 đ" |
| run-3/trace-turn-1.json | 7 | PARTIAL | đủ 5 | Strategy lần đầu vẫn invalid; giờ có thêm lý do "The plan text gives the discount to every cup, so the 40 current customers get it too, but only 60 cups are counted". Risk: "Unrealistic forecast marked" |

Khác biệt so với lần 6, đúng như dự kiến: ở lần 6, run-1 và run-2 lượt 1 dừng ở trạng thái WAITING để hỏi lại; khi phát lại, cả hai đi thẳng tới PARTIAL, không hỏi. Voucher 20% trước đây ghi 0 đ nay được tính thành 2.100.000 đ, nên Strategy của run-2 bị trả lại vì vượt ngân sách. Đây là hành vi đúng.

### Phần C: một lượt chạy thật nửa sau (tail)

`artifacts/tail-20261223T162042+0700`: **đủ 5 agent (1/1)**, PARTIAL, kết luận rủi ro ACCEPTABLE_WITH_CONDITIONS. 4 request gọi API thật (3 bước đầu phát lại từ bản ghi, không gọi API), 50845 token, 0 lượt tìm, **533 đ**, 21.3 giây. Creative lần đầu bị từ chối (`claim_span`), lần sửa được nhận. Quét key: CLEAN. Vì vậy đã chạy tiếp phần D.

## 2. Ba lượt đầy đủ (phần D)

`artifacts/live-3runs-20261223T162113+0700`. Tổng: 27 request chữ, 295430 token, 9 lượt tìm, khoảng **5100 đ** theo giá niêm yết (3230 đ tiền chữ + 9 × 208 đ = 1872 đ tiền tìm). Script exit 1 vì chỉ 2/3 lượt có đủ 5 agent.

| Lượt | Đủ 5 agent | Kết quả | Kết luận rủi ro | Hỏi lại người dùng | Request | Giây | Tiền chữ (đ) | Tiền có 3 lượt tìm (đ) |
|---|---|---|---|---|---|---|---|---|
| 1 | CÓ | PARTIAL (đủ 5 agent) | ACCEPTABLE_WITH_CONDITIONS | Không (không WAITING) | 8 | 46.2 | 899 | 1523 |
| 2 | **KHÔNG** (thiếu Creative) | PARTIAL (thiếu agent) | REVISION_REQUIRED | Không (không WAITING) | 9 | 46.8 | 1124 | 1748 |
| 3 | CÓ | PARTIAL (đủ 5 agent) | REVISION_REQUIRED | Không (không WAITING) | 10 | 54.2 | 1207 | 1831 |

Lý do PARTIAL:
- **Lượt 1 (đủ 5 agent):** nghiên cứu chỉ xong một phần; bài viết chưa được đánh giá độc lập; kiểm tra tài chính ghi `feasibility: UNKNOWN`, vì Creative chép lại ba khoản chi của Strategy nên bị đánh dấu "Khoản chi trùng tên cần xác minh" (known_total_vnd = 0). Theo kế hoạch, tổng chi là 4.212.000 đ, nằm trong ngân sách.
- **Lượt 2 (thiếu agent):** Creative bị từ chối cả hai lần nên "Chưa làm được: bài viết"; nghiên cứu và đánh giá rủi ro chỉ xong một phần; Risk vẫn kết luận REVISION_REQUIRED sau khi Strategy đã sửa một lần. Tổng chi 2.770.000 đ, nằm trong ngân sách.
- **Lượt 3 (đủ 5 agent):** nghiên cứu và đánh giá rủi ro chỉ xong một phần; Risk vẫn kết luận REVISION_REQUIRED sau lần sửa kế hoạch. Tổng chi 4.310.000 đ, nằm trong ngân sách.

Không kế hoạch nào vượt ngân sách. Hai bản nháp Strategy vượt ngân sách (lượt 1: 38.372.000 đ, lượt 3: 24.670.000 đ) đều bị trả lại và đã được sửa.

**Áp quy tắc phần E:** điều kiện 1 không đạt (lượt 2 thiếu Creative, và lỗi không do 429, hạn mức, key hay mạng), nên làm theo trường hợp 2: `git revert --no-edit 64aed4d`. Sau đó `git diff 19d5275 HEAD` rỗng, `offline_validate.py pytest -q` cho **1178 passed** (0 lượt gọi mạng), rồi push (`64aed4d..303e64a`). **Commit cuối cùng: `303e64ad61ad0dc53113bd44a7ffc8ffd1919ac3`.**

## 3. Bảng theo request

Giá theo giá niêm yết (0.33 USD vào / 0.71 USD ra mỗi 1M token, 26000 đ/USD), lấy từ REPORT_DATA.md. Mọi request gọi API thật đều có usage, nên không có dòng "chưa xác định". Ba bước đầu của tail được phát lại từ bản ghi lần 6, không gọi API.

| Lượt | Agent | Bước | Lần đầu/lần sửa | Kết quả | Token vào | Token ra | Thời gian gọi (s) | Giá (đ) |
|---|---|---|---|---|---|---|---|---|
| tail 1 | Coordinator | CoordinatorDecisionV2 | lần đầu | valid | phát lại, không gọi API | phát lại, không gọi API | 0.0 | 0 (không gọi API) |
| tail 1 | Research | ResearchPlan | lần đầu | valid | phát lại, không gọi API | phát lại, không gọi API | 0.0 | 0 (không gọi API) |
| tail 1 | Research | ResearchReport | lần đầu | valid | phát lại, không gọi API | phát lại, không gọi API | 0.0 | 0 (không gọi API) |
| tail 1 | Strategy | StrategyDecisionV1 | lần đầu | valid | 7809 | 3393 | 7.0 | 130 |
| tail 1 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 9665 | 2276 | 5.4 | 125 |
| tail 1 | Creative | CreativeDecisionV1 | lần đầu | invalid_output | 11645 | 1687 | 3.8 | 131 |
| tail 1 | Creative | CreativeDecisionV1 | lần sửa | valid | 11905 | 2465 | 5.0 | 148 |
| đầy đủ 1 | Coordinator | CoordinatorDecisionV2 | lần đầu | valid | 2198 | 1750 | 3.8 | 51 |
| đầy đủ 1 | Research | ResearchPlan | lần đầu | valid | 2809 | 2094 | 4.6 | 63 |
| đầy đủ 1 | Research | ResearchReport | lần đầu | valid | 6609 | 3309 | 6.3 | 118 |
| đầy đủ 1 | Strategy | StrategyDecisionV1 | lần đầu | invalid_output | 7616 | 4057 | 6.9 | 140 |
| đầy đủ 1 | Strategy | StrategyDecisionV1 | lần sửa | valid | 7947 | 2840 | 4.9 | 121 |
| đầy đủ 1 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 8842 | 2374 | 4.8 | 120 |
| đầy đủ 1 | Creative | CreativeDecisionV1 | lần đầu | invalid_output | 10652 | 2143 | 5.4 | 131 |
| đầy đủ 1 | Creative | CreativeDecisionV1 | lần sửa | valid | 10912 | 3327 | 6.4 | 155 |
| đầy đủ 2 | Coordinator | CoordinatorDecisionV2 | lần đầu | valid | 2198 | 1327 | 2.7 | 43 |
| đầy đủ 2 | Research | ResearchPlan | lần đầu | valid | 2668 | 1883 | 3.4 | 58 |
| đầy đủ 2 | Research | ResearchReport | lần đầu | valid | 7563 | 3030 | 5.5 | 121 |
| đầy đủ 2 | Strategy | StrategyDecisionV1 | lần đầu | valid | 7993 | 3745 | 6.1 | 138 |
| đầy đủ 2 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 10165 | 2460 | 4.5 | 133 |
| đầy đủ 2 | Strategy | StrategyDecisionV1 | lần đầu | valid | 11436 | 4534 | 8.9 | 182 |
| đầy đủ 2 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 13564 | 1970 | 4.2 | 153 |
| đầy đủ 2 | Creative | CreativeDecisionV1 | lần đầu | invalid_output | 12629 | 2101 | 4.1 | 147 |
| đầy đủ 2 | Creative | CreativeDecisionV1 | lần sửa | invalid_output | 12889 | 2079 | 4.3 | 149 |
| đầy đủ 3 | Coordinator | CoordinatorDecisionV2 | lần đầu | valid | 2198 | 1649 | 3.1 | 49 |
| đầy đủ 3 | Research | ResearchPlan | lần đầu | valid | 2684 | 1740 | 3.3 | 55 |
| đầy đủ 3 | Research | ResearchReport | lần đầu | valid | 6974 | 2602 | 5.5 | 108 |
| đầy đủ 3 | Strategy | StrategyDecisionV1 | lần đầu | valid | 7470 | 3762 | 7.3 | 134 |
| đầy đủ 3 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 9145 | 3965 | 8.1 | 152 |
| đầy đủ 3 | Strategy | StrategyDecisionV1 | lần đầu | invalid_output | 10914 | 3205 | 6.1 | 153 |
| đầy đủ 3 | Strategy | StrategyDecisionV1 | lần sửa | valid | 11268 | 2407 | 4.4 | 141 |
| đầy đủ 3 | Risk & Cost | RiskDecisionV1 | lần đầu | valid | 11937 | 2270 | 5.0 | 144 |
| đầy đủ 3 | Creative | CreativeDecisionV1 | lần đầu | invalid_output | 11870 | 1404 | 3.3 | 128 |
| đầy đủ 3 | Creative | CreativeDecisionV1 | lần sửa | valid | 12130 | 2123 | 5.1 | 143 |

Tìm kiếm Tavily: 9 lượt (3 mỗi lượt đầy đủ, tail không tìm), tất cả có kết quả. Nếu nằm trong 1000 lượt miễn phí mỗi tháng thì là 0 đ, nếu không thì 9 × 208 = 1872 đ. Script không biết đã dùng bao nhiêu lượt miễn phí.

### Ước tính trước so với đo thật

ESTIMATE MADE BEFOREHAND (chép nguyên văn):
- One tail run: about 400 to 900 đ.
- One full run: about 1300 to 1700 đ at list price including 3 searches (624 đ) when the app asks nothing, about 2600 đ when it asks one question. Three runs: about 4000 to 6500 đ.
- Whole session: about 4500 to 7500 đ. Hard cap 10000 đ.
- Groq charges are real. Tavily searches are 0 đ within the 1000 free credits per month, otherwise 208 đ each.

| Hạng mục | Ước tính | Đo thật | Nhận xét |
|---|---|---|---|
| Một lượt tail | 400–900 đ | 533 đ | trong khoảng |
| Lượt đầy đủ 1 (có 3 lượt tìm) | 1300–1700 đ | 1523 đ | trong khoảng |
| Lượt đầy đủ 2 | 1300–1700 đ | 1748 đ | cao hơn một chút (có một vòng Strategy sửa và Risk đánh giá lại, cộng hai lần Creative) |
| Lượt đầy đủ 3 | 1300–1700 đ | 1831 đ | cao hơn một chút (vòng sửa Strategy, thêm request sửa) |
| Ba lượt đầy đủ | 4000–6500 đ | 5100 đ | trong khoảng |
| Cả phiên (sổ `artifacts/ledger-run7.json`) | 4500–7500 đ, trần 10000 đ | **5633 đ** (533 + 5100) | trong khoảng, dưới trần |

Minh nên mở trang Usage của Groq (console.groq.com) và của Tavily để đối chiếu số tiền thật bị trừ với các con số trên.

## 4. Kiểm từng điểm đã sửa

Lưu ý: ba lượt này chạy trên code `64aed4d`, code đó đã bị hoàn tác.

| Điểm | Lượt 1 | Lượt 2 | Lượt 3 |
|---|---|---|---|
| (a) Không hỏi lại số liệu đã cho, không hỏi điều chưa ai biết | **KHÔNG ĐẠT**: không dừng để hỏi, nhưng phần bài viết yêu cầu "Cần bổ sung trước khi đăng: … Giá bán trung bình của cà phê muối riêng biệt", trong khi người dùng đã cho "Giá bán mỗi ly: 35.000 đồng". Phần này còn đòi cả "Chi phí chính xác để nhắm mục tiêu sinh viên trên Facebook ở Thủ Đức", là điều chưa ai biết trước | **ĐẠT**: không câu hỏi nào; "Thời gian đăng bài tối ưu" được đưa vào "Cần đo trong lúc chạy thử" | **ĐẠT**: không câu hỏi nào; "Cần bổ sung trước khi đăng: Tên quán; Ưu đãi cần quán xác nhận" là chỗ trống cho quán tự điền, không phải số liệu đã cho |
| (b) Câu mở đầu khớp kết luận, kế hoạch trước, nghiên cứu và nguồn sau | **KHÔNG ĐẠT** phần câu mở đầu: mở bằng "Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt." trong khi kết luận là "chấp nhận được nếu giữ đúng các điều kiện" (câu tiêu đề mới không hiện ra vì có khoản chi "trùng tên"). Thứ tự ĐẠT: Kế hoạch → Đánh giá → Điều kiện → Bài viết → Nghiên cứu → Nguồn | **ĐẠT**: "Kết quả chưa hoàn tất…" khớp với "Kết luận: cần điều chỉnh."; Kế hoạch → Đánh giá → Cần đo → Nghiên cứu → Nguồn | **ĐẠT**: "Kết quả chưa hoàn tất…" khớp với "Kết luận: cần điều chỉnh."; Kế hoạch → Đánh giá → Bài viết → Nghiên cứu → Nguồn |
| (c) Không có "placeholder", mã như (N4), hay câu báo caption đã xong khi còn chỗ trống | **KHÔNG ĐẠT**: không có "placeholder" hay (N…), nhưng ngay sau "Đây là bản nháp: quán điền các chỗ trong ngoặc vuông trước khi đăng." vẫn còn "Caption draft ready", trong khi bài còn "[Tên quán]" | ĐẠT một phần: câu trả lời không có "placeholder" hay (N…). Không có bài viết để kiểm câu báo xong (trace có "placeholder" 7 lần, nhưng chỉ trong dữ liệu nội bộ) | **KHÔNG ĐẠT**: "Caption draft ready" đứng ngay sau dòng "Đây là bản nháp…", trong khi bài còn "[Tên quán]" và "[ưu đãi cần quán xác nhận]" |
| (d) Mỗi điều kiện chỉ xuất hiện một lần | **KHÔNG ĐẠT**: khối "Các khoản chi" và dòng "Rủi ro: Mức thấp: Không đạt đủ lượng click…" in hai lần (dưới Kế hoạch và dưới Bài viết); hai điều kiện trùng ý "Theo dõi tỉ lệ chuyển đổi thực tế…" và "Thu thập dữ liệu thử nghiệm A/B … xác nhận tỷ lệ chuyển đổi" | **KHÔNG ĐẠT**: cùng một ý về tỷ lệ chuyển đổi lặp ở phần nhận xét ("thu thập dữ liệu thực tế về tỷ lệ chuyển đổi"), ở hai rủi ro ("Thu thập dữ liệu chuyển đổi click thực tế…", "Thực hiện thí điểm quảng cáo để đo lường tỷ lệ chuyển đổi") và ở yêu cầu sửa ("cung cấp bằng chứng về tỷ lệ chuyển đổi") | **KHÔNG ĐẠT** (nhẹ): cách giảm rủi ro "Thu thập dữ liệu chuyển đổi thực tế, tăng số click hoặc bổ sung kênh tiếp cận" gần như trùng với yêu cầu sửa "Cập nhật giả định chuyển đổi dựa trên dữ liệu thực địa, tăng mục tiêu click hoặc bổ sung kênh khác" |
| (e) Khoản giảm giá không bị tính 0 đ | **ĐẠT**: "Phiếu giảm 5k … (giảm 14%: 20 phiếu x 4.900 đ x 14 ngày): 1.372.000 đ" | **ĐẠT**: "Giảm 20% cho sinh viên … (giảm 20%: 5 ly x 7.000 đ x 14 ngày): 490.000 đ" | **ĐẠT**: "Giảm giá 10% … (giảm 10%: 30 ly x 3.500 đ x 14 ngày): 1.470.000 đ" |
| (f) Giả định vô lý được hệ thống đánh dấu | **KHÔNG ĐẠT**: Risk viết "tỷ lệ chuyển đổi từ 100 click sang 20 khách mới" (20% lượt bấm thành khách), nhưng không có "Hệ thống lưu ý" nào trong trace | KHÔNG ÁP DỤNG: không thấy giả định số nào vô lý (mục tiêu 54 khách, cần thêm 9 ly mỗi ngày, sức phục vụ 90) | **KHÔNG ĐẠT**: Risk tự ghi "Giả định chuyển đổi 1 % có thể không thực tế" (200 click/ngày × 1% ≈ 2 khách, trong khi cần thêm 14 ly mỗi ngày), nhưng hệ thống không thêm dòng "Hệ thống lưu ý" hay phép tính quảng cáo nào |

## 5. Nguyên văn câu trả lời người dùng thấy (cả ba lượt)

### Lượt đầy đủ 1 · lượt hội thoại 1 (PARTIAL)

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Mới xong một phần: nghiên cứu thị trường.
Chưa được đánh giá độc lập: bài viết.
Còn khoản chi chưa rõ số tiền: Khoản chi trùng tên cần xác minh: cpc quảng cáo facebook - mục đích: tiếp cận sinh viên (100 click x 600 đ x 14 ngày); Khoản chi trùng tên cần xác minh: in tờ rơi - mục đích: quảng cáo khuyến mãi (1000 tờ x 2.000 đ); Khoản chi trùng tên cần xác minh: phiếu giảm 5k - mục đích: khuyến khích thử sản phẩm (giảm 14%: 20 phiếu x 4.900 đ x 14 ngày).
Chưa xác minh Mục tiêu tăng số khách cụ thể: Không có số khách mục tiêu để tính hiệu quả kế hoạch

Kế hoạch đề xuất:
Chạy quảng cáo Facebook CPC nhắm sinh viên, phát phiếu giảm 5k cho 20 ly/ngày và in tờ rơi quảng cáo.

Mục tiêu: tăng khách buổi chiều 14‑17h lên 60 người/ngày trong 2 tuần. Ưu đãi: mỗi ngày tặng 20 phiếu giảm 5.000đ (giảm 14%) cho khách mới, giới hạn 20 phiếu/ngày. Tuần 1‑2: chạy quảng cáo Facebook CPC 100 click/ngày (600 đ/click) và phát 1.000 tờ rơi. Nhân viên marketing chuẩn bị tờ rơi, quản lý quảng cáo, ghi nhận số phiếu được sử dụng và số khách vào quán mỗi ngày. Đánh giá kết quả hằng ngày bằng tổng khách đến và số phiếu đã dùng.

Phép tính của hệ thống:
- Lãi gộp mỗi ly bán đúng giá: 35.000 đ - 12.000 đ = 23.000 đ.
- Ưu đãi giảm 14% chỉ áp dụng tối đa 20 ly mỗi ngày; mỗi ly ưu đãi còn lãi gộp 18.100 đ.
- Để bù khoản chi 4.212.000 đ cần bán thêm khoảng 184 ly trong 14 ngày, tức khoảng 14 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Mục tiêu: 60 khách mỗi ngày (hiện nay 40, sức phục vụ 90).
- Sau 7 ngày, nếu trung bình dưới 54 khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.
Các khoản chi:
- CPC quảng cáo Facebook - mục đích: tiếp cận sinh viên (100 click x 600 đ x 14 ngày): 840.000 đ (ước tính)
- Phiếu giảm 5k - mục đích: khuyến khích thử sản phẩm (giảm 14%: 20 phiếu x 4.900 đ x 14 ngày): 1.372.000 đ (ước tính)
- In tờ rơi - mục đích: quảng cáo khuyến mãi (1000 tờ x 2.000 đ): 2.000.000 đ (ước tính)
Tổng: 4.212.000 đ
Dự phòng chưa phân bổ: 788.000 đ
Rủi ro:
- Mức thấp: Không đạt đủ lượng click để thu hút 20 phiếu/ngày. Cách giảm: Điều chỉnh mục tiêu CPC và mở rộng nhắm địa lý nếu cần

Đánh giá rủi ro và chi phí:
Chiến lược có chi phí nằm trong ngân sách 5 triệu đồng và mục tiêu tăng 20 khách/ngày khả thi về khả năng phục vụ. Rủi ro lớn nhất là tỷ lệ chuyển đổi từ 100 click sang 20 khách mới có thể thấp, dẫn đến không đạt mục tiêu. Hãy theo dõi chặt chẽ số lượt click và số phiếu giảm giá được sử dụng trong những ngày đầu, điều chỉnh ngân sách quảng cáo hoặc số phiếu nếu cần.
Kết luận: chấp nhận được nếu giữ đúng các điều kiện.

Điều kiện để chấp nhận phương án:
- Theo dõi tỉ lệ chuyển đổi thực tế và điều chỉnh số click hoặc tăng ngân sách nếu cần
- Thu thập dữ liệu thử nghiệm A/B trên một nhóm nhỏ để xác nhận tỷ lệ chuyển đổi trước khi mở rộng
- Giám sát lợi nhuận hằng ngày, giảm số lượng phiếu hoặc điều chỉnh giá nếu lợi nhuận thấp

Bài viết đề xuất:
Hey sinh viên Thủ Đức, TP.HCM – gần khu đại học! Trong 2 tuần tới, ghé quán [Tên quán] từ 14‑17h để thưởng thức cà phê muối thơm ngon – hương vị mới lạ đang chờ bạn. Đừng bỏ lỡ!
Các khoản chi:
- CPC quảng cáo Facebook - mục đích: tiếp cận sinh viên (100 click x 600 đ x 14 ngày): 840.000 đ (ước tính)
- Phiếu giảm 5k - mục đích: khuyến khích thử sản phẩm (giảm 14%: 20 phiếu x 4.900 đ x 14 ngày): 1.372.000 đ (ước tính)
- In tờ rơi - mục đích: quảng cáo khuyến mãi (1000 tờ x 2.000 đ): 2.000.000 đ (ước tính)
Rủi ro:
- Mức thấp: Không đạt đủ lượng click để thu hút 20 phiếu/ngày. Cách giảm: Điều chỉnh mục tiêu CPC và mở rộng nhắm địa lý nếu cần
Cần bổ sung trước khi đăng: Số khách cần tăng cụ thể để đạt mục tiêu kinh doanh; Chi phí chính xác để nhắm mục tiêu sinh viên trên Facebook ở Thủ Đức; Giá bán trung bình của cà phê muối riêng biệt
Đây là bản nháp: quán điền các chỗ trong ngoặc vuông trước khi đăng.
Caption draft ready

Nghiên cứu thị trường:
- Quán cà phê gần khu đại học thu hút sinh viên buổi chiều bằng cách bố trí không gian mở, xanh mát và gần ký túc xá, tạo môi trường học tập và làm việc, như mô tả ở Laha Coffee và The Coffee House [E1, E2]. các mô tả vị trí và không gian cho thấy yếu tố thu hút, nhưng không có số liệu cụ thể về hiệu quả
- Gói quảng cáo Facebook tương tác tại TP.HCM có giá 5.000.000đ mỗi tháng, với chi phí 3.700đ cho mỗi tương tác và dự kiến 2.720 tương tác, cung cấp mức chi phí tham khảo cho ngân sách 5 triệu đồng [E3]. giá dựa trên gói dịch vụ, chưa chi tiết về nhắm mục tiêu sinh viên
- Chi phí trung bình cho mỗi lần nhấp chuột trên quảng cáo Facebook ở Việt Nam dao động 600‑900đ, cho phép ước tính chi phí CPC nếu muốn chạy quảng cáo nhắm sinh viên [E5]. giá chung cho toàn quốc, không phân khu vực Thủ Đức
- Giá ly cà phê tại một số quán gần khu Đại học Thủ Đức dao động từ 30.000đ đến 75.000đ [E6]. giá chung cho các loại cà phê, không cụ thể cho cà phê muối
- Giả thuyết: Một số quán khác trong khu vực liệt kê giá ly từ 10.000đ đến 100.000đ, cho thấy mức giá trung bình khoảng 30‑70k đồng [E7]. khoảng giá rộng, không xác định loại cà phê Con số 70 không có trong trích đoạn nguồn.

Chưa tìm thấy:
- Số khách cần tăng cụ thể để đạt mục tiêu kinh doanh
- Chi phí chính xác để nhắm mục tiêu sinh viên trên Facebook ở Thủ Đức
- Giá bán trung bình của cà phê muối riêng biệt

Lưu ý:
- Nguồn thu thập có thể không cập nhật mới nhất hoặc không chi tiết đến mức quán cụ thể
- Ngân sách 5 triệu đồng giới hạn phạm vi quảng cáo và khuyến mãi có thể thực hiện
- Nguồn thu thập không có ngày xuất bản, độ mới không xác định
Giả định: Sinh viên khu vực Thủ Đức có thói quen đến quán gần ký túc xá vào buổi chiều; Giá Facebook CPC/CPM ở VN áp dụng tương tự cho Thủ Đức; Giá cà phê trung bình ở các quán gần đại học phản ánh giá cà phê muối

Nguồn:
- [E1] Top 5 quán cà phê gần Làng Đại học cho sinh viên: https://www.nhatot.com/kinh-nghiem/quan-ca-phe-gan-lang-dai-hoc.html
- [E2] Khách đi ăn, la liệt laptop nằm 'giữ chỗ' trong quán cà phê TP.HCM - Tạp chí Tri thức: https://baomoi.com/khach-di-an-la-liet-laptop-nam-giu-cho-trong-quan-ca-phe-tp-hcm-c54264856.epi
- [E3] Bảng Giá Dịch Vụ Quảng Cáo Facebook Chuyên Nghiệp Giá Rẻ tại HCM: https://azseo.vn/dich-vu-chay-quang-cao-facebook-chuyen-nghiep-hcm
- [E5] Tất tần tật về phí quảng cáo Facebook bạn nên biết: https://burgerprints.com/vi/phi-quang-cao-facebook
- [E6] TOP 20+ Quán Cà Phê Thủ Đức Đẹp, Có View Sống Ảo, Yên Tĩnh Ở TP. HCM | Vincom: https://vincom.com.vn/trend/quan-ca-phe-thu-duc
- [E7] Danh sách top 20 quán cafe Thủ Đức có view cực đẹp, giá rẻ: https://thuytinhgiare.com/quan-cafe-thu-duc.html
```

### Lượt đầy đủ 2 · lượt hội thoại 1 (PARTIAL)

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Chưa làm được: bài viết. Bạn có thể gửi lại yêu cầu để đội ngũ thử lại.
Mới xong một phần: nghiên cứu thị trường, đánh giá rủi ro và chi phí.

Kế hoạch đề xuất:
Quảng cáo Facebook + in tờ rơi + giảm 20% cho sinh viên (giới hạn 5 ly/ngày)

Mục tiêu: tăng số khách buổi chiều (14‑17h) từ 40 lên ít nhất 54/ngày trong 2 tuần. Ưu đãi: giảm 20% cho sinh viên (tối đa 5 ly/ngày) và chạy quảng cáo Facebook nhắm sinh viên khu đại học. Tuần 1 (ngày 1‑7): đăng bài quảng cáo vào 13:30 hằng ngày, phát 300 tờ rơi tại khu đại học, ghi nhận số ly giảm và số khách mới. Tuần 2 (ngày 8‑14): duy trì quảng cáo, tiếp tục phát tờ rơi nếu cần, điều chỉnh nội dung dựa trên KPI ngày (số click, số khách thực tế). Người thực hiện: nhân viên marketing (quản lý quảng cáo, đo lường) + nhân viên pha chế (kiểm soát ưu đãi). Đếm kết quả mỗi ngày: tổng khách buổi chiều, số ly được giảm 20%, số click Facebook, chi phí thực tế.

Phép tính của hệ thống:
- Lãi gộp mỗi ly bán đúng giá: 35.000 đ - 12.000 đ = 23.000 đ.
- Ưu đãi giảm 20% chỉ áp dụng tối đa 5 ly mỗi ngày; mỗi ly ưu đãi còn lãi gộp 16.000 đ.
- Để bù khoản chi 2.770.000 đ cần bán thêm khoảng 121 ly trong 14 ngày, tức khoảng 9 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Mục tiêu: 54 khách mỗi ngày (hiện nay 40, sức phục vụ 90).
- Sau 7 ngày, nếu trung bình dưới 49 khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.
Các khoản chi:
- Quảng cáo Facebook - mục đích: thu hút sinh viên tới cửa hàng (150 click x 800 đ x 14 ngày): 1.680.000 đ (ước tính)
- In tờ rơi - mục đích: quảng bá khuyến mãi 20% cho sinh viên (300 tờ x 2.000 đ): 600.000 đ (ước tính)
- Giảm 20% cho sinh viên - mục đích: thu hút khách mới (giới hạn 5 ly/ngày) (giảm 20%: 5 ly x 7.000 đ x 14 ngày): 490.000 đ (ước tính)
Tổng: 2.770.000 đ
Dự phòng chưa phân bổ: 2.230.000 đ
Giả định: Giá bán mỗi ly là 35.000 đồng, giá vốn 12.000 đồng; Số khách hiện tại buổi chiều khoảng 40/ngày

Đánh giá rủi ro và chi phí:
Kế hoạch hiện có rủi ro tài chính lớn do dự báo doanh thu dựa trên tỷ lệ chuyển đổi click không có bằng chứng. Bạn cần thu thập dữ liệu thực tế về tỷ lệ chuyển đổi Facebook sang khách trước khi triển khai toàn bộ chiến dịch. Đánh giá lại dự báo lợi nhuận dựa trên dữ liệu thực tế để tránh chi phí quảng cáo không hiệu quả.
Rủi ro:
- Mức cao: Dự báo doanh thu không thực tế. Cách giảm: Thu thập dữ liệu chuyển đổi click thực tế và điều chỉnh dự báo trước khi chi tiêu.
- Mức cao: Giả định chuyển đổi không được chứng minh. Cách giảm: Thực hiện thí điểm quảng cáo để đo lường tỷ lệ chuyển đổi.
Kết luận: cần điều chỉnh.
Cập nhật dự báo tài chính dựa trên dữ liệu thực tế và cung cấp bằng chứng về tỷ lệ chuyển đổi click sang khách.

Cần đo trong lúc chạy thử, vì chưa ai biết trước:
- Thời gian đăng bài tối ưu để tiếp cận sinh viên buổi chiều

Nghiên cứu thị trường:
- Không gian rộng rãi, có máy lạnh, quạt và bàn dài phù hợp giúp sinh viên ở lại quán lâu hơn [E1]. Nguồn blog, mô tả không gian và tiện nghi, không có số liệu, độ tin cậy trung bình
- Quán có thể hợp tác với các câu lạc bộ, đội nhóm trong khu vực để đưa ra gói ưu đãi đặc biệt cho sinh viên [E1]. Blog đề xuất hợp tác, không có bằng chứng thực tiễn
- Giảm 20% cho sinh viên vào các buổi Thứ Hai được đề xuất trong mẫu nội dung quảng cáo [E4]. Mẫu quảng cáo, không chắc áp dụng thực tế, nguồn không chuyên
- Có thể áp dụng giảm giá cho sinh viên khi xuất trình thẻ sinh viên hoặc tặng ly miễn phí cho nhóm 4 người, như đề xuất trong bài viết [E3]. Bài viết chung, không nêu mức giảm cụ thể, nguồn blog
- Chi phí quảng cáo Facebook tại HCM dao động từ 600‑900 đồng mỗi lượt click, 3.700 đồng mỗi tương tác, gói dịch vụ chuyên nghiệp có giá 5.000.000 đồng mỗi tháng [E6, E7]. Bảng giá dịch vụ và ước tính chi phí chung, không phân biệt đối tượng sinh viên

Chưa tìm thấy:
- Thời gian đăng bài trên Facebook tối ưu để tiếp cận sinh viên buổi chiều
- Giá bán trung bình của cà phê muối tại các quán gần khu đại học ở Thủ Đức

Lưu ý:
- Các nguồn tìm được có thể là blog hoặc bài viết không chuyên, độ tin cậy trung bình
- Không có địa chỉ cụ thể nên không thể thu thập giá cà phê muối của đối thủ gần khu đại học
- Nguồn thông tin chủ yếu là blog, không có ngày xuất bản, độ tin cậy trung bình
Giả định: Giá và chi phí quảng cáo không thay đổi nhanh trong thời gian ngắn

Nguồn:
- [E1] LÀM THẾ NÀO ĐỂ THU HÚT SINH VIÊN ĐẾN QUÁN CỦA BẠN?: https://salekit.milanocoffee.com.vn/lam-the-nao-de-thu-hut-sinh-vien-den-quan-cua-ban
- [E3] Mở quán cà phê 100tr - Chiến lược marketing hiệu quả - Autoshop: https://autoshop.com.vn/chia-se-kinh-nghiem/mo-quan-ca-phe-100tr-chien-luoc-marketing-hieu-qua
- [E4] 100+ Mẫu stt quảng cáo quán cafe siêu hay sáng tạo thu hút khách hàng: https://wionplatform.com/stt-quang-cao-quan-cafe-hay.html
- [E6] Bảng Giá Dịch Vụ Quảng Cáo Facebook Chuyên Nghiệp Giá Rẻ tại HCM: https://azseo.vn/dich-vu-chay-quang-cao-facebook-chuyen-nghiep-hcm
- [E7] Tất tần tật về phí quảng cáo Facebook bạn nên biết: https://burgerprints.com/vi/phi-quang-cao-facebook
```

### Lượt đầy đủ 3 · lượt hội thoại 1 (PARTIAL)

```text
Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.
Mới xong một phần: nghiên cứu thị trường, đánh giá rủi ro và chi phí.

Kế hoạch đề xuất:
Kết hợp quảng cáo Facebook, tờ rơi và giảm giá 10% cho 30 ly mỗi ngày trong khung giờ 14‑17h.

Triển khai chiến dịch 2 tuần (14‑17h) với ba biện pháp: 1) Quảng cáo Facebook 200 click mỗi ngày, chi phí 800 đ/click, trong 14 ngày; 2) Phát 300 tờ rơi tới khu vực trường, một lần; 3) Giảm giá 10 % cho tối đa 30 ly mỗi ngày (đến 14 ngày). Nhân viên A quản lý quảng cáo, nhân viên B phát tờ rơi và ghi nhận doanh thu. Đếm số khách vào quán mỗi ngày, so sánh với mục tiêu 55 khách/ngày và điều chỉnh nếu cần.

Phép tính của hệ thống:
- Lãi gộp mỗi ly bán đúng giá: 35.000 đ - 12.000 đ = 23.000 đ.
- Ưu đãi giảm 10% chỉ áp dụng tối đa 30 ly mỗi ngày; mỗi ly ưu đãi còn lãi gộp 19.500 đ.
- Để bù khoản chi 4.310.000 đ cần bán thêm khoảng 188 ly trong 14 ngày, tức khoảng 14 ly mỗi ngày (giả định mỗi khách mới mua một ly).
- Mục tiêu: 55 khách mỗi ngày (hiện nay 40, sức phục vụ 90).
- Sau 7 ngày, nếu trung bình dưới 54 khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.
Các khoản chi:
- Quảng cáo Facebook - mục đích: thu hút sinh viên tới quán (200 click x 800 đ x 14 ngày): 2.240.000 đ (ước tính)
- Tờ rơi - mục đích: quảng bá ưu đãi tới sinh viên (300 tờ) (300 tờ x 2.000 đ): 600.000 đ (ước tính)
- Giảm giá 10% - mục đích: khuyến khích mua trong khung giờ 14‑17h (tối đa 30 ly/ngày) (giảm 10%: 30 ly x 3.500 đ x 14 ngày): 1.470.000 đ (ước tính)
Tổng: 4.310.000 đ
Dự phòng chưa phân bổ: 690.000 đ

Đánh giá rủi ro và chi phí:
Kế hoạch hiện vẫn có rủi ro tài chính lớn do giả định chuyển đổi quảng cáo quá thấp, nên cần cập nhật tỷ lệ chuyển đổi thực địa và điều chỉnh mục tiêu click hoặc thêm kênh khác. Đồng thời, cần lập quy trình quản lý tờ rơi và voucher, và thu thập báo giá chính xác cho quảng cáo và in ấn. Kiểm tra đầu tiên là xác thực giả định chuyển đổi và dự toán chi phí thực tế.
Rủi ro:
- Mức cao: Doanh thu không bù chi phí do tỷ lệ chuyển đổi quảng cáo thấp. Cách giảm: Thu thập dữ liệu chuyển đổi thực tế, tăng số click hoặc bổ sung kênh tiếp cận, và điều chỉnh mục tiêu bán hàng.
Kết luận: cần điều chỉnh.
Cập nhật giả định chuyển đổi dựa trên dữ liệu thực địa, tăng mục tiêu click hoặc bổ sung kênh khác để đạt 13 khách mới mỗi ngày.; Phân công rõ ràng, thiết lập quy trình kiểm soát số lượng flyer và voucher, hoặc giảm số lượng nếu nhân lực hạn chế.; Thu thập báo giá thực tế từ nhà cung cấp quảng cáo và nhà in tại Thủ Đức.; Đảm bảo dự phòng 10 % chi phí phát sinh hoặc giảm chi phí flyer.

Bài viết đề xuất:
Quán chúng tôi, [Tên quán], nằm tại Thủ Đức, TP.HCM, gần khu đại học. Sản phẩm chủ lực là cà phê muối, hương vị độc đáo thu hút sinh viên. Mục tiêu của chiến dịch là tăng lượng khách buổi chiều (14‑17h) trong 2 tuần tới. Ngân sách marketing 5 triệu đồng. Đến thưởng thức cà phê muối trong khung giờ 14‑17h và nhận [ưu đãi cần quán xác nhận] – chỉ áp dụng 30 ly mỗi ngày. Hãy đến [Tên quán] và trải nghiệm!
Cần bổ sung trước khi đăng: Tên quán; Ưu đãi cần quán xác nhận
Đây là bản nháp: quán điền các chỗ trong ngoặc vuông trước khi đăng.
Caption draft ready

Nghiên cứu thị trường:
- Quán cà phê có thể thu hút sinh viên buổi chiều bằng cách tạo không gian rộng rãi, mát mẻ với máy lạnh và bàn dài cho nhóm, đồng thời hợp tác với các câu lạc bộ để đưa ra gói ưu đãi đặc biệt [E1]. Thông tin từ blog cung cấp các chiến lược chung, chưa có số liệu địa phương
- Mô hình không gian mở, có cây xanh và luồng không khí tự nhiên giúp giảm cảm giác ngột ngạt ngay cả trong giờ cao điểm, thu hút sinh viên đến quán [E2]. Mô tả thực tế của quán gần đại học, nhưng không có dữ liệu về thời gian chiều
- Chi phí quảng cáo Facebook trung bình ở Việt Nam dao động 600‑900 đồng cho mỗi lần nhấp chuột và 450‑700 đồng cho mỗi lượt xem video [E5]. Giá tham khảo chung, không phân biệt khu vực Thủ Đức và không có ngày xuất bản
- Quán cà phê Ông Bầu giảm 30 % toàn menu từ 31/8 đến 2/9, thu hút đông sinh viên ở Đại học Sài Gòn [E7]. Khuyến mãi cụ thể nhưng ở Quận 5, không chắc áp dụng cho Thủ Đức
- Hợp tác với các câu lạc bộ sinh viên để đưa ra gói ưu đãi đặc biệt là một cách tiếp cận hiệu quả [E1]. Đề xuất từ blog, chưa có ví dụ thực tế tại Thủ Đức

Chưa tìm thấy:
- Chi phí trung bình cho quảng cáo flyer và poster tại Thủ Đức
- Thời gian và tần suất đăng bài trên mạng xã hội mà sinh viên phản hồi tốt vào buổi chiều

Lưu ý:
- Dữ liệu chi phí quảng cáo có thể thay đổi nhanh, nguồn thông tin thường là blog hoặc báo cáo không chính thức
- Không có thông tin chi tiết về các trường đại học cụ thể trong khu vực, nên kết quả có thể mang tính chung
- Nguồn thông tin chủ yếu là blog và trang không chính thức, không có ngày xuất bản
Giả định: Giả định sở thích và hành vi của sinh viên ở Thủ Đức tương đồng với các khu vực khác

Nguồn:
- [E1] LÀM THẾ NÀO ĐỂ THU HÚT SINH VIÊN ĐẾN QUÁN CỦA BẠN?: https://salekit.milanocoffee.com.vn/lam-the-nao-de-thu-hut-sinh-vien-den-quan-cua-ban
- [E2] Top 5 quán cà phê gần Làng Đại học cho sinh viên: https://www.nhatot.com/kinh-nghiem/quan-ca-phe-gan-lang-dai-hoc.html
- [E4] Bảng giá chạy quảng cáo Facebook cập nhật mới nhất: https://lolo.vn/en/latest-updated-facebook-advertising-price-list
- [E5] Tất tần tật về phí quảng cáo Facebook bạn nên biết: https://burgerprints.com/vi/phi-quang-cao-facebook
- [E7] Cà phê Ông Bầu đến với sinh viên | Giáo dục Việt Nam: https://giaoduc.net.vn/ca-phe-ong-bau-den-voi-sinh-vien-post212058.gd
```

## 6. Lỗi còn lại (chỉ ghi, không sửa)

1. **Creative bị từ chối ở lần trả lời đầu:** cả 4 lần đầu (tail, lượt 1, 2, 3) đều sai `claim_span` (câu trích trong `draft.claims` không khớp từng chữ với `draft.text`). Ở lượt 2, lần sửa lại sai `user_fact_provenance`, nên lượt đó thiếu Creative. Đây là lý do quay lại 19d5275.
2. **Creative chép lại khoản chi của Strategy** (lượt 1 và tail). Kiểm tra tài chính coi đó là "Khoản chi trùng tên cần xác minh" và ghi `feasibility: UNKNOWN`, `known_total_vnd: 0`. Hệ quả: câu mở đầu mới không hiện ra, còn khoản chi và rủi ro bị in hai lần.
3. **"Caption draft ready" (tiếng Anh) vẫn hiện ra khi còn chỗ trống**, vì bộ lọc mới chỉ nhận các cụm tiếng Việt như "hoàn thành".
4. **Giả định vô lý không được hệ thống đánh dấu:** lượt 1 có "100 click → 20 khách mới", lượt 3 có giả định chuyển đổi 1%. Không có dòng "Hệ thống lưu ý" nào trong cả ba trace, vì các hàm đánh dấu chỉ nhận vài dạng câu nhất định, và ở lượt 1 và 3 Strategy không có `assumptions`.
5. **Lượt 2: bộ lọc "người dùng đã cho" xóa nhầm một khoảng trống:** "Not a gap, the user stated it: Giá bán trung bình của cà phê muối tại các quán cạnh tranh". Giá của quán cạnh tranh không phải giá bán của quán, người dùng chưa cho số này.
6. **Lượt 3: bài viết lộ số nội bộ** "Ngân sách marketing 5 triệu đồng" và "chỉ áp dụng 30 ly mỗi ngày", trái với yêu cầu trong prompt Creative ("Never reveal internal numbers such as … budget").
7. **Điều kiện và lời khuyên trùng ý** về tỷ lệ chuyển đổi vẫn xuất hiện nhiều lần ở cả ba lượt (xem 4d).
8. **Lượt 1:** phần trạng thái ghi "Chưa xác minh Mục tiêu tăng số khách cụ thể: Không có số khách mục tiêu…", trong khi kế hoạch đã đặt mục tiêu 60 khách mỗi ngày. Phần nghiên cứu còn hiện câu kỹ thuật "Con số 70 không có trong trích đoạn nguồn." cho chủ quán đọc.
9. **Strategy lần đầu đề xuất chi rất lớn:** lượt 1 đề xuất 38.372.000 đ ("2.500.000 đ x 14 ngày" cho quảng cáo), lượt 3 đề xuất 24.670.000 đ ("2000 click x 800 đ x 14 ngày"). Cả hai đều bị trả lại và đã sửa xong trong một lần.
10. **Risk kết luận REVISION_REQUIRED ở lượt 2 và 3 ngay cả sau một vòng sửa**, nên cả hai lượt kết thúc PARTIAL.

## 7. Bản dự phòng cho buổi báo cáo

Đề xuất **giữ bản dự phòng của lần 6: `artifacts/live-3runs-20261223T155714+0700/run-3/trace-turn-1.json`**. Lý do:
- Code hiện tại (`303e64a`) giống hệt 19d5275, và bản ghi đó được chạy đúng trên 19d5275. Ba lượt mới chạy trên `64aed4d`, code này đã bị hoàn tác, nên không đúng với code sẽ demo.
- Bản ghi đó đi đủ 5 agent trong một lượt hội thoại, Risk kết luận ACCEPTABLE_WITH_CONDITIONS, phép tính khớp, caption sạch. Điểm yếu đã ghi ở báo cáo lần 6: giảm giá 40 ly/ngày quá rộng, ngưỡng "0.5 khách/click" phi thực tế.

So với ba lượt mới:
- Lượt 1 mới cũng ACCEPTABLE_WITH_CONDITIONS, nhưng khoản chi và rủi ro bị in hai lần, phần tài chính ghi UNKNOWN, có "Caption draft ready" và giả định "100 click → 20 khách".
- Lượt 3 mới sắp xếp gọn và tính đúng giảm giá, nhưng Risk kết luận REVISION_REQUIRED và caption lộ ngân sách.
- Lượt 2 thiếu Creative.

Nếu cần một bản trong lần 7, lượt có nội dung hợp lý nhất là `artifacts/live-3runs-20261223T162113+0700/run-3/trace-turn-1.json` (đủ 5 agent, kế hoạch 4.310.000 đ, giảm giá giới hạn 30 ly/ngày và được tính tiền), nhưng phải nói rõ là chạy trên code đã hoàn tác.

Khi trình bày, phải gọi đây là **bản ghi của một lượt chạy thật, không phải chạy trực tiếp**.

## 8. File đã lưu và kết quả quét key

- `artifacts/matrix-20261223T161914+0700/` (validation.json, log của 22 job)
- `artifacts/replay-20261223T162028+0700/` (REPORT_DATA.md, results.json, trace-replay-{1,2,3}-1.json)
- `artifacts/tail-20261223T162042+0700/` (REPORT_DATA.md, results.json, trace-turn-1.json)
- `artifacts/live-3runs-20261223T162113+0700/` (REPORT_DATA.md, results.json, run-{1,2,3}/trace-turn-1.json, REPORT.md này)
- `artifacts/ledger-run7.json` (sổ chi phí: tail 533.3 đ, full 5099.9 đ, tổng 5633 đ)

Quét key: script báo **CLEAN** cho replay, tail và full. Lần quét riêng sau khi viết báo cáo (tìm mẫu `gsk_` và `tvly-` trong bốn thư mục trên, sổ chi phí và REPORT.md này): **CLEAN (0 file chứa mẫu key)**. File env không bị mở, in ra hay source; script tự đọc file và chỉ in CÓ/TRỐNG.

## Ghi chú

- Bản chạy demo này khác phiên bản đã đo trong thực nghiệm của báo cáo (runtime sản phẩm có bật product rules, chạy trên Groq gpt-oss-120b).
- Ba lượt trên cùng một kịch bản chỉ là quan sát nhỏ, **không đưa vào số liệu thực nghiệm của báo cáo**.
- Sau phiên này code đóng băng ở `303e64a` (nội dung giống 19d5275). Không có thay đổi code nào khác.
