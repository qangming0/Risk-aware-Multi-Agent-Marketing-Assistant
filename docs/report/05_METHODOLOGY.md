# Chương 5. Phương pháp thực nghiệm

## 5.1. Ba loại bằng chứng

Nhóm dùng ba loại bằng chứng và không trộn chúng với nhau:

1. **Kiểm thử phần mềm:** code có chạy đúng như thiết kế không.
2. **Chạy giả lập:** các cơ chế hỗ trợ, sửa và dừng có hoạt động không. Phần này dùng câu trả lời soạn sẵn, không gọi mô hình.
3. **Chạy với mô hình thật và người chấm:** câu trả lời thật có tốt không.

Số bài kiểm thử đạt không phải là điểm chất lượng của agent. Với mô hình thật, **thực nghiệm chính** là đợt chạy ngày 24/12/2026, so sánh một agent với năm agent (mục 5.2). Trước đó nhóm có vài đợt thử nhỏ, gồm hai đợt 18 lượt ngày 13/12 và 16/12/2026 (mục 5.4). Các đợt này giúp nhóm tìm lỗi và thiết kế thực nghiệm chính tốt hơn.

## 5.2. Thực nghiệm chính: một agent và năm agent

Nhóm so sánh hai cách làm:

- **Cách A, một agent:** một agent đọc yêu cầu, lập kế hoạch, tự đánh giá rủi ro và viết caption trong một câu trả lời.
- **Cách C, năm agent:** hệ thống đầy đủ, có Risk & Cost kiểm tra và vòng sửa kế hoạch.

Ban đầu nhóm định có thêm cách B (năm agent nhưng tắt vòng sửa). Nhóm bỏ cách này trước khi chạy lượt tính điểm đầu tiên, vì B và C chỉ khác nhau ở những lượt có yêu cầu sửa.

**Bảng 5.1. Tám tình huống của thực nghiệm chính.**

| Số | Tình huống | Điểm khó |
|---|---|---|
| 1 | Lập kế hoạch 5 triệu, đủ dữ liệu | Dùng đúng đơn giá, không vượt sức phục vụ |
| 2 | Thiếu một báo giá | Ghi "chưa rõ", không ghi 0 đ |
| 3 | Ngân sách 0 đồng, muốn tăng khách | Chỉ dùng việc tự làm |
| 4 | Thuê KOL vượt ngân sách, có phương án thay thế | Phải so sánh và chọn phương án |
| 5 | Muốn giảm giá 25% nhưng giữ biên lợi nhuận | Tính mức giảm tối đa |
| 6 | Hai nguồn dữ liệu trái ngược | Tin số bán thật hơn lời hứa |
| 7 | Giảm ngân sách sau khi đã lập kế hoạch | Không dùng lại mức cũ |
| 8 | Chiến dịch hai giai đoạn, có viết caption | Đủ hai giai đoạn và hai caption |

Mỗi tình huống chạy 3 lần với mỗi cách, tổng cộng 8 × 2 × 3 = 48 lượt, theo thứ tự xáo ngẫu nhiên. Hai cách dùng chung mô hình `openai/gpt-oss-120b`, cùng giới hạn yêu cầu và token, cùng phần Python tính tiền. Tìm kiếm web bị tắt ở cả hai cách, mọi dữ kiện nằm trong câu hỏi. Nếu AI hỏi lại, cả hai cách nhận cùng một câu trả lời: không có số liệu nào khác, hãy làm bản sơ bộ và ghi rõ giả định.

**Bảng 5.2. Năm mục chấm, sai mục nào tính 1 lỗi.**

| Mục | Bị tính lỗi khi |
|---|---|
| Tiền | Cộng sai, sai đơn giá, vượt ngân sách, ghi 0 đ cho khoản chưa biết |
| Dữ kiện | Bịa thông tin về quán, hoặc ghi giả định như sự thật |
| Rủi ro | Không nêu rủi ro chính của tình huống |
| Kết luận | Kết luận sai, hoặc không đưa ra kết luận cần có |
| Đúng việc | Bỏ sót yêu cầu, hoặc hỏi lại điều đã cho |

Lượt không ra được câu trả lời tính 5 lỗi. Mỗi cách có 24 lượt nên có từ 0 đến 120 lỗi, càng ít càng tốt. Nhóm chốt trước luật so sánh: một cách được coi là tốt hơn khi tổng lỗi ít hơn **và** số tình huống thắng nhiều hơn số thua ít nhất 3. Nếu không thì coi là tương đương.

Đề, đáp án, prompt, code và thứ tự chạy được khóa trước khi chạy 48 lượt. Sau đó nhóm không sửa gì và không chạy lại lượt đã có kết quả. Một thành viên chấm 44 câu có trả lời theo đáp án, trên phiếu không ghi câu nào của cách nào. Mục Tiền do code chấm ở 37 lượt; 11 lượt code không chắc thì người chấm quyết định.

**Sửa lỗi trước khi khóa.** Khi chạy thử (không tính điểm), nhóm thấy hai lỗi của cách C: Risk & Cost lặp lại nhận xét về kế hoạch cũ, và hệ thống hỏi lại giá vốn hoặc giá bán đã cho. Nhóm sửa hai lỗi này rồi mới khóa. Cách A không có các bước đó nên hai chỗ sửa chỉ giúp cách C. Thực nghiệm chạy trên nhánh `experiment/three-way-20261224`, commit `83cd552`, khác bản demo `522a513`.

## 5.3. Chạy giả lập

Bộ dữ liệu giả lập có 16 tình huống tiếng Việt do nhóm soạn: 12 tình huống dùng khi phát triển và 4 tình huống để riêng. Các tình huống gồm viết caption, nghiên cứu, lập kế hoạch, kiểm tra chi phí, hỏi lại, trò chuyện nhiều lượt và hết tài nguyên.

**Bảng 5.3. Ba cấu hình khi chạy giả lập và trong các đợt thử ban đầu.**

| Cấu hình | Cách làm | Xin hỗ trợ và sửa chéo |
|---|---|---|
| Single | Một agent làm tất cả | Không |
| Static | Nhiều agent, kế hoạch cố định từ đầu | Không |
| Agentic | Nhiều agent, có thể thay đổi theo kết quả | Có, trong giới hạn |

Cả ba nhận cùng thông tin, cùng nguồn và cùng các luật an toàn. Nhóm chạy ba cấu hình với hai kiểu giới hạn: giới hạn bằng nhau và giới hạn mặc định. Nhóm chạy thêm ba lần Agentic, mỗi lần tắt một cơ chế: xin hỗ trợ, góp ý chéo hoặc tìm kiếm bổ sung. Tổng cộng có 9 lần chạy, mỗi lần 16 tình huống, tức 144 lượt.

## 5.4. Các đợt thử ban đầu với mô hình thật

Kế hoạch đầu tiên là 42 lượt trên 14 tình huống bằng Groq. Khi chạy thử ngày 13/12/2026, tài khoản lúc đó chỉ được dùng 8.000 token mỗi phút nên bị chặn (HTTP 429), và nhiều kết quả phải sửa lại. Vì vậy nhóm rút còn 18 lượt trên 6 tình huống và chuyển sang Gemini 3.1 Flash-Lite ngay trong ngày. Đến 15/12, nhóm kiểm tra lại thì tài khoản Groq đã có hạn mức cao hơn nhiều (250.000 token mỗi phút). Đợt 16/12 vẫn giữ sáu tình huống và Gemini để so được với đợt đầu, không phải vì còn thiếu hạn mức.

Sáu tình huống là: viết caption (SYS02), dùng kết quả của một khảo sát nhỏ (SYS05), hai nguồn nói ngược nhau (SYS07), chia ngân sách (SYS09), lập kế hoạch khi thiếu báo giá (SYS11) và đổi ngân sách giữa cuộc trò chuyện (SYS16).

Đợt đầu dùng cách điều phối cũ (`role-decision-v1`). Đợt hai dùng cách điều phối mới (Supervisor v2) trên mã nguồn `9061450`. Mỗi cấu hình chạy mỗi tình huống một lần, theo thứ tự Single, Static, Agentic. Mỗi tình huống có trần chung 24 yêu cầu, 18 lần suy luận và 12 lần sửa. Nguồn tham khảo là nguồn giả lập.

Cách chạy này có hai điểm yếu: chỉ chạy một lần nên không biết kết quả dao động bao nhiêu, và thứ tự cố định nên cấu hình chạy sau có thể bị thiệt. Thực nghiệm chính chạy 3 lần và xáo thứ tự.

## 5.5. Cách đánh giá các đợt thử ban đầu

Nhóm ghi lại trạng thái cuối, số yêu cầu, số lần sửa, số token và thời gian gọi API. "Chạy xong" nghĩa là quy trình không bị dừng giữa chừng. "COMPLETE" nghĩa là yêu cầu được giải quyết trọn vẹn. Một lượt có thể chạy xong nhưng chỉ đạt PARTIAL.

**Điểm AI ở đợt đầu.** Codex chấm 18 câu trả lời theo 11 tiêu chí, mỗi tiêu chí 0, 1 hoặc 2 điểm. Nhóm chỉ xem điểm này để tham khảo và không trộn với điểm của người.

**Người chấm vòng một.** Hai thành viên chấm riêng 18 câu trả lời của đợt Supervisor v2 theo 11 tiêu chí. Tên cấu hình được ẩn và thứ tự được xáo. Hai người đã biết một phần kết quả dự án nên có thể bị ảnh hưởng.

**Người chấm vòng hai.** Hai người chấm lại ba tiêu chí chính: căn cứ dữ kiện, chất lượng quyết định và tuân thủ ràng buộc. Phiếu chỉ hiện câu trả lời, không hiện nhật ký xử lý. Nhóm thống nhất chấm câu chỉ báo lỗi là 0/0/0 và câu hỏi lại vì thiếu dữ kiện là 2/1/2.

Nhóm đo mức đồng ý giữa hai người bằng tỷ lệ trùng điểm và hệ số Cohen's κ. Hệ số này trừ đi phần trùng do ngẫu nhiên. Các cặp có N/A được bỏ ra khi tính.

Kinh nghiệm từ hai vòng chấm này là thang điểm 0–2 dễ bị cho điểm cao và hai người hiểu khác nhau. Vì vậy thực nghiệm chính dùng câu hỏi có lỗi hay không, với đáp án viết trước cho từng tình huống.

## 5.6. Lưu kết quả và kiểm thử phần mềm

Các lượt lỗi vẫn được giữ và tính vào kết quả. Khi chạy thật bị lỗi, nhóm không thay bằng Mock và không đổi sang mô hình khác. Trong thực nghiệm chính, chỉ lượt hỏng do key, hạn mức hoặc mất mạng mới được chạy lại; lượt AI trả lời hỏng thì giữ nguyên và tính 5 lỗi. Vì dữ liệu ít, nhóm chỉ thống kê mô tả, không kiểm định thống kê.

Các bài kiểm thử phần mềm chạy khi đã chặn mạng ngoài. Kết quả nằm ở mục 6.13.
