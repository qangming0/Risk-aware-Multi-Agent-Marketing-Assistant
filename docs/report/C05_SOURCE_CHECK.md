# C05 · Đối chiếu tài liệu ngày 16/12/2026

Đã kiểm tra tiêu đề, phiên bản và tóm tắt của sáu nguồn trong [danh mục](REFERENCES.md). Bảng ghi phạm vi mà từng nguồn hỗ trợ trong [chương 2](02_RELATED_WORK.md).

| Nguồn | Nội dung được hỗ trợ | Giới hạn khi áp dụng vào đồ án |
|---|---|---|
| [1 · ReAct v3](https://arxiv.org/abs/2210.03629v3) | Xen kẽ suy luận và hành động giúp cập nhật kế hoạch từ quan sát. | Nhật ký quyết định của hệ thống không tái hiện thử nghiệm ReAct. |
| [2 · Reflexion v4](https://arxiv.org/abs/2303.11366v4) | Tác nhân lưu phản hồi bằng ngôn ngữ trong bộ nhớ để dùng ở lần thử sau. | Sửa phương án trong một lượt chưa chứng minh khả năng học qua nhiều lần thử. |
| [3 · AutoGen v2](https://arxiv.org/abs/2308.08155v2) | Nhiều tác nhân trao đổi thông tin và có thể kết hợp con người, mô hình và công cụ. | Không dùng kết quả của AutoGen để xếp hạng kiến trúc của nhóm. |
| [4 · AgentBench v3](https://arxiv.org/abs/2308.03688v3) | Đánh giá tác nhân trong tám môi trường tương tác, có phân tích hạn chế về ra quyết định. | Sáu tình huống marketing chưa đại diện cho tám môi trường này. Bản hội nghị năm 2024 và bản cập nhật năm 2025 là hai mốc khác nhau. |
| [5 · Toolformer](https://arxiv.org/abs/2302.04761) | Mô hình được huấn luyện tự giám sát để chọn API, thời điểm gọi, đối số và cách dùng kết quả. | Dự án điều khiển công cụ qua hướng dẫn và giới hạn thực thi. |
| [6 · Zhang và cộng sự v3](https://arxiv.org/abs/2309.01219v3) | Khảo sát các cách phát hiện, lý giải và giảm hiện tượng mô hình sinh thông tin sai lệch. | Ba nhóm lỗi trong rubric là quy ước đánh giá của đồ án. |

Lần rà soát này kiểm tra luận điểm ở mức tóm tắt. Các nhận định về hiệu quả của Supervisor v2 cần dẫn chứng từ phép đo của nhóm.
