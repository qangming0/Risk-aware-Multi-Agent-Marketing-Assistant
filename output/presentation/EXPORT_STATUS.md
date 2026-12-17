# Presentation export status

**Current status (17/12/2026):** đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm. The 16-slide PPTX was opened and exported to PDF with `soffice --headless --convert-to pdf` (libreoffice-impress 4:24.2.7). All 16 pages were checked automatically (no out-of-page or overlapping text, DejaVu Sans embedded) and inspected visually. No broken layout was found. Microsoft PowerPoint rendering is **not tested**. `CS311_Final_Presentation.pdf` in this folder is still the source-layout preview; the Impress export is kept as local evidence under `artifacts/final-integration/finalization-20261217/`.

The notes below are historical and kept unchanged.

- 16-slide editable PPTX generated; all XML parts and ZIP structure parse correctly.
- Text/layout is editable; chart images have separate SVG files and a figure-generation script.
- Existing LibreOffice has Writer but lacks the Impress import/render module. Its PPTX→PDF conversion returned “source file could not be loaded”. This is an environment capability limit; actual PPTX Office rendering is NOT_VERIFIED.
- CS311_Final_Presentation.pdf is an explicitly labelled **source-layout preview** generated from slide-content.json and the same chart assets. It is not evidence that PowerPoint/Impress rendered the PPTX.
- Open the PPTX in PowerPoint or an existing Impress environment, inspect all16slides and export again before submission. Do not assume identical layout from the preview.
- Companion speaking script: docs/final-integration/PRESENTATION_SCRIPT.md.

Bugfix closure updates only affected budget/matrix/status slides and budget-followup chart. Status remains **OFFICE_RENDERING_PENDING**; no new Office renderer is available. Historical experiment source remains9061450.

Finalization 17/12/2026: only slide 12 text changed (gate 1014 tests + 4 subtests at 4e9be3b, SYS09 note, turn-3 Mock image known issue). PPTX rebuilt; source-layout preview regenerated with Python 3.14.7. Status remains **OFFICE_RENDERING_PENDING**.
