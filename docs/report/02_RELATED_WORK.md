# Chương 2. Công trình liên quan

## 2.1. Reasoning kết hợp công cụ

ReAct kết hợp các bước reasoning và action, cho phép cập nhật kế hoạch dựa trên quan sát từ môi trường [1]. Đồ án vận dụng ý tưởng hành động có phản hồi ở mức planning, tool results và structured decisions. Không tái lập benchmark ReAct; public trace lưu quyết định và lý do ngắn, không cần lưu private reasoning của provider.

Toolformer nghiên cứu việc huấn luyện mô hình chọn lúc gọi API, chọn đối số và sử dụng kết quả công cụ [5]. Trong đồ án, tool usage được hướng dẫn bằng prompt và hạn chế bằng runtime policy; không có bước huấn luyện self-supervised tương đương Toolformer. Vì vậy đóng góp nằm ở tích hợp và kiểm soát thực thi, không ở phương pháp học tool-use mới.

## 2.2. Reflection và cộng tác nhiều vai trò

Reflexion sử dụng phản hồi bằng ngôn ngữ và episodic memory để cải thiện quyết định qua các lần thử mà không cập nhật trọng số [2]. Hệ thống hiện tại có self-assessment và revision theo review trong một lượt; chưa có bộ nhớ reflection xuyên nhiều nhiệm vụ tương đương Reflexion. Một lần sửa có thể sửa đúng hoặc gây lỗi mới, cần kiểm tra bằng output và re-review.

AutoGen cung cấp hạ tầng xây dựng ứng dụng qua hội thoại giữa các agents, với các kết hợp LLM, công cụ và con người [3]. Đồ án dùng engine Python tuần tự, typed shared state và dependency graph trong một process. Đây là lựa chọn giảm độ phức tạp triển khai và làm rõ ranh giới quyết định so với cơ chế hội thoại tổng quát; không phải kết quả thực nghiệm chứng minh ưu thế so với AutoGen.

## 2.3. Hallucination và đánh giá agents

Khảo sát của Zhang và cộng sự hệ thống hóa hallucination, các hướng phát hiện, giải thích và giảm thiểu [6]. Đồ án tập trung vào invented business facts, unsupported claims và citation mismatch. Kiểm tra evidence ID chỉ chứng minh nguồn có trong tập; xác định nguồn có hỗ trợ phát biểu vẫn cần đánh giá ngữ nghĩa.

AgentBench đánh giá reasoning và decision-making trong tám môi trường tương tác, đồng thời phân tích lỗi của LLM agents [4]. Điều này gợi ý đánh giá cả chuỗi quyết định và failures thay vì chỉ độ hợp lệ JSON. Bộ case của đồ án nhỏ, tự biên soạn, domain hẹp và không dùng các môi trường AgentBench; không so sánh trực tiếp điểm số giữa hai bộ.

## 2.4. Vị trí của đồ án

| Công trình | Cơ chế liên quan | Khác biệt của đồ án |
|---|---|---|
| ReAct [1] | Reasoning/action dựa trên quan sát | Typed decisions và guardrails trong marketing |
| Reflexion [2] | Phản hồi bằng ngôn ngữ | Revision giới hạn trong lượt, chưa có episodic learning |
| AutoGen [3] | Hội thoại nhiều agents | Engine tuần tự và dependency graph |
| AgentBench [4] | Đánh giá agent trong môi trường tương tác | Case tiếng Việt nhỏ, chưa blind độc lập |
| Toolformer [5] | Học sử dụng API | Prompt/policy orchestration, không huấn luyện model |
| Hallucination survey [6] | Phân loại và giảm hallucination | Grounding claims và unknowns trong domain hẹp |

## 2.5. Hệ quả đối với thiết kế phép đo

Trong phân tích lỗi, Yao và cộng sự ghi nhận hiện tượng lặp lại hành động cũ khi mô hình không tìm được bước tiếp theo [1, tr. 6]. Shinn và cộng sự lưu ý rằng phản hồi bằng ngôn ngữ vẫn có thể dẫn tới phương án cục bộ chưa tối ưu [2, mục 5]. Vì vậy, khi một agent yêu cầu sửa, nhóm lưu cả lỗi đầu tiên, thông tin mới nhận được và trạng thái sau sửa. Một phản hồi qua kiểm tra định dạng vẫn cần được đối chiếu với vấn đề ban đầu.

Ví dụ truy xuất tài liệu trong AutoGen tách vai trò tìm nguồn khỏi vai trò trả lời [3, tr. 6]. Toolformer nêu giới hạn khi từng lời gọi công cụ được tạo độc lập và thiếu ví dụ dùng kết quả công cụ này làm đầu vào cho công cụ khác [5, mục 7]. Với SYS09, phép kiểm tra tương ứng là theo dõi xem báo giá trong bằng chứng có đi vào khoản chi mà Strategy đề xuất và Risk & Cost kiểm tra hay không. Việc tìm lại cùng một đoạn văn nhiều lần không tạo thêm nguồn độc lập.

Zhang và cộng sự phân biệt câu trả lời mơ hồ với phát biểu sai sự thật [6, bảng 2]. Khi chấm kế hoạch ngân sách, thiếu giải thích cho chi phí ảnh hưởng đến tính hữu ích. Nếu câu trả lời gán mức giá cho một nguồn không chứa con số ấy, người chấm cần ghi riêng lỗi sử dụng bằng chứng. Cách phân loại này cho phép hai câu trả lời cùng có trạng thái PARTIAL nhận nhận xét khác nhau.


## 2.6. Phạm vi rà soát nguồn

Bản hoàn tất đối chiếu sáu reference với C05_SOURCE_CHECK.md và danh mục đã có; không thêm tài liệu hay suy hiệu quả của framework khác sang đồ án. Biên bản C05 xác nhận metadata/abstract, không thay systematic review hoặc xác minh độc lập mọi trích dẫn theo trang. Các so sánh ở đây dùng để định vị cơ chế; kết quả thực nghiệm chỉ lấy từ artifacts của nhóm.
