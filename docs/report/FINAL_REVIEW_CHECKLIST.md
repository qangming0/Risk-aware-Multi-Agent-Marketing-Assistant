# A03 — Checklist chuẩn bị review PDF cuối

**Trạng thái: `PENDING_HUMAN_REVIEW` — 16/12/2026 (Asia/Ho_Chi_Minh).** Near-final draft được tích hợp từ C và cập nhật mô tả supervisor cùng dữ liệu verification của candidate. PDF build/technical checks không thay thế A03 review nội dung và visual của thành viên A. Dùng output/pdf/build-validation.json để đối chiếu đúng PDF/source. Chưa có human final acceptance. Giữ checklist bên dưới cho review thực tế.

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
