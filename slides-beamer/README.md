# Slide bảo vệ CS311: Risk-aware Multi-Agent Marketing Assistant (Beamer)

Bộ slide LaTeX Beamer tiếng Việt, khổ 16:9, theme metropolis. Có 18 slide (bìa, 16 slide nội dung, slide cảm ơn) cộng 1 trang mục lục ngay sau bìa, tổng 19 trang PDF; không có phụ lục. Mục được đánh số 1–10 bằng chấm tròn trong mục lục và có số trước tiêu đề từng slide. Slide nào cũng có speaker notes; phần chi tiết đã cắt khỏi slide được chuyển vào notes.

Đây là slide dùng cho buổi bảo vệ. Deck PPTX cũ trong `output/presentation/` đã bị thay thế (superseded by slides-beamer/main.pdf for the defense) và không được dựng lại. Cập nhật 23/12/2026: slide Demo, Kiến trúc và Giới hạn mô tả bản demo CaféCrew (runtime `303e64a`, cây mã = `19d5275`, khác các runtime đã đo) và quan sát live nhỏ ngày 23/12. Hai ảnh trình duyệt ở slide ngân sách vẫn là ảnh Mock của giao diện trước CaféCrew, vì máy này không có Playwright để chụp lại.

## Dàn ý

| # | Slide | File |
|---|---|---|
| 1 | Bìa (khung tiêu đề bo góc, Nhóm 8, thành viên, GVHD, ngày, thanh chân trang ba phần) | `00_title.tex` |
| — | Mục lục (10 mục, chấm tròn đánh số) | `00_title.tex` |
| 2 | Bối cảnh và bài toán | `01_context.tex` |
| 3 | Mục tiêu và câu hỏi nghiên cứu | `02_objectives.tex` |
| 4 | Kiến trúc multi-agent (TikZ, Engine ở trung tâm) | `03_architecture.tex` |
| 5 | Năm vai trò | `03_architecture.tex` |
| 6 | Luồng điều phối một lượt và revision / re-review (TikZ) | `03_architecture.tex` |
| 7 | Kiểm soát ngân sách và giới hạn thực thi | `04_budget.tex` |
| 8 | Ví dụ budget guard 5M → 2M → 0 (TikZ + 2 ảnh browser) | `04_budget.tex` |
| 9 | Rủi ro, phản biện và tự đánh giá (TikZ) | `05_risk_review.tex` |
| 10 | Lỗi provider ⇒ PARTIAL, không COMPLETE giả (TikZ) | `06_provider_errors.tex` |
| 11 | Thiết lập thực nghiệm offline và live | `07_results.tex` |
| 12 | Kết quả offline: Task C và ablation | `07_results.tex` |
| 13 | Kết quả live Supervisor v2: 18 lượt và token | `07_results.tex` |
| 14 | Kiểm chứng phần mềm: 1014 + 4, 22/22, 0 network | `07_results.tex` |
| 15 | Demo | `08_demo.tex` |
| 16 | Giới hạn | `09_limitations.tex` |
| 17 | Kết luận và hướng phát triển | `10_conclusion.tex` |
| 18 | Xin cảm ơn thầy và các bạn | `10_conclusion.tex` |

## Cấu trúc

```
main.tex            preamble: theme, font, màu, macro; \input các section
latexmkrc           ép XeLaTeX ($pdf_mode = 5); Overleaf cũng đọc file này
sections/00_title.tex … 10_conclusion.tex
figures/            PNG lấy từ repo (đã crop bỏ tiêu đề tiếng Anh)
data/               CSV dùng cho pgfplots (bản sao nguyên văn từ evaluation/)
```

Các hình trong `figures/` lấy từ:

| File | Nguồn |
|---|---|
| `05-configurations-crop.png` | `docs/report/figures/final/05-configurations.png` (crop bỏ phần tiêu đề) |
| `browser-followup-2M.png`, `browser-zero.png` | `docs/final-integration/evidence-final/bugfix-closure/02-followup-2M.png`, `03-zero.png` |

Các sơ đồ còn lại (kiến trúc với Engine/Coordinator ở trung tâm, luồng điều phối có vòng revision, budget guard, support/revision, luồng `ProviderError`) đều vẽ bằng TikZ. Biểu đồ dùng pgfplots: các biểu đồ Task C offline và token theo ca đọc thẳng từ CSV trong `data/`.

| File trong `data/` | Bản sao của | sha256 (16 ký tự đầu) |
|---|---|---|
| `task-c-offline-summary.csv` | `evaluation/task_c/summary.csv` | `763afdf32f1e7fe3` |
| `supervisor-v2-comparison.csv` | `evaluation/task_c/supervisor-v2/results/comparison.csv` | `8ae052508fd0e998` (khớp `csv_sha256` trong `docs/report/figures/final/figure-manifest.json`) |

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

## Trạng thái kiểm tra (lần build cục bộ cuối)

- XeTeX (TeX Live 2023), latexmk 4.83: không có lỗi, 19 trang PDF, không thiếu glyph.
- Overfull box: còn 3 cái, đều dưới 2,3pt (2,2pt slide 5; 0,9pt slide 6; 0,2pt slide 12). Đã xem từng trang PNG, không có chữ tràn khỏi khung hoặc đè lên số trang.
- Bản có notes (`show notes on second screen=right`) biên dịch được.

## Nguồn số liệu

Mọi con số lấy từ evidence đã commit tại `550ac5b`. Dòng "Nguồn:" ở cuối mỗi slide ghi file nguồn của slide đó. Đường dẫn bên dưới tính từ gốc repo. `EF/` là viết tắt của `docs/final-integration/evidence-final/`.

| Con số | Slide | Nguồn |
|---|---|---|
| 32 logical calls, 48 provider requests, 8 agent invocations; deadline 180 s, HTTP 45 s | 7 | `docs/report/03_SYSTEM_ARCHITECTURE.md` Bảng 3.3 |
| 3 support, 2 revision, 3 review; search 5, image 2, retry 1; payload 48.000 ký tự, completion 4.000 tokens | notes slide 7 | `docs/report/03` Bảng 3.3 |
| Refinement Strategy 2 / Creative 1 / Risk & Cost 0 | 9 | `docs/report/03` Bảng 3.3; `04` §4.5.3 |
| Tối đa 1 support round, 1 revision + 1 re-review, 1 repair mỗi logical call | 6, 7, 9, 17 | `docs/report/03` §3.4, §3.7; `04` §4.5; `DEFENSE_QA.md` câu 7 |
| Budget 5M/4M, 2M/1,6M, 0/0; "2 hoặc 3 triệu" ⇒ PARTIAL; 3M/2,4M; review id 96af8f…, 2e629e…, b5bd2e…; AppTest 8 lượt | 8, 14, 15 | `EF/finalization-20261217/phase1-l5-apptest-summary.json` |
| Ảnh browser lượt 2M và lượt 0 đồng | 8 | `EF/bugfix-closure/02-followup-2M.png`, `03-zero.png` |
| Lỗi trước sửa: 0 đồng ⇒ budget_vnd=5000000, COMPLETE (0ba602f); 48 targeted tests; **984 tests + 4 subtests, 22/22 — số lịch sử lúc sửa lỗi 0 đồng** | 14 (dòng "lịch sử"), notes slide 8 | `docs/report/06_RESULTS_DISCUSSION.md` §6.14–6.15 |
| SYS09: HTTP 200, rồi HTTP 400 json_validate_failed; 2 physical attempts, 1 repair, 5.117 tokens; 5 nhóm category | 16, notes slide 10 | `docs/final-integration/SYS09_SCHEMA_FAILURE_NOTE.md` §1–2, §4 |
| Groq `openai/gpt-oss-120b`, Gemini `gemini-3.1-flash-lite` | 11 (và notes) | `marketing_team/providers.py` (LiveProvider) |
| Offline Task C: 16 case (12 dev + 4 held-out), 9 jobs, 144 case-runs | 11 | `docs/report/05` §5.2–5.3 |
| COMPLETE/PARTIAL/WAITING/BLOCKED từng job (biểu đồ); 16/16 expectations; COMPLETE 10/8/6; logical calls 50/40/19 | 12 | `evaluation/task_c/summary.csv`; `docs/report/06` §6.1 |
| Ablation COMPLETE 10/9/8/9; calls 46/46/48; SYS08, SYS09/SYS16, SYS13 chuyển sang PARTIAL | 12 (calls ở notes) | `evaluation/task_c/summary.csv`; `docs/report/06` §6.2 |
| Live Supervisor v2: 18 lượt, 11/18 thực thi xong; 2 COMPLETE / 13 PARTIAL / 3 WAITING; 143.164 tokens; Single 6/6 cả 6 PARTIAL; Agentic 58.742 tokens | 13 | `EF/experiment-summary.json`; `evaluation/task_c/supervisor-v2/results/comparison.csv`; `docs/report/06` §6.9 |
| 60 req, 16 repair, 242,68 s; theo cấu hình 6/6, 3/6, 2/6; 24/16/20 req; 3/5/8 repair; 45.360/39.062 tokens; 101,69/53,02/87,98 s | notes slide 13 | như trên |
| Token theo ca (biểu đồ); SYS11 Agentic 26.064 ≈ 44,4% | 13 | `comparison.csv`; `docs/report/06` §6.9 |
| Trần mỗi ca 24 req / 18 logical / 12 repairs | 11 | `evaluation/task_c/supervisor-v2/README.md`; `docs/report/05` §5.3, §5.6 |
| Cách nhau ≥ 21 s; runtime 9061450; kế hoạch ban đầu 42 lượt / 14 ca | notes slide 11 | như trên |
| 44 lần gọi đầu, 16 repair, 9 thành công, 7 lỗi; 23 phản hồi không hợp lệ = 16/3/2/2 | notes slide 13 và 17 | `docs/report/06` §6.9; `EF/experiment-summary.json` |
| Gate hiện hành **1014 tests + 4 subtests**, 22/22 jobs, 0 network, 0 live API, Python 3.14.7, runtime 4e9be3b / head b9e7f3f; browser 7 queries / 7 traces; 4 case đại diện | 14 | `EF/current-source-verification.json` |
| 971 + 4 tại 7d4d2b3 (lịch sử) | 14 | `docs/report/05` §5.7 |
| Human: 391/393 (99,5%) điểm tối đa, kể cả 3 output chỉ báo lỗi | 16 | `EF/human-audit-summary.json`; `docs/report/06` §6.10 |
| Human: 396 ô; 391 / 2 / 0 / 3 N/A; 193/195 (99,0%); lệch 0,010 | notes slide 16 | như trên |
| Groq pilot: 12 / 9 req; 11/12 và 9/9 lượt có số liệu; 44.888 / 33.910 tokens | notes slide 11 | `docs/report/06` §6.4 Bảng 6.2 |
| Gemini role-decision-v1: Bảng 6.3; 39 req; 104.513 tokens; SYS11 33.660 / 50.477 (66,7%) | notes slide 11 | `docs/report/06` §6.6 |
| Đồng tác giả, MSSV, nhóm, GVHD | 1 | `output/presentation/slide-content.json` slide 1 |