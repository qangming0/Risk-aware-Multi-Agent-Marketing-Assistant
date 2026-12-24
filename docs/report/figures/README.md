# Hình báo cáo

| Hình trong báo cáo | Tên file (có `.mmd`, `.svg`, `.png`) |
|---|---|
| 3.1 Kiến trúc tổng thể | `figure-3-1-system-architecture` |
| 3.2 Dữ liệu đi qua vùng dùng chung | `figure-3-3-shared-state` |
| 3.3 Các bước của một lượt xử lý | `figure-3-2-execution-flow` |
| 3.4 Kế hoạch 2 triệu đồng trên CaféCrew | `cafecrew-plan-2M.png` (ảnh chụp, chế độ Mock) |
| 4.1 Vòng xin hỗ trợ và vòng sửa kế hoạch | `figure-4-1-collaboration-feedback` |

Báo cáo dùng bản PNG. `figure-3-4-control-boundary` là hình cũ, báo cáo hiện tại không dùng. Các biểu đồ Chương 6 do `scripts/build_task_c_report.py` vẽ trực tiếp từ file kết quả. Hình là sơ đồ ý tưởng, không phải nhật ký của một lần chạy; mũi tên không có nghĩa là các agent chạy song song.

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

Khi sửa, cập nhật nodes/edges/layout trong generator rồi tái xuất cả hai định dạng và PNG. Nếu sửa `.mmd` độc lập, cần cập nhật SVG/generator tương ứng để tránh lệch. Không chỉnh hình thành mô tả capability chưa có hoặc coi đủ năm Agent là luồng bắt buộc.
