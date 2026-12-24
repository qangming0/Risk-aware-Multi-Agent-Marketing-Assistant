# Build and submission reproducibility

Application setup/Mock commands: root README and FINAL_DEMO_GUIDE.md. No credentials are required for Mock. Current gate (23/12/2026): runtime `522a513`, 1212 tests + 4 subtests, 22/22 jobs, zero external network. Previous gate (17/12/2026, phase 5): runtime `4e9be3b`, tested base `b9e7f3f` plus the AppTest `default_timeout=30` change in `tests/test_supervisor_ui.py` (staged tree `d50a186`), Python 3.14.7, 1014 tests + 4 subtests, 22/22 jobs, zero external network, zero live API call. Earlier gates (967/971/984 tests, including consolidation at 7e443c8) retain their own source identities. No live model experiment was run.

Documentation tooling is optional and separate from the app. `requirements-deliverables.txt` declares the already-used Matplotlib3.11.2 plus report dependencies;Python>=3.11 is required for that version. No versions were upgraded and no fresh installation was performed in consolidation. Existing environment pip check passed.

```bash
python -m pip install -r requirements-deliverables.txt
python scripts/build_task_c_report.py
python scripts/build_final_figures.py --only 11-budget-followup
python scripts/build_final_presentation.py
python scripts/render_final_presentation_preview.py
```

The report builder accepts Arial(arial.ttf/arialbd.ttf) or DejaVu Sans(DejaVuSans.ttf/DejaVuSans-Bold.ttf). Linux defaults to /usr/share/fonts/truetype/dejavu;Windows to C:/Windows/Fonts. --font-dir remains explicit for other installations. Vietnamese coverage is required;the report template is retained. The report charts are drawn from the committed result files at build time; the historical chart PNG is left untouched. Diagrams 3-1, 3-2, 3-3 and 4-1 come from `docs/report/figures/generate_figures.py` (SVG); their PNG files were rendered from the SVG with headless Chrome, so render them again after editing a diagram. Slides: `cd slides-beamer && latexmk -xelatex main.tex`. Do not rebuild unaffected figures/decks merely to refresh timestamps.

PresentationPDF is explicitly a source-layout preview. The PPTX itself has been rendered with LibreOffice Impress 24.2.7 (headless PDF export, 16/16 slides checked, no broken layout); Microsoft PowerPoint has not been tested. Earlier notes that Impress was absent are historical.

Submission ZIP is assembled from an explicit source/docs/summary allowlist plus protected dependencies,not the filesystem wholesale. It excludes secrets,envs,caches,rawhumanprivate mappings,unnecessarylogs andduplicate UIreview archives. The manifest lists every includedfile,size,purpose,SHA256. Archive is outside its selected inputtree andnever includes itself. MissingCarchives are listed as external dependencies,not fabricated replacements.

The package identity is content-based. `evidence-final/current-source-verification.json` now pins starting checkpoint 0d41805 and the phase 5 tested staged tree `d50a186` (base `b9e7f3f`) with per-file Git blob identities; the previous 4e9be3b record is kept byte-identical at `evidence-final/finalization-20261217/source-verification-4e9be3b.json` and the 7e443c8 record at `evidence-final/consolidation/source-verification-7e443c8.json`. Packaging requires the PASS gate and unchanged source objects. Deck/figure build tooling is listed separately in the record; the phase 5 gate ran with its current blobs. Publication SHA is recorded outside the archive to avoid a circular archive/commit hash. Earlier package manifests remain historical evidence.
