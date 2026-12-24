# Kịch bản thuyết trình — 16 slides

> **Tài liệu cũ.** Đây là lời nói cho deck PPTX 16 slide trước đây. Buổi bảo vệ dùng `slides-beamer/main.pdf`; lời nói cho từng slide nằm trong phần `\note{...}` của các file `slides-beamer/sections/`. Bản demo hiện tại là `522a513` (1212 tests); các số 1014 và 984 bên dưới là mốc cũ.

Mục tiêu12–15phút cộngdemo/Q&A. Đọc số liệu theo source. Đây là companion notes; editable PPTX có text/layout,chartimages có SVG/source script riêng.

## Slide 01 — Risk-aware Multi-Agent Marketing Assistant

Giới thiệu tên đề tài và nhóm theo metadata có sẵn. Miền quán cà phê giúp tạo nhiệm vụ có constraint; mục tiêu chính là nghiên cứu coordination và decision-making của Agent.

Nhấn mạnh: Đề tài nghiên cứu điều phối AI Agent, không đo hiệu quả kinh doanh.

## Slide 02 — Vì sao nghiên cứu nhiều Agent?

Một caption có thể chỉ cần Creative. Kế hoạch có ngân sách cần proposer và reviewer. Ta hỏi việc thêm vai trò có tạo giá trị đủ bù token và failure hay không, chứ không đặt trước kết luận.

Nhấn mạnh: Không mặc định Multi-Agent tốt hơn Single-Agent.

## Slide 03 — Mục tiêu và câu hỏi nghiên cứu

Phân biệt RQ1 chất lượng quyết định, RQ2 cơ chế cộng tác và RQ3 tài nguyên. Test count không trả lời cả ba; chúng tôi giữ kết luận mở khi human evidence thiếu độ phân biệt.

Nhấn mạnh: Fixtures kiểm cơ chế; semantic quality cần output live và đánh giá đáng tin.

## Slide 04 — MVP quán cà phê / F&B

Đây là advisory prototype. Không tự chi tiền hoặc chạy chiến dịch. Mọi hình Mock đều có nhãn; COMPLETE chỉ là điều kiện runtime, không chứng nhận hiệu quả kinh doanh.

Nhấn mạnh: Mock demo là minh họa scripted; không phải live inference.

## Slide 05 — Kiến trúc Supervisor có giới hạn

Coordinator chọn semantic tasks; adapter và scheduler xác định relationships. Chỉ chạy specialists phù hợp. Shared state giữ actual products và evidence; năm vai trò có thể dùng một model.

Nhấn mạnh: 5 vai trò logic · shared state · execution tuần tự trong Python.

## Slide 06 — Năm vai trò và ranh giới

Strategy tạo allocation; Risk & Cost nhận đúng proposal để phản biện. Research chịu trách nhiệm evidence/handoff; Creative giữ unknowns và placeholders. Role separation không làm errors độc lập thống kê.

Nhấn mạnh: Risk & Cost review độc lập với Strategy; không tạo Agent thứ sáu.

## Slide 07 — Coordinator V2 → scheduler

Coordinator V2 bỏ graph trên wire và chỉ liệt kê tasks được chọn. Python giữ canonical Analysis để tái sử dụng scheduler. Historical interfaces còn riêng để không ghi lại baseline.

Nhấn mạnh: Compact contract không có dependencies hay tám inactive boxes.

## Slide 08 — Cộng tác: handoff và revision

Support hướng Research có một round; revision có một vòng sửa và review lại. Trong hình là đường logic/stub evidence. Không cố ý làm proposal sai để có sự kiện cộng tác.

Nhấn mạnh: Tối đa1Research support round +1revision/re-review; đây là sequence đã kiểm bằng stub.

## Slide 09 — Financial review và đổi ngân sách

Financial review dùng tổng do Python tính; unknown không chuyển zero. Browser5M→2M có identity mới. Zero-budget đã được sửa theo literal assignment và kiểm qua browser;không nói guard parse được mọi cách diễn đạt.

Nhấn mạnh: Unknown không là zero; review phải khớp proposal hiện tại. Zero-budget Mock đã sửa;before/after evidence được giữ.

## Slide 10 — Demo thật qua browser, chế độ Mock

Mở app_supervisor.py ở Mock, thực hiện caption, plan5M và follow-up2M. Tải trace/PNG rồi mở thật. Nêu before/after zero-budget và sự khác biệt giữa automated browser acceptance với human approval.

Nhấn mạnh: Chrome headless real round-trip; chưa có human acceptance; bugfix hẹp không đổi kiến trúc.

## Slide 11 — Thiết kế so sánh lịch sử

Dữ liệu C gồm6case×3configuration, một lần mỗi ca và local evidence. Runtime9061450 khác candidate cuối. Cùng trần không bảo đảm cùng chi phí; fixed order là một confound.

Nhấn mạnh: 6scenarios ×3configurations · Gemini3.1Flash-Lite · localevidence · runtime9061450.

## Slide 12 — Offline verification: đúng phạm vi

Gate hiện hành tại 4e9be3b (Python 3.14.7): 1014 tests + 4 subtests và 22 jobs kiểm implementation, zero external network. Hai thay đổi runtime sau consolidation: budget guard nhận “giảm xuống còn …”, và thông báo lỗi Coordinator nêu đúng loại lỗi thay vì luôn đổ cho cấu hình API (SYS09 live chưa chạy lại). Lượt “Đổi ngân sách còn 2 triệu” vẫn sinh ảnh do Mock router kế thừa poster; nói rõ đây là known issue. Bugfix đã thay runtime nên chạy một matrix mới;natural-language regression và browser cùng kiểm đường input từng bỏ sót. Không dùng số test làm quality score.

Nhấn mạnh: Gate hiện hành 1014 tests + 4 subtests/22 jobs, 0 live API call; protected assets nguyên vẹn. Số 984 là gate consolidation trước đó.

## Slide 13 — Live: outcomes và token cost

Execution11/18 khác answer COMPLETE2/18. Single6/6execution nhưng6PARTIAL. Agentic tốn58742token soSingle45360 vàStatic39062; không suy significance hoặc superiority.

Nhấn mạnh: 18runs;11execution-completed;2COMPLETE/13PARTIAL/3WAITING;60requests;143164tokens.

## Slide 14 — Failure analysis và giới hạn

23invalidresponses chia16semantic,3contextual,2schema,2adapter. Chỉ coi chúng là nhãn quan sát. Raw archive chưa có cục bộ nên exact field/root cause còn unknown.

Nhấn mạnh: 23invalid responses;16repairs. Nhãn validation không tự xác định root cause; raw archive thiếu.

## Slide 15 — Kết luận bảo thủ và việc còn mở

Đóng góp chủ yếu là kiến trúc nhẹ, bounded mechanisms và evidence-preserving tooling. Human391/393max không đủ ranking. Mockbudgetdefectđãđóng;rawarchive,calibration vàOffice/humanreviewvẫncần trướcacceptance.

Nhấn mạnh: Tài liệu nghiên cứu có thể trình bày trung thực; chưa đủ điều kiện merge main vô điều kiện.

## Slide 16 — Trao đổi và bảo vệ

Kết thúc bằng giới hạn và câu hỏi nghiên cứu. Thảo luận deterministic/runtime versus model semantics. Người dùng/ChatGPT quyết định bước tiếp;không tự merge main hoặc gọi model thêm.

Nhấn mạnh: Không có live call, experiment mới, main merge hoặc release/tag trong finalization.


Consolidation update for slide12 (lịch sử, snapshot 7e443c8; runtime hiện hành là `4e9be3b`, xem gate 1014 ở trên): runtime lúc đó d67f905;84 focused tests plus final canonical gate recorded in the consolidation summary. DIRECT provisional now uses straightline control flow;ambiguous budget message asks for one cap without API blame. No new live result or quality ranking. Historical budget defect remains preserved before/after evidence.
