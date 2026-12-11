# A03 — Checklist chuẩn bị review PDF cuối

**Trạng thái: `PENDING_EXTERNAL_DEPENDENCY` — 11/12/2026 (Asia/Ho_Chi_Minh).** Kiểm tra repository không tìm thấy near-final academic PDF. Chưa thực hiện PDF review, chưa có findings hoặc kết luận đạt. Phụ thuộc: Member 2 hoàn thành phần kỹ thuật, Member 3 tích hợp báo cáo và cung cấp PDF gần cuối cùng cùng SHA source tương ứng. Checklist này chỉ chuẩn bị cho A03.

- [ ] Nội dung bám mục tiêu dự án và AI Agent research; không thay bằng quảng bá marketing.
- [ ] Kiến trúc, contracts, figures và default configuration khớp source commit cuối được chỉ rõ.
- [ ] Phân biệt năm logical Agents với provider/models và deterministic Decision Model.
- [ ] Phân loại đúng LLM-driven decisions, scheduling, arithmetic, validation, policy và termination.
- [ ] Claims về autonomy/planning/reflection/collaboration có evidence phù hợp.
- [ ] Kết quả thực nghiệm khớp originals/manifests; failed/partial/dry-run không được coi là workflow hoàn thành.
- [ ] Tách Mock/scripted/offline từ live LLM, public search và image execution.
- [ ] Không suy full five-agent live success từ SYS02 caption hoặc isolated specialist units.
- [ ] Semantic evaluation có người chấm/dữ liệu thật; không dùng test counts thay intelligence metrics.
- [ ] Limitations gồm grounding, provider/schema/context/quota, shared model, sequential execution và persistence.
- [ ] Trích dẫn nhất quán, có thật, liên kết đúng claim; không tiết lộ credentials/private reasoning.
- [ ] Figure/table numbering, captions, cross-references và glossary thống nhất.
- [ ] PDF đọc được: font tiếng Việt, hình ở kích thước trang, bảng không cắt, links và pagination đúng.

Khi được cung cấp PDF ở phiên sau, ghi phiên bản PDF/SHA256, source SHA, trang/mục, finding, mức ảnh hưởng và đề nghị chỉnh sửa. Member 2/3 chịu trách nhiệm sửa và xuất final PDF. Không đánh dấu hoàn thành trước khi review thực tế.
