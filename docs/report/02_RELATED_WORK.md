# Chương 2. Các nghiên cứu liên quan

## 2.1. Mô hình ngôn ngữ kết hợp công cụ

ReAct [1] cho mô hình vừa suy luận vừa hành động, rồi dùng kết quả quan sát được để quyết định bước tiếp theo. Nhóm dùng ý tưởng này khi cho agent lập kế hoạch, gọi công cụ tìm kiếm và đọc kết quả. Nhóm không chạy lại bộ thử nghiệm của ReAct.

Toolformer [5] huấn luyện mô hình để tự biết lúc nào nên gọi công cụ. Đồ án không huấn luyện mô hình. Nhóm hướng dẫn mô hình bằng prompt và dùng code để giới hạn công cụ nào được gọi.

## 2.2. Tự sửa lỗi và phối hợp nhiều agent

Reflexion [2] cho mô hình tự nhận xét bằng lời rồi dùng nhận xét đó ở lần thử sau. Trong đồ án, agent cũng có bước tự đánh giá và sửa theo góp ý, nhưng chỉ trong một lượt trả lời. Hệ thống chưa nhớ bài học từ các lượt cũ.

AutoGen [3] cho nhiều agent trò chuyện với nhau để giải quyết công việc. Nhóm chọn cách đơn giản hơn: các agent không nói chuyện trực tiếp mà đọc và ghi vào một vùng dữ liệu chung, chạy lần lượt theo thứ tự do code quyết định. Cách này dễ theo dõi và dễ kiểm tra hơn, nhưng nhóm chưa so sánh với AutoGen bằng thực nghiệm.

## 2.3. Thông tin bịa và cách đánh giá agent

Zhang và cộng sự [6] tổng hợp các dạng thông tin bịa của LLM và cách giảm. Đồ án tập trung vào ba dạng hay gặp trong marketing: bịa thông tin về quán, nói điều không có căn cứ và dẫn sai nguồn. Hệ thống kiểm tra được nguồn có tồn tại hay không, nhưng chưa kiểm tra được nguồn đó có thật sự nói đúng ý được trích.

AgentBench [4] đánh giá agent trong tám môi trường tương tác và phân tích các lỗi thường gặp. Từ đó nhóm rút ra rằng nên xem cả quá trình xử lý và các lỗi, không chỉ nhìn câu trả lời cuối. Bộ tình huống của nhóm nhỏ và chỉ về quán cà phê, nên không so điểm trực tiếp với AgentBench.

## 2.4. So sánh với đồ án

**Bảng 2.1. Đồ án so với các công trình liên quan.**

| Công trình | Ý tưởng liên quan | Đồ án làm khác thế nào |
|---|---|---|
| ReAct [1] | Suy luận xen kẽ hành động | Quyết định theo mẫu có sẵn, có code kiểm tra |
| Reflexion [2] | Tự nhận xét để làm tốt hơn | Chỉ sửa trong một lượt, chưa nhớ lâu dài |
| AutoGen [3] | Nhiều agent trò chuyện | Agent chạy lần lượt, trao đổi qua dữ liệu chung |
| AgentBench [4] | Đánh giá agent theo môi trường | Bộ tình huống tiếng Việt nhỏ do nhóm soạn |
| Toolformer [5] | Mô hình học cách dùng công cụ | Dùng prompt và luật, không huấn luyện |
| Khảo sát về thông tin bịa [6] | Phân loại và giảm thông tin bịa | Kiểm tra nguồn và ghi rõ điều chưa biết |

## 2.5. Điều nhóm áp dụng khi đánh giá

Yao và cộng sự thấy rằng mô hình có lúc lặp lại hành động cũ khi không biết làm gì tiếp [1, tr. 6]. Shinn và cộng sự cũng lưu ý rằng góp ý bằng lời vẫn có thể dẫn đến phương án chưa tốt [2, mục 5]. Vì vậy, khi có agent yêu cầu sửa, nhóm lưu lại lỗi ban đầu, góp ý và kết quả sau khi sửa để đối chiếu.

Ví dụ hỏi đáp trên tài liệu của AutoGen tách việc tìm nguồn khỏi việc trả lời [3, tr. 6]. Toolformer thì gặp khó khi kết quả của công cụ này phải làm đầu vào cho công cụ khác [5, mục 7]. Nhóm kiểm tra điều tương tự ở tình huống SYS09: báo giá tìm được có đi vào khoản chi của Strategy và phần rà soát của Risk & Cost hay không.

Câu trả lời mơ hồ khác với câu trả lời sai sự thật [6, bảng 2]. Khi chấm, nhóm tách hai loại lỗi này: thiếu giải thích cho chi phí thì kém hữu ích, còn gán một mức giá cho nguồn không có con số đó là lỗi dùng nguồn.
