# Đối chiếu chấm lần hai bằng AI (24/12/2026)

Phân tích phụ, thêm sau khi đã có kết quả chính. Không thay điểm chính.

**Cách làm:** AI (Claude) chấm 44 câu có trả lời, mã câu đã đổi và xáo thứ tự trong từng tình huống, cùng quy tắc trên phiếu của Minh. AI chấm không được cung cấp điểm của Minh hay cách làm của từng câu.

**Giới hạn:** Claude cũng giúp thiết kế và viết code thực nghiệm. AI chấm có thấy nhận xét "khoảng 80%, hoặc hơn 2/3, số câu gần đạt" trong bối cảnh phiên, nên không mù hoàn toàn. Văn phong câu trả lời có thể gợi ra cách làm. Đây không phải người chấm thứ hai.

## Độ khớp với Minh
| Mục | Trùng | Cohen's kappa |
|---|---|---|
| Tiền (11 câu) | 10/11 | 0,74 |
| Dữ kiện | 27/44 | 0,22 |
| Rủi ro | 34/44 | 0,53 |
| Kết luận | 26/44 | 0,23 |
| Đúng việc | 22/44 | 0,11 |
| Tất cả | 119/187 (63,6%) | 0,26 |

Dưới mức 70% đã đề xuất trước khi chấm lại, nên phải ghi là điểm từng mục chưa ổn định.

## Tổng lỗi, gồm 4 lượt không trả lời (5 lỗi) và lỗi Tiền do máy chấm
| Tình huống | Minh: A | Minh: C | AI: A | AI: C |
|---|---|---|---|---|
| 1 | 5 | 4 | 7 | 2 |
| 2 | 3 | 9 | 2 | 8 |
| 3 | 5 | 7 | 2 | 5 |
| 4 | 0 | 7 | 4 | 8 |
| 5 | 1 | 15 | 0 | 15 |
| 6 | 5 | 7 | 4 | 12 |
| 7 | 7 | 9 | 8 | 10 |
| 8 | 11 | 8 | 8 | 4 |
| **Tổng** | **37** | **66** | **35** | **64** |

Áp dụng luật đã khóa cho điểm AI cũng ra: C thắng 2 (số 1 và 8), thua 6, A tốt hơn C.

## Lỗi nhẹ và nặng (chỉ AI chấm, 44 câu)
| | A (24 câu) | C (20 câu) |
|---|---|---|
| Lỗi nhẹ | 29 | 16 |
| Lỗi nặng | 6 | 26 |
| Câu không có lỗi nặng | 20/24 | 8/20 |

Cộng lại 28/44 câu (64%) không có lỗi nặng. Nếu tính 4 lượt không trả lời thì C là 8/24. Trong 26 lỗi nặng của C, 12 lỗi nằm ở 3 câu của tình huống 6.

Điểm từng câu: cham-lan-2-AI.json.
