# Slide bảo vệ CS311: Risk-aware Multi-Agent Marketing Assistant (Beamer)

Bộ slide LaTeX Beamer tiếng Việt, khổ 16:9, theme metropolis, 22 trang PDF (bìa, mục lục, 19 slide nội dung, slide cảm ơn). Slide nội dung nào cũng có lời nói trong `\note{...}`.

Đây là slide dùng cho buổi bảo vệ. Deck PPTX cũ trong `output/presentation/` không dùng nữa. Cập nhật 24/12/2026: viết lại cho ngắn và dễ hiểu, đưa thực nghiệm 48 lượt vào làm kết quả chính, chụp lại ảnh giao diện CaféCrew.

## Dàn ý

Số slide là số ở góc phải dưới; bìa không có số.

| Số | Slide | File |
|---|---|---|
| – | Bìa | `00_title.tex` |
| 1 | Mục lục | `00_title.tex` |
| 2 | Vì sao nhóm chọn đề tài này? | `01_context.tex` |
| 3 | Mục tiêu và ba câu hỏi | `02_objectives.tex` |
| 4 | Kiến trúc tổng thể | `03_architecture.tex` |
| 5 | Năm agent làm gì? | `03_architecture.tex` |
| 6 | Một yêu cầu được xử lý thế nào? | `03_architecture.tex` |
| 7 | Hai loại giới hạn | `04_budget.tex` |
| 8 | Ví dụ đổi ngân sách | `04_budget.tex` |
| 9 | Hai cách các agent giúp nhau | `05_risk_review.tex` |
| 10 | Khi AI bị lỗi thì sao? | `06_provider_errors.tex` |
| 11 | Thực nghiệm chính: một agent và năm agent | `07_results.tex` |
| 12 | Kết quả: một agent ít lỗi hơn | `07_results.tex` |
| 13 | Vì sao năm agent nhiều lỗi hơn? | `07_results.tex` |
| 14 | Điểm chấm đáng tin đến đâu? | `07_results.tex` |
| 15 | Kết quả chạy giả lập | `07_results.tex` |
| 16 | Các đợt thử trước đó | `07_results.tex` |
| 17 | Kiểm thử phần mềm | `07_results.tex` |
| 18 | Demo CaféCrew | `08_demo.tex` |
| 19 | Hạn chế | `09_limitations.tex` |
| 20 | Kết luận và hướng phát triển | `10_conclusion.tex` |
| – | Cảm ơn | `10_conclusion.tex` |

## Cấu trúc

```
main.tex            preamble: theme, font, màu, macro; \input các section
latexmkrc           ép XeLaTeX ($pdf_mode = 5); Overleaf cũng đọc file này
sections/00_title.tex … 10_conclusion.tex
figures/            ảnh chụp giao diện CaféCrew (chế độ Mock)
data/               CSV dùng cho pgfplots (bản sao nguyên văn từ evaluation/)
```

Các hình trong `figures/` lấy từ:

| File | Nguồn |
|---|---|
| `cafecrew-2M.png`, `cafecrew-0d.png` | Cắt từ `docs/final-integration/evidence-final/finalization-20261224/cafecrew-mock-2M.png` và `cafecrew-mock-0d.png` |

Các sơ đồ còn lại (kiến trúc với Engine/Coordinator ở trung tâm, luồng điều phối có vòng revision, budget guard, support/revision, luồng `ProviderError`) đều vẽ bằng TikZ. Biểu đồ dùng pgfplots: biểu đồ chạy giả lập đọc thẳng từ CSV trong `data/`; số lỗi của thực nghiệm chính ghi trong `07_results.tex`.

| File trong `data/` | Bản sao của | sha256 (16 ký tự đầu) |
|---|---|---|
| `task-c-offline-summary.csv` | `evaluation/task_c/summary.csv` | `763afdf32f1e7fe3` |

## Biên dịch

### Overleaf

1. New Project → Upload Project → chọn `slides-beamer.zip`.
2. Menu → Settings → Compiler: **XeLaTeX**. Nhờ có `latexmkrc`, Overleaf thường tự dùng XeLaTeX, nhưng nên chọn tay cho chắc. TeX Live 2023 trở lên.
3. Recompile.

### Máy cục bộ

```bash
cd slides-beamer
latexmk -xelatex main.tex      # hoặc chỉ: latexmk  (latexmkrc đã chọn XeLaTeX)
latexmk -c                     # dọn file phụ
```

Gói cần có: `beamer`, `beamertheme-metropolis`, `pgfplots`, `fontspec`, `tex-gyre`, `appendixnumberbeamer`. Trên Debian/Ubuntu, các gói này nằm trong `texlive-xetex`, `texlive-latex-extra`, `texlive-pictures`, `texlive-fonts-recommended`.

Font: TeX Gyre Heros (chữ thường) và TeX Gyre Cursor (mono), gọi theo tên file nên không phụ thuộc font hệ thống. Cả hai có sẵn trong TeX Live và trên Overleaf, đủ dấu tiếng Việt. `\tracinglostchars=2` sẽ báo nếu thiếu glyph. Cảnh báo "Could not find Fira Sans" của metropolis là vô hại, vì font đã được đặt lại.

LuaLaTeX: trên máy dùng để kiểm tra, `latexmk -lualatex` dừng ở bước nạp font Latin Modern mặc định (lỗi cache `luaotfload` của máy, không phải lỗi của deck). Hãy dùng XeLaTeX.

### Speaker notes

Trong `main.tex`, thay dòng `\setbeameroption{hide notes}` bằng một trong hai lựa chọn:

```latex
\usepackage{pgfpages}
\setbeameroption{show notes on second screen=right}  % PDF hai màn hình (slide | notes)
% hoặc
\setbeameroption{show only notes}                    % chỉ in trang notes
```

## Trạng thái kiểm tra (24/12/2026)

- Build bằng XeLaTeX/latexmk: không có lỗi, 22 trang, không thiếu ký tự. Đã xem từng trang.

## Nguồn số liệu

Dòng "Nguồn:" cuối mỗi slide ghi mục tương ứng trong báo cáo. Các file gốc (đường dẫn từ gốc repo):

| Số liệu | Slide | File |
|---|---|---|
| Giới hạn mỗi lượt | 7, 9 | `docs/report/03_SYSTEM_ARCHITECTURE.md` Bảng 3.3 |
| Các mức ngân sách 5M/2M/0/3M | 8 | `docs/final-integration/evidence-final/finalization-20261224/NOTES.md`, `docs/report/04_AGENT_DESIGN_AND_COLLABORATION.md` Bảng 4.2 |
| Thực nghiệm chính, 48 lượt | 11, 12, 13 | `docs/final-integration/evidence-final/threeway-20261224/runs.csv` và `README.md` cùng thư mục |
| AI chấm lần hai | 14 | `docs/final-integration/evidence-final/threeway-20261224/DOI_CHIEU_CHAM_LAN_2_AI.md` |
| Chạy giả lập, 144 lượt | 15 | `evaluation/task_c/summary.csv` |
| Đợt thử 18 lượt | 16 | `evaluation/task_c/supervisor-v2/results/comparison.csv`, `docs/final-integration/evidence-final/experiment-summary.json` |
| Điểm hai thành viên chấm đợt thử | 16 | `docs/final-integration/evidence-final/human-audit-summary.json`, `evaluation/task_c/supervisor-v2/results/primary2/` |
| Bài kiểm thử, 22/22 | 17 | `docs/final-integration/evidence-final/current-source-verification.json`, `docs/report/06_RESULTS_DISCUSSION.md` Bảng 6.12 |
| Yêu cầu demo và thời gian | 18 | `docs/final-integration/FINAL_DEMO_GUIDE.md` |
| SYS09, HTTP 400 | notes 10 | `docs/final-integration/SYS09_SCHEMA_FAILURE_NOTE.md` |
