# CaféCrew — Design system

> Giao diện Streamlit của đồ án CS311 *Risk-aware Multi-Agent Marketing Assistant*.
> Tên "CaféCrew" chỉ dùng trên giao diện; báo cáo, slide và test giữ tên học thuật và tên vai trò tiếng Anh.

**Nguồn sự thật duy nhất:** [`ui/theme.py`](../../ui/theme.py). Mọi màu, cỡ chữ, khoảng cách, bo góc, bóng, breakpoint và bảng persona đều khai báo ở đó.

| Nơi dùng | Cách đồng bộ |
|---|---|
| `ui/workspace.css` | Chỉ dùng `var(--…)`. Các biến do `css_variables()` sinh lúc chạy và chèn trước file CSS. Test chặn mã hex trong CSS. |
| `.streamlit/config.toml` | Màu theme khớp `streamlit_theme()` (có test). |
| `docs/ui/design-tokens.json` | W3C Design Tokens, sinh bằng `python scripts/export_design_tokens.py`. `--check` và test báo lỗi nếu file lệch. |
| `ui/presentation.py`, `app.py` | Đọc `BRAND`, `PERSONAS`, `MODE_COPY`, `BOUNDARY` từ theme; không có mã hex. |

**Đổi tên sản phẩm:** sửa `BRAND["name"]` (và `tagline`, `page_title` nếu cần) trong `ui/theme.py`, chạy `python scripts/export_design_tokens.py`, rồi khởi động lại Streamlit.

![Màn hình đầu 1920×1080](screenshots/cafecrew-empty-1920.png)

| Máy tính bảng 1024 | Điện thoại 390 |
|---|---|
| ![1024](screenshots/cafecrew-empty-1024.png) | ![390](screenshots/cafecrew-empty-390.png) |

![Sau khi lập kế hoạch 5 triệu + poster, 1920](screenshots/cafecrew-plan-5m-1920.png)

## 1. Thương hiệu và giọng văn

- **Tên:** CaféCrew. **Tagline:** "Đội trợ lý marketing cho quán cà phê của bạn".
- **Linh vật:** tách cà phê mỉm cười, có hơi nước, nằm trên ô caramel (`ui/assets/mascot.svg`). Dùng làm logo ở sidebar, top bar và favicon.
- **Giọng văn:** gần gũi như người trong quán, câu ngắn, xưng "bạn", gọi "quán mình". Không dùng thuật ngữ kỹ thuật ở màn hình đầu. Không hứa hẹn những gì hệ thống không làm.
- **Luôn hiển thị:** chế độ đang chạy (thử hoặc AI thật), cảnh báo phí khi chạy AI thật, và ranh giới "Chỉ tư vấn và tạo bản nháp — không đăng bài, chạy quảng cáo hoặc chi tiền".

## 2. Bảng màu (đã đo tương phản WCAG)

| Chữ | Nền | Tỷ lệ |
|---|---|---|
| ink `#2B1D16` | cream `#FBF6EE` | 15.1:1 |
| muted `#6B5A4E` | cream `#FBF6EE` | 6.1:1 |
| muted `#6B5A4E` | surface `#FFFFFF` | 6.6:1 |
| placeholder `#7D6A5C` | surface `#FFFFFF` | 5.1:1 |
| trắng `#FFFFFF` | caramel-ink `#A85E2B` (nút chính) | 4.9:1 |
| caramel-deep `#8F4E22` | caramel-soft `#F6E5D6` (nút "Thử ngay") | 5.2:1 |
| ink `#2B1D16` | caramel `#C8743A` (nút sidebar) | 4.7:1 |
| warn-ink `#8A5A12` | warn-soft `#FCF3E3` (pill chế độ thử) | 5.4:1 |
| bad-ink `#A12828` | bad-soft `#FBEAEA` (AI thật, bị chặn) | 6.3:1 |
| ok `#2A7047` | ok-soft `#E6F2EA` (hoàn tất) | 5.2:1 |
| wait `#2B6CB0` | wait-soft `#E8F0FA` (chờ thông tin) | 4.7:1 |
| cream `#FBF6EE` | espresso `#2B1D16` (sidebar) | 15.1:1 |
| espresso-muted `#CDBBA7` | espresso `#2B1D16` | 8.7:1 |

Trạng thái không bao giờ chỉ dựa vào màu: luôn đi kèm biểu tượng và nhãn tiếng Việt. Thanh ngân sách dùng 4 màu ấm (`seg-1…4`); các khoản từ thứ năm trở đi dùng màu trung tính `seg-other`.
Lần này có chỉnh nhẹ ba màu so với v2 để đạt AA với chữ nhỏ: Người khảo sát `#2B7A8C → #287383`, Người lên kế hoạch `#3F7D4E → #3B7649`, `ok` `#2F7D4F → #2A7047`; ngoài ra nền soft của ba thành viên được làm sáng hơn.

## 3. Chữ

- Font **Be Vietnam Pro** (OFL), đóng gói sẵn trong `static/fonts`, không tải CDN. Icon dùng Material Symbols có sẵn trong Streamlit.
- Thang cỡ chữ (px): `xs 12 · sm 13 · md 14 · base 15 · lg 16 · xl 18 · 2xl 20 · 3xl 24 · 4xl 28 · 5xl 32`. Chữ thân bài 15–16, chữ phụ 13, không dùng cỡ dưới 12 (riêng số vé `#09` là 11, font mono).
- Độ đậm: 400 cho chữ thường, 600 cho nhãn, 700 cho H1, tên thương hiệu và số tiền.
- Số liệu dùng `tabular-nums`; tiền định dạng `4.000.000 ₫`.

## 4. Khoảng cách, bo góc, bóng, chuyển động

- Lưới 4/8: `space-1 4 · 2 8 · 3 12 · 4 16 · 5 20 · 6 24 · 7 28 · 8 32 · 10 40 · 12 48`.
- Bo góc: `sm 8` (control nhỏ), `md 12` (nút, ô), `lg 16` (thẻ), `xl 20` (hero), `pill`.
- Bóng: `card` (thẻ), `hover` (thẻ khi rê chuột), `raised` (tab đang chọn). Tất cả là bóng trung tính, không có ánh màu.
- Chuyển động: một đường cong `cubic-bezier(0.22, 1, 0.36, 1)`; 160 ms cho phản hồi, 420 ms cho các bước của rail. `prefers-reduced-motion` tắt toàn bộ chuyển động.
- Vùng chạm tối thiểu 44 px; viền focus 2 px màu caramel-ink.

## 5. Breakpoint và bố cục

| Tên | Độ rộng | Bố cục |
|---|---|---|
| Desktop | > 1024 | Hai cột: hội thoại và bảng "Đội ngũ đã làm gì". Màn hình đầu không có thanh cuộn ở 1920×1080 và 1440×900. Khi đã có tin nhắn, hai khung cạnh nhau tự cuộn (hội thoại luôn ở tin mới nhất), trang không cuộn. |
| Tablet | ≤ 1024 | Một cột. Hero xếp hình trên chữ; đội ngũ 3+2 căn giữa; chỉ trang cuộn, không có scroller lồng. |
| Điện thoại | ≤ 480 | Top bar xuống dòng; đội ngũ là một hàng vuốt ngang có scroll-snap; thẻ tình huống xếp dọc. |

Màn hình thấp (cao ≤ 960 hoặc ≤ 800 px) thu gọn hero và ẩn dòng mô tả vai trò. Ở 1366×768, trang được cuộn tối đa một thanh.

## 6. Thành phần (mỗi thành phần là một hàm trong `ui/presentation.py`, nhận dữ liệu thường, trả HTML đã escape)

| Thành phần | Hàm | Trạng thái |
|---|---|---|
| Top bar | `workspace_header(mode, state)` | Chế độ thử / AI thật; ranh giới tư vấn luôn hiện. Không phải heading. |
| Pill chế độ | `mode_pill`, `mode_note` | Chế độ thử (vàng ấm) · AI thật (đỏ, cảnh báo phí). Hiện ở top bar và dưới ô nhập. |
| Hero | `empty_conversation()`, `hero_art()` | Chỉ hiện ở màn hình trống; H1 duy nhất là lời chào. |
| Thẻ thành viên | `team_chips()`, `avatar()`, `crew_name()` | Tiêu đề tiếng Việt, tên tiếng Anh nhỏ, avatar và màu riêng. |
| Thẻ tình huống | `starter_card(title, prompt, art)` | Mặc định · hover (nhấc 2 px) · focus. Prompt tối đa 2 dòng, nút luôn nằm đáy, các thẻ cao bằng nhau. |
| Banner kết quả | `status_banner(state)` | Hoàn tất · Một phần (chưa duyệt) · Cần thêm thông tin · Đã chặn. Số đếm đọc từ State. |
| Rail bàn giao | `handoff_strip(state)` | Nằm ngang trong hội thoại, dọc trong bảng bên. Mỗi bước có số vé `#NN` đúng với bước sự kiện. |
| Đồng hồ ngân sách | `budget_summary`, `budget_brief`, `budget_meter` | Chỉ vẽ khi biết ngân sách > 0 và mọi khoản đều có số. Có trạng thái vượt ngân sách. |
| Chip rủi ro | trong `result_facts(result)` | Thấp · Trung bình · Cao; bấm để xem cách giảm thiểu. |
| Thẻ poster | `poster_card(path, mode)` | Chỉ hiện khi có file ảnh thật; ghi rõ ảnh minh họa của chế độ thử hay bản nháp từ AI thật. |
| Tab bảng bên | `requirement_ledger`, `trace_timeline`, `inspector_explainer` | Yêu cầu · Tiến trình · Sản phẩm; có trạng thái trống. |
| Sidebar | `brand_block`, `agent_roster`, `mode_explainer`, `brand_footer` | Roster hiện "Chưa tham gia" hoặc "N lượt giao việc" lấy từ State. |

## 7. Đội ngũ của quán (persona)

| Khóa | Tên hiển thị | Tiếng Anh (trace, báo cáo) | Màu | Avatar | Việc |
|---|---|---|---|---|---|
| `coordinator` | Quản lý quán | Coordinator | `#7B4B2A` | tạp dề + bìa kẹp hồ sơ | Nhận yêu cầu, chia việc và tổng hợp kết quả |
| `research` | Người khảo sát | Research | `#287383` | ghim bản đồ + kính lúp | Tìm hiểu khách và thị trường quanh quán |
| `strategy` | Người lên kế hoạch | Strategy | `#3B7649` | bảng phấn có mũi tên đi lên | Lên kế hoạch và chia ngân sách |
| `creative` | Nhà sáng tạo | Creative | `#B83280` | trái tim latte + cọ | Viết bài, làm poster nháp |
| `risk_cost` | Thủ quỹ | Risk & Cost | `#C2410C` | chồng xu | Soát chi phí và rủi ro |

Cách hiển thị: **"Thủ quỹ · Risk & Cost"**, tiếng Việt đứng trước, tiếng Anh nhỏ và nhạt. Avatar là SVG phẳng (`ui/assets/agents/*.svg`), mỗi file dưới 1,5 KB, vẽ cùng nét với linh vật; được nhúng bằng data URI vì `st.html` lọc bỏ thẻ `<svg>` inline.

## 8. Bảng từ ngữ (thuật ngữ → chữ trên giao diện)

| Thuật ngữ / nhãn cũ | Hiển thị mới |
|---|---|
| AI Marketing Team | CaféCrew |
| Mock · mô phỏng, không phải AI thật | Chế độ thử · dữ liệu mô phỏng, không phải AI thật |
| Live · API thật, có thể phát sinh phí | AI thật · có thể phát sinh phí API |
| Mock (không API) / Live (API thật) (lựa chọn) | Chế độ thử (miễn phí, mô phỏng) / AI thật (cần API, có thể tốn phí) |
| Chế độ | Chạy bằng |
| Cấu hình phiên | Cài đặt nâng cao (thu gọn mặc định) |
| Thực thi nhu cầu bổ trợ | Làm thêm cả việc nên làm (không bắt buộc) |
| Thông tin chế độ | Chế độ thử là gì? |
| Hiện chi tiết | Xem đội ngũ làm gì |
| Đội ngũ · Coordinator tổng hợp | Quản lý quán tổng hợp |
| Coordinator / Research / Strategy / Creative / Risk & Cost | Quản lý quán / Người khảo sát / Người lên kế hoạch / Nhà sáng tạo / Thủ quỹ |
| Ảnh minh họa từ Mock / Bản nháp từ Live | Ảnh minh họa của chế độ thử (Mock) / Bản nháp từ AI thật (Live) |
| Required / Recommended | Bắt buộc / Bổ trợ |
| execution trace | giữ nguyên trong nút tải ("Tải execution trace JSON"), vì test và hướng dẫn demo dùng đúng nhãn này |

## 9. Mang sang nền tảng khác

Token trong `docs/ui/design-tokens.json` dùng chung cho mọi nền tảng: Style Dictionary có thể sinh từ đó `ThemeData` cho Flutter, object theme cho React Native và biến CSS cho web. Tên, persona và chữ công bố chế độ nằm trong `$extensions["vn.cafecrew"]`.

| Thành phần | Mobile (Flutter / React Native) | Web (React) |
|---|---|---|
| Top bar | `AppBar` có logo và pill chế độ; ranh giới tư vấn là banner nhỏ dưới AppBar | Header cố định |
| Sidebar | `Drawer` (điện thoại), `NavigationRail` (tablet) | Sidebar thu gọn được |
| Hero | Màn hình chào: SVG (`flutter_svg` / `react-native-svg`) | Phần hero với `<img>` SVG |
| Thẻ thành viên | `ListView` cuộn ngang có snap | Grid 5 → 3+2 → cuộn ngang |
| Thẻ tình huống | `Card` + `FilledButton.tonal` | Card component, nút nằm đáy |
| Hội thoại và ô nhập | Danh sách đảo chiều (`reverse: true`) và ô nhập cố định đáy | Khung chat có `overflow-anchor` |
| Banner, rail, đồng hồ ngân sách | Widget riêng, nhận cùng dữ liệu `State` (JSON trace) | Component tương ứng |
| Bảng "Đội ngũ đã làm gì" | Bottom sheet với 3 tab | Panel bên phải với tab |
| Poster | Ảnh có thể phóng to, nút chia sẻ hoặc tải | Ảnh mở dialog, nút tải |

Mọi client đọc cùng một execution trace JSON. Giao diện chỉ hiển thị những gì có trong State và không tự bịa hoạt động, số liệu hay trạng thái.
