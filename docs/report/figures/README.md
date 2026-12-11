# Hình báo cáo

| Hình | Nguồn Mermaid | Bản vector ưu tiên | Preview raster |
|---|---|---|---|
| 3.1 — Overall System Architecture | `figure-3-1-system-architecture.mmd` | `figure-3-1-system-architecture.svg` | `figure-3-1-system-architecture.png` |
| 3.2 — System Execution Flow | `figure-3-2-execution-flow.mmd` | `figure-3-2-execution-flow.svg` | `figure-3-2-execution-flow.png` |
| 3.3 — Agent Data Flow and Shared State | `figure-3-3-shared-state.mmd` | `figure-3-3-shared-state.svg` | `figure-3-3-shared-state.png` |
| 3.4 — LLM Decisions and Deterministic Control Boundary | `figure-3-4-control-boundary.mmd` | `figure-3-4-control-boundary.svg` | `figure-3-4-control-boundary.png` |
| 4.1 — Bounded Support, Review and Revision | `figure-4-1-collaboration-feedback.mmd` | `figure-4-1-collaboration-feedback.svg` | Not generated |

Baseline implementation: `431e525159e81fa58028674c3c359eeb856232f9`. Captions tiếng Việt và diễn giải nằm trong `../03_SYSTEM_ARCHITECTURE.md` và `../04_AGENT_DESIGN_AND_COLLABORATION.md`. Thuật ngữ trên hình giữ tiếng Anh để nhãn ngắn và nhất quán với code. Xanh nhạt biểu diễn semantic role/generation; trắng biểu diễn cơ chế điều khiển/giao diện; xám biểu diễn dữ liệu/output. Mũi tên là quan hệ gọi/chuyển dữ liệu, không hàm ý chạy song song. Graphs là conceptual architecture, không phải trace của một experiment đã hoàn thành.

`generate_figures.py` dùng Python standard library, chứa một bộ nodes/edges chung để xuất cả `.mmd` và `.svg` với layout vector định vị tường minh. Không có Mermaid CLI trong môi trường bàn giao nên SVG được dựng trực tiếp, không qua Mermaid renderer; không thêm dependency vào application. Mermaid source dùng `flowchart TB`, quoted labels và classes chuẩn, giữ các quan hệ tương ứng nhưng engine Mermaid khác có thể sắp layout khác.

```bash
python3 docs/report/figures/generate_figures.py
# Nếu đã có Mermaid CLI tại máy người tích hợp, có thể render Mermaid riêng:
# mmdc -i figure-3-1-system-architecture.mmd -o figure-3-1-system-architecture-mermaid.svg
```

PNG hiện tại được chụp local từ SVG bằng Chromium/Playwright sẵn có ở scale 2 (không network, không AI image API). Có thể tái xuất preview bằng đoạn Node sau, chạy từ repository root nếu đã có Playwright và browser cài local:

```javascript
const { chromium } = require('playwright');
const { resolve } = require('path');
(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  const stems = ['figure-3-1-system-architecture', 'figure-3-2-execution-flow',
  'figure-3-3-shared-state', 'figure-3-4-control-boundary',
  'figure-4-1-collaboration-feedback'];
  for (const stem of stems) {
    const base = resolve('docs/report/figures', stem);
    await page.goto('file://' + base + '.svg');
    const box = await page.locator('svg').boundingBox();
    await page.setViewportSize({ width: Math.ceil(box.width), height: Math.ceil(box.height) });
    await page.locator('svg').screenshot({ path: base + '.png' });
  }
  await browser.close();
})();
```

Đã kiểm SVG mở được và xem preview bốn hình trong phiên bàn giao. SVG có nền trắng, font sans-serif, marker arrows, title/description và label không dựa hoàn toàn vào màu. Ưu tiên SVG khi tích hợp; Hình 3.2 nên đặt gần full page do nhiều nhánh. Người tích hợp kiểm font và độ đọc được sau khi scale theo template PDF thực tế; chưa có near-final PDF để chứng nhận kết quả typesetting cuối.

Khi sửa, cập nhật nodes/edges/layout trong generator rồi tái xuất cả hai định dạng và PNG. Nếu sửa `.mmd` độc lập, cần cập nhật SVG/generator tương ứng để tránh lệch. Không chỉnh hình thành mô tả capability chưa có hoặc coi đủ năm Agent là luồng bắt buộc.
