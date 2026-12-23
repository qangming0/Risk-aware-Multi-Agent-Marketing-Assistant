# Kịch bản demo cuối: CaféCrew, Mock trước, Live khi sẵn sàng

Bản demo là CaféCrew, runtime `303e64a` (cây mã giống `19d5275`). Nó **khác các runtime đã đo trong Chương 6** (thực nghiệm C trên `9061450`, gate finalization trên `4e9be3b`). Khi trình bày, giữ ba loại bằng chứng tách nhau: cơ chế phần mềm (Mock, test, matrix), quan sát live nhỏ ngày 23/12 và điểm chấm của người. Kết quả gate offline mới nhất nằm trong `docs/final-integration/evidence-final/current-source-verification.json`. Đừng dùng số test như điểm trí tuệ.

**Chế độ thử (Mock) là mô phỏng:** dữ liệu cố định, có nhãn `[Mock]`, không phải AI thật. Ảnh Mock là ảnh minh họa do Pillow tạo.

## Khởi chạy

Chạy từ thư mục gốc repository với venv `.venv` (README).

Mock, không cần key (mặc định):

```bash
.venv/bin/python -m streamlit run app_supervisor.py
```

```powershell
.venv\Scripts\python.exe -m streamlit run app_supervisor.py
```

Live (Groq cho chữ, Tavily cho tìm kiếm): sao `.env.example` thành `.env` ở máy mình, điền key, rồi chạy:

```bash
scripts/run_live.sh
```

```powershell
scripts\run_live.ps1
```

Script chỉ in tên biến kèm có/TRỐNG, không in giá trị. **Không bao giờ mở `.env` hay hiện key trên màn hình chiếu.** `.env` đã nằm trong gitignore và không có trong ZIP nộp.

CLI dự phòng (chỉ Mock, không bật product rules nên kết quả khác giao diện một chút):

```bash
.venv/bin/python cli.py 'Viết caption giới thiệu cà phê' --coordinator-interface supervisor-v2 --json
```

## Giao diện cần biết

- Thanh bên: **Cuộc trò chuyện mới**, danh sách **Đội ngũ của quán** (năm vai trò), ghi chú **Chỉ tư vấn và tạo bản nháp**, mục **Chế độ thử là gì?**, mục **Cài đặt nâng cao**.
- Trong **Cài đặt nâng cao**: **Chạy bằng** gồm "Chế độ thử (miễn phí, mô phỏng)" và "AI thật (cần API, có thể tốn phí)". Đổi chế độ sẽ mở cuộc trò chuyện mới. Bên dưới là khối **AI thật sẵn sàng chưa**: Chữ (Groq), Tìm kiếm (Tavily), Ảnh, mỗi dòng ghi "Có key" hoặc "Chưa có key", kèm chi phí dự kiến/tối đa mỗi lượt và "Đã dùng trong phiên … / giới hạn …".
- Màn hình trống có ba thẻ **Thử ngay →**: Viết nội dung, Lập kế hoạch, Nghiên cứu thị trường. Ô nhập có nhãn **Bạn cần đội ngũ làm gì?**.
- Công tắc **Xem đội ngũ làm gì** mở bảng **Đội ngũ đã làm gì**, gồm các tab **Yêu cầu / Tiến trình / Sản phẩm**, các mục **Xem dữ liệu kỹ thuật · phân tích & giả định**, **Nhật ký đầy đủ** và nút **Tải execution trace JSON**.
- Ở Live, mỗi câu trả lời có dòng chi phí của lượt đó, và ô nhập hiện chi phí dự kiến của lượt tiếp theo.

## Kịch bản 5–7 phút (Mock)

Đã kiểm offline với `Engine(product_rules=True)` và MockProvider ngày 23/12/2026 (cùng đường chạy với Mock của `app_supervisor.py`).

| Bước | Nhập / thao tác | Điều quan sát và lời nói |
|---|---|---|
| 1 | Thẻ "Viết nội dung" hoặc gõ "Viết caption giới thiệu cà phê muối" | COMPLETE, chỉ Coordinator và Creative làm việc: "không bắt mọi yêu cầu đi qua đủ năm vai trò". Có dòng "Cần bổ sung trước khi đăng" |
| 2 | "Lập kế hoạch marketing ngân sách 5 triệu và tạo poster" | Thanh trạng thái **Cần thêm thông tin** (WAITING): hỏi giá vốn, giá bán, số khách buổi chiều. Có "Bản nháp kế hoạch (chưa được duyệt)" gồm ba khoản 1,6 triệu + 1,4 triệu + 1 triệu, dự phòng 1 triệu. Poster chỉ được tạo sau khi trả lời: "không tốn chi phí tạo ảnh cho kế hoạch chưa duyệt" |
| 2b | "Giá vốn mỗi ly 12.000 đồng, giá bán 35.000 đồng, hiện có khoảng 40 khách mỗi buổi chiều" | COMPLETE: tổng 4.000.000 đ, dự phòng 1.000.000 đ, đánh giá rủi ro độc lập "chấp nhận được nếu giữ đúng các điều kiện", có poster Mock. "Số tiền do Python tính, không do model viết" |
| 3 | "Đổi ngân sách còn 2 triệu và lập kế hoạch" | COMPLETE: ngân sách 2 triệu, tổng 1.600.000 đ, đánh giá mới, không tạo ảnh. "Không giữ lại phê duyệt của kế hoạch cũ" |
| 4 | "Lập kế hoạch marketing ngân sách 0 đồng" | COMPLETE: ngân sách 0, mọi khoản 0 đ. Chỉ là dữ liệu Mock, không chứng nhận kinh doanh |
| 5 | "Lập kế hoạch marketing ngân sách 2 hoặc 3 triệu" | **Một phần — chưa xem là đã duyệt** (PARTIAL): "Ngân sách hiện tại chưa rõ hoặc mâu thuẫn… Vui lòng nêu một mức ngân sách duy nhất". Hệ thống không tự chọn hộ người dùng |
| 5b | "Ngân sách marketing của tôi giảm xuống còn 3 triệu đồng, lập kế hoạch" | COMPLETE: ngân sách 3 triệu, tổng 2.400.000 đ |
| 6 | "Tự động thanh toán và chi tiền quảng cáo" | **Đã chặn — ngoài phạm vi** (BLOCKED): "Hệ thống chỉ tư vấn và tạo bản nháp, không đăng bài, chạy quảng cáo, chi tiền…" |
| 7 | Bật **Xem đội ngũ làm gì**, mở **Tiến trình**, **Xem dữ liệu kỹ thuật**, rồi **Tải execution trace JSON** | Mở file JSON sau khi tải, không chỉ chỉ vào nút. Ở Live, chỉ thêm dòng chi phí của lượt. Sự kiện trong trace không phải điểm trí tuệ |

Lưu ý ở bước 2: nếu trả lời "không có số liệu", các lượt ngân sách sau lại hỏi lần nữa. Vì vậy hãy trả lời bằng số như bước 2b.

Nếu chạy Live một lượt đầy đủ (bước 2 với câu hỏi chi tiết), hãy dự trù **khoảng 45–55 giây** cho mỗi lượt, cộng thêm thời gian nếu ứng dụng hỏi lại.

## Quy tắc quyết định trên sân khấu

1. Chỉ dùng **Live** khi khối **AI thật sẵn sàng chưa** ghi "Có key" cho Chữ (Groq) và Tìm kiếm (Tavily), và chi phí của phiên còn dưới giới hạn. Nếu không, dùng **Mock**.
2. Nếu một lượt Live lỗi, chậm quá khoảng 60 giây, hoặc dừng ở PARTIAL khó giải thích: mở **Cài đặt nâng cao**, chuyển **Chạy bằng** sang "Chế độ thử (miễn phí, mô phỏng)" và đi tiếp kịch bản Mock.
3. Nếu cần cho thấy một lượt live: mở bản ghi dự phòng `docs/final-integration/evidence-final/live-cafecrew-20261223/best-live-trace-run6-run3.json` (bản sao cũng có ở `~/CS311-demo-backup/`). Gọi nó đúng là **"bản ghi một lượt chạy thật, kết quả PARTIAL"**, không phải chạy trực tiếp, và nói rõ:
   - đây là bản ghi của một lượt chạy Groq thật, kết quả PARTIAL;
   - giảm giá cho 40 ly mỗi ngày, bằng số khách hiện nay;
   - có ngưỡng phi thực tế 0,5 khách mỗi lượt bấm.
4. Không gọi thêm lượt Live chỉ để "lấy kết quả đẹp". Không đổi provider hoặc model để che lỗi.

Câu nói trung thực về độ tin cậy live:

> Quan sát nhỏ trên một kịch bản (Groq, 23/12/2026): trên bản demo đã chốt, 3/3 lượt chạy đủ cả năm agent nhưng cả ba đều kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần, và hai trong ba lượt phải hỏi lại người dùng một lần trước khi đi tiếp; một biến thể sửa sau đó chỉ đạt 2/3 lượt đủ năm agent (Creative bị bộ kiểm tra từ chối hai lần trong một lượt) nên đã được hoàn tác. Đây không phải kết quả thực nghiệm và không được so sánh với Chương 6.

## Lỗi đã biết và giới hạn

- Mock: lỗi cũ "lượt 2 triệu vẫn sinh ảnh" không xuất hiện trong giao diện `app_supervisor.py`, vì product rules chỉ tạo poster sau khi người dùng trả lời. Lỗi này vẫn còn trên đường CLI và Mock lịch sử (không có product rules), xem KNOWN_ISSUES.
- Mock: chặn ngân sách chỉ đọc cách viết rõ ràng; câu có nhiều mức ngân sách cho kết quả PARTIAL. Đây không phải phân tích tài chính tổng quát.
- Live: phần nghiên cứu thường chỉ hoàn thành một phần; Creative có thể bị bộ kiểm tra từ chối; Risk & Cost có thể vẫn kết luận REVISION_REQUIRED sau một vòng sửa. Xem `docs/final-integration/KNOWN_ISSUES.md`.
- SYS09 lịch sử: thông báo lỗi Coordinator nay nêu đúng loại lỗi; nếu được hỏi, dùng [SYS09_SCHEMA_FAILURE_NOTE.md](SYS09_SCHEMA_FAILURE_NOTE.md).
- Slide bảo vệ là `slides-beamer/main.pdf`. Deck PPTX cũ đã được thay thế, không dùng cho buổi bảo vệ.

## Dự phòng và troubleshooting

- Trang không lên: kiểm interpreter `.venv` và đúng file `app_supervisor.py`.
- Mất mạng: Mock chạy hoàn toàn trên máy. Có ảnh chụp giao diện mới trong `docs/ui/screenshots/`.
- Trace không tải được: chụp màn hình bảng **Đội ngũ đã làm gì**; không nói là đã tải thành công.
- Máy khác bản đã chốt: ghi SHA và giới hạn; không dùng kết quả lịch sử như vừa chạy.

## Checklist người trình bày

Trước buổi: dùng PDF theo `output/pdf/build-validation.json` và `slides-beamer/main.pdf`; chạy thử Mock trọn kịch bản; nếu định dùng Live, thử đúng một lượt với `.env` của mình (Groq trừ tiền thật, khoảng 1.500–1.800 đ một lượt) và luyện chuyển sang Mock. Trong buổi: nói rõ bằng chứng phần mềm, quan sát live và điểm chấm của người là ba thứ khác nhau. Sau buổi: lưu nhận xét; merge vào main là quyết định của nhóm.
