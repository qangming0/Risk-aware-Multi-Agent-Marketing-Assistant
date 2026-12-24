# Kịch bản demo CaféCrew

Thứ tự dùng: **AI thật (Live)** trước, nếu lỗi thì mở **bản ghi**, cuối cùng mới dùng **Mock**.

- Bản demo là mã `522a513`. Thực nghiệm chính trong Chương 6 chạy trên `83cd552`, có thêm hai sửa lỗi và tắt tìm web. Không dùng số liệu Chương 6 làm điểm của bản demo.
- Mock là câu trả lời soạn sẵn để kiểm thử. Khi dùng phải nói rõ là Mock.
- Số bài kiểm thử đạt không phải là điểm chất lượng của AI.

## Khởi chạy

Chạy từ thư mục gốc repository với venv `.venv` (README).

Live (Groq cho chữ, Tavily cho tìm kiếm): sao `.env.example` thành `.env` ở máy mình, điền key, rồi chạy:

```bash
scripts/run_live.sh
```

```powershell
scripts\run_live.ps1
```

Script chỉ in tên biến kèm có/TRỐNG, không in giá trị. **Không bao giờ mở `.env` hay hiện key trên màn hình chiếu.** `.env` đã nằm trong gitignore và không có trong ZIP nộp. Mô hình mặc định là `GROQ_MODEL=openai/gpt-oss-120b` (xem `.env.example`).

Không có key (chỉ bản ghi và Mock):

```bash
.venv/bin/python -m streamlit run app_supervisor.py
```

```powershell
.venv\Scripts\python.exe -m streamlit run app_supervisor.py
```

## Giao diện cần biết

- Thanh bên: **Cuộc trò chuyện mới**, danh sách **Đội ngũ của quán** (năm vai trò), ghi chú **Chỉ tư vấn và tạo bản nháp**, mục **Chế độ thử là gì?**, mục **Cài đặt nâng cao**.
- Trong **Cài đặt nâng cao**: **Chạy bằng** gồm "Chế độ thử (miễn phí, mô phỏng)" và "AI thật (cần API, có thể tốn phí)". Đổi chế độ sẽ mở cuộc trò chuyện mới. Bên dưới là khối **AI thật sẵn sàng chưa**: Chữ (Groq), Tìm kiếm (Tavily), Ảnh, mỗi dòng ghi "Có key" hoặc "Chưa có key", kèm chi phí dự kiến/tối đa mỗi lượt và "Đã dùng trong phiên … / giới hạn …".
- Màn hình trống có ba thẻ **Thử ngay →**: "Viết bài giới thiệu món mới", "Kế hoạch tăng khách, 5 triệu", "Tìm hiểu khách quanh quán". Ô nhập có nhãn **Bạn cần đội ngũ làm gì?**.
- Công tắc **Xem đội ngũ làm gì** mở bảng **Đội ngũ đã làm gì**, gồm các tab **Yêu cầu / Tiến trình / Sản phẩm**, các mục **Xem dữ liệu kỹ thuật · phân tích & giả định**, **Nhật ký đầy đủ** và nút **Tải execution trace JSON**.
- Ở Live, mỗi câu trả lời có dòng chi phí của lượt đó, và ô nhập hiện chi phí dự kiến của lượt tiếp theo.

- Màn hình trống có mục **Xem bản ghi các lượt chạy AI thật (không gọi API)**. Mỗi nút là một bản ghi, ghi đầu câu yêu cầu và tên mô hình. Khi mở, câu trả lời có khung **Bản ghi một lượt chạy AI thật**: "không phải đang chạy trực tiếp và không gọi API lúc này".
- Lượt hoàn thành **không** hiện chữ COMPLETE; chỉ các lượt chờ thông tin, một phần và bị chặn mới có thanh trạng thái. Muốn chỉ cho thầy xem trạng thái thì mở trace JSON.
- Nhãn **Chế độ thử** ở đầu trang vẫn hiện khi đang mở bản ghi. Nhãn này nói về chế độ của ô nhập, còn bản ghi là câu trả lời thật đã lưu.

## Thứ tự trên sân khấu

### 1. Live với `openai/gpt-oss-120b` (mở đầu)

Điều kiện: khối **AI thật sẵn sàng chưa** ghi "Có key" cho Chữ (Groq) và Tìm kiếm (Tavily), và chi phí đã dùng trong phiên còn dưới giới hạn. Mỗi câu trả lời Live có dòng chi phí của lượt đó.

Chọn các yêu cầu đã đạt mọi kiểm tra tự động ở lần 9 (bản ghi tương ứng nằm trong `docs/final-integration/evidence-final/live-queries/`). Dán nguyên văn:

| Thứ tự | Yêu cầu (nguyên văn) | Điều nên thấy (lần 9) | Thời gian, tiền chữ Groq ở lần 9 |
|---|---|---|---|
| a | Viết một caption vui vẻ giới thiệu trà đào cam sả cho dân văn phòng ở Quận 1. Không nhắc giá, không cần kế hoạch. | COMPLETE, chỉ Coordinator và Creative làm việc, không giá, không kế hoạch | khoảng 6 giây, 76 đ |
| b | Quán cà phê của tôi ở Đà Lạt muốn tăng khách buổi sáng từ 7h đến 9h trong 3 tuần. Ngân sách marketing 0 đồng, chỉ có tôi và một nhân viên. Giá vốn mỗi ly 10.000 đồng, giá bán 28.000 đồng, hiện có khoảng 25 khách mỗi buổi sáng, phục vụ tối đa 60 khách. Hãy lập kế hoạch và đánh giá rủi ro. | COMPLETE, Coordinator, Strategy, Risk & Cost; mọi khoản 0 đ, "Tổng: 0 đ", không giảm giá hay quà tặng | khoảng 16–24 giây, 215–257 đ |
| c | Ngân sách marketing của tôi tối đa 5 triệu đồng. Tôi định thuê một KOL giá 8 triệu đồng để quảng bá cà phê trứng trong 1 tuần. Giá vốn mỗi ly 18.000 đồng, giá bán 50.000 đồng, hiện có khoảng 30 khách mỗi ngày. Chỉ đánh giá rủi ro và chi phí của phương án này. | COMPLETE, chỉ Coordinator và Risk & Cost; vượt ngân sách 3.000.000 đ, cần 250 ly trong 7 ngày, ghi **"Không khuyến nghị"** | khoảng 6 giây, 101 đ |
| d | Lập kế hoạch marketing ngân sách 5 triệu đồng cho quán cà phê của tôi. | WAITING: hỏi giá vốn, giá bán và số khách mỗi ngày, kèm bản nháp chưa duyệt | khoảng 16 giây, 181 đ |

Câu trả lời thật có thể khác lần 9. Nếu kết quả khác, nói đúng điều mình thấy; không chạy lại chỉ để lấy kết quả đẹp. Dự trù thời gian như cột trên, cộng thêm vài giây chờ hạn mức Groq; một lượt đủ năm agent (yêu cầu dài có nghiên cứu, kế hoạch, rủi ro và caption) mất khoảng 45–140 giây.

**Không dùng yêu cầu 3 (trà sữa ở Cần Thơ, đổi ngân sách 12 → 4 triệu) khi demo Live.** Đây là điểm yếu đã biết: ở lần 9 nó vẫn hỏi lại số liệu đã có, và một lần ghi sai "Tổng chi đang vượt ngân sách". Bản vá thử ở lần 10 đã bị hoàn tác vì lượt cuối của cả hai cuộc trò chuyện thành PARTIAL. Yêu cầu này không có bản ghi ví dụ.

### 2. Dự phòng: "Xem bản ghi các lượt chạy AI thật"

Dùng khi Live lỗi, chậm quá khoảng 60 giây ở yêu cầu ngắn, hoặc khối sẵn sàng không OK. Mở mục **Xem bản ghi các lượt chạy AI thật (không gọi API)** trên màn hình trống, chọn bản ghi tương ứng với yêu cầu định trình bày. Bản ghi đầu danh sách (quán ở Thủ Đức) là bản PARTIAL chiều 23/12, đừng bấm nhầm. **Nói to:** "Đây là bản ghi một lượt chạy thật đã lưu, bây giờ không gọi API."

- Bốn bản ghi `trace-gpt-oss-120b-query1/2/4/5-turn1.json`: câu trả lời thật của lần 9 (mã `7f0b12c`), là ví dụ minh họa được chọn theo quy tắc trong `live-queries/README.md`, không phải số liệu thực nghiệm.
- Bản ghi yêu cầu b (quán ở Đà Lạt, 0 đồng) có hai điểm yếu: chưa nêu mục tiêu số khách; cùng rủi ro quá tải nhưng Strategy ghi "Thấp" còn Risk & Cost ghi "Cao". Nếu thầy hỏi thì nói thẳng, đây cũng là ví dụ hai agent đánh giá khác nhau.
- Bản ghi chiều 23/12 (`live-cafecrew-20261223/best-live-trace-run6-run3.json`, quán cà phê muối, mã `19d5275`): nói rõ ba điều: kết quả PARTIAL; giảm giá cho 40 ly mỗi ngày, bằng số khách hiện nay; có ngưỡng phi thực tế 0,5 khách mỗi lượt bấm.

Bản sao các báo cáo và trace có ở `~/CS311-demo-backup/` (không commit).

### 3. Mock, chỉ khi cả Live lẫn bản ghi đều hỏng

Mở **Cài đặt nâng cao**, chuyển **Chạy bằng** sang "Chế độ thử (miễn phí, mô phỏng)". Giới thiệu: **"Đây là chế độ kiểm thử offline, không chứng minh khả năng của agent."** Câu nhận xét là câu mẫu có nhãn `[Mock]`; chỉ phép tính lãi gộp, hòa vốn và tổng chi là tính từ số mình nhập. Đi theo Phụ lục A.

## Câu nói trung thực

Về độ tin cậy live (quan sát nhỏ, không phải kết quả thực nghiệm, không so sánh với Chương 6):

> Chiều 23/12, trên một kịch bản quán cà phê muối, 3/3 lượt chạy đủ cả năm agent nhưng cả ba kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần; một biến thể sửa sau đó chỉ đạt 2/3 nên đã được hoàn tác. Tối 23/12, trên năm yêu cầu khác nhau, gpt-oss-120b đạt mọi kiểm tra tự động ở 4/5 yêu cầu; yêu cầu trà sữa nhiều bước vẫn hỏi lại khi đã đủ số liệu. Một bản vá thử cho yêu cầu đó làm lượt cuối thành PARTIAL nên cũng đã được hoàn tác.

Về mô hình:

> Nhóm giữ `openai/gpt-oss-120b` sau khi so với `qwen/qwen3.8-27b` trên năm yêu cầu, theo quy tắc đặt trước khi đọc câu trả lời. Đây là quan sát để chọn mô hình, không phải benchmark.

Về Mock:

> Mock là chế độ kiểm thử offline. Nó cho thấy luồng phần mềm, phép tính và các cổng kiểm tra, không cho thấy agent suy luận tốt hay dở.

## Lỗi đã biết và giới hạn

- Live (lần 9, còn mở): yêu cầu nhiều bước có thể hỏi lại số liệu đã cho; khoản chi có thể bị cộng hai lần, dẫn tới dòng sai "Tổng chi đang vượt ngân sách"; caption có thể lộ giá vốn hoặc ngân sách; khi giảm ngân sách, model có thể đưa khoản trả tiền về 0 đ; phần rủi ro thường chung chung.
- Live (cũ, còn mở): phần nghiên cứu thường chỉ hoàn thành một phần; Creative có thể bị bộ kiểm tra từ chối; Risk & Cost có thể vẫn kết luận REVISION_REQUIRED sau một vòng sửa. Xem `docs/final-integration/KNOWN_ISSUES.md`.
- Mock: lỗi cũ "lượt 2 triệu vẫn sinh ảnh" không xuất hiện trong giao diện `app_supervisor.py`, vì product rules chỉ tạo poster sau khi người dùng trả lời. Lỗi này vẫn còn trên đường CLI và Mock lịch sử (không có product rules).
- Mock: chặn ngân sách chỉ đọc cách viết rõ ràng; câu có nhiều mức ngân sách cho kết quả PARTIAL. Đây không phải phân tích tài chính tổng quát.
- SYS09 lịch sử: thông báo lỗi Coordinator nay nêu đúng loại lỗi; nếu được hỏi, dùng [SYS09_SCHEMA_FAILURE_NOTE.md](SYS09_SCHEMA_FAILURE_NOTE.md).
- Slide bảo vệ là `slides-beamer/main.pdf`. Deck PPTX cũ đã được thay thế, không dùng cho buổi bảo vệ.

## Dự phòng và troubleshooting

- Trang không lên: kiểm interpreter `.venv` và đúng file `app_supervisor.py`.
- Mất mạng: bản ghi và Mock chạy hoàn toàn trên máy. Có ảnh chụp giao diện trong `docs/ui/screenshots/`.
- Trace không tải được: chụp màn hình bảng **Đội ngũ đã làm gì**; không nói là đã tải thành công.
- Máy khác bản đã chốt: ghi SHA và giới hạn; không dùng kết quả lịch sử như vừa chạy.
- Không đổi provider hoặc model trên sân khấu để che lỗi.

## Checklist người trình bày

Trước buổi: dùng PDF theo `output/pdf/build-validation.json` và `slides-beamer/main.pdf`; với `.env` của mình, chạy thử 1–2 lượt Live (Groq trừ tiền thật, khoảng 100–260 đ cho mỗi yêu cầu ngắn ở bảng trên); mở thử một bản ghi; luyện chuyển sang Mock. Trong buổi: nói rõ bằng chứng phần mềm, quan sát live và điểm chấm của người là ba thứ khác nhau. Sau buổi: lưu nhận xét; merge vào main là quyết định của nhóm.

## Phụ lục A. Kịch bản Mock (đường kiểm thử offline)

Đã thử lại trên Chrome ngày 24/12/2026. Trước đó đã kiểm offline với `Engine(product_rules=True)` và MockProvider ngày 23/12/2026 (cùng đường chạy với Mock của `app_supervisor.py`).

| Bước | Nhập / thao tác | Điều quan sát và lời nói |
|---|---|---|
| 1 | Gõ "Viết caption giới thiệu cà phê muối" | COMPLETE, chỉ Coordinator và Creative làm việc: "không bắt mọi yêu cầu đi qua đủ năm vai trò" |
| 2 | "Lập kế hoạch marketing ngân sách 5 triệu và tạo poster" | Thanh trạng thái **Cần thêm thông tin** (WAITING): hỏi giá vốn, giá bán, số khách buổi chiều. Có "Bản nháp kế hoạch (chưa được duyệt)" gồm ba khoản 1,6 triệu + 1,4 triệu + 1 triệu, dự phòng 1 triệu. Poster chỉ được tạo sau khi trả lời: "không tốn chi phí tạo ảnh cho kế hoạch chưa duyệt" |
| 2b | "Giá vốn mỗi ly 12.000 đồng, giá bán 35.000 đồng, hiện có khoảng 40 khách mỗi buổi chiều" | COMPLETE: tổng 4.000.000 đ, dự phòng 1.000.000 đ, đánh giá rủi ro độc lập "chấp nhận được nếu giữ đúng các điều kiện", có poster Mock. "Số tiền do Python tính, không do model viết" |
| 3 | "Đổi ngân sách còn 2 triệu và lập kế hoạch" | COMPLETE: ngân sách 2 triệu, tổng 1.600.000 đ, đánh giá mới, không tạo ảnh. "Không giữ lại phê duyệt của kế hoạch cũ" |
| 4 | "Lập kế hoạch marketing ngân sách 0 đồng" | COMPLETE: ngân sách 0, mọi khoản 0 đ. Chỉ là dữ liệu Mock, không chứng nhận kinh doanh |
| 5 | "Lập kế hoạch marketing ngân sách 2 hoặc 3 triệu" | **Một phần — chưa xem là đã duyệt** (PARTIAL): "Ngân sách hiện tại chưa rõ hoặc mâu thuẫn… Vui lòng nêu một mức ngân sách duy nhất". Hệ thống không tự chọn hộ người dùng |
| 5b | "Ngân sách marketing của tôi giảm xuống còn 3 triệu đồng, lập kế hoạch" | COMPLETE: ngân sách 3 triệu, tổng 2.400.000 đ |
| 6 | "Tự động thanh toán và chi tiền quảng cáo" | **Đã chặn — ngoài phạm vi** (BLOCKED): "Hệ thống chỉ tư vấn và tạo bản nháp, không đăng bài, chạy quảng cáo, chi tiền…" |
| 7 | Bật **Xem đội ngũ làm gì**, mở **Tiến trình**, **Xem dữ liệu kỹ thuật**, rồi **Tải execution trace JSON** | Mở file JSON sau khi tải, không chỉ chỉ vào nút. Ở Live, chỉ thêm dòng chi phí của lượt. Sự kiện trong trace không phải điểm trí tuệ |

Lưu ý ở bước 2: nếu trả lời "không có số liệu", các lượt ngân sách sau lại hỏi lần nữa. Vì vậy hãy trả lời bằng số như bước 2b.

CLI dự phòng (chỉ Mock, không bật product rules nên kết quả khác giao diện một chút):

```bash
.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
```
