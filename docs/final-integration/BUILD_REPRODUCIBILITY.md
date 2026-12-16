# Build and submission reproducibility

Application setup/Mock commands: FINAL_DEMO_GUIDE.md and README.md. No credentials are required for Mock. The pre-bugfix971-test evidence is historical. The authorized runtime correction passed one new canonical gate:984tests+4subtests,22jobs,plus48targeted tests. No new model experiment was run.

Documentation tooling is optional and separate from the app. `requirements-deliverables.txt` declares the already-used Matplotlib3.11.2 plus report dependencies;Python>=3.11 is required for that version. No versions were upgraded and no fresh installation was performed in consolidation. Existing environment pip check passed.

```bash
python -m pip install -r requirements-deliverables.txt
python scripts/build_task_c_report.py
python scripts/build_final_figures.py --only 11-budget-followup
python scripts/build_final_presentation.py
python scripts/render_final_presentation_preview.py
```

The report builder accepts Arial(arial.ttf/arialbd.ttf) or DejaVu Sans(DejaVuSans.ttf/DejaVuSans-Bold.ttf). Linux defaults to /usr/share/fonts/truetype/dejavu;Windows to C:/Windows/Fonts. --font-dir remains explicit for other installations. Vietnamese coverage is required;the report template is retained. Existing historical offline chart is an evidence asset:build checks preserve its original bytes rather than committing incidental regeneration. Do not rebuild unaffected figures/decks merely to refresh timestamps.

PresentationPDF is explicitly a source-layout preview. Existing LibreOfficeWriter could not importPPTX because Impress was absent;actual Office render pending. OpenPPTX andexport PDF in a supported environment before submission.

Submission ZIP is assembled from an explicit source/docs/summary allowlist plus protected dependencies,not the filesystem wholesale. It excludes secrets,envs,caches,rawhumanprivate mappings,unnecessarylogs andduplicate UIreview archives. The manifest lists every includedfile,size,purpose,SHA256. Archive is outside its selected inputtree andnever includes itself. MissingCarchives are listed as external dependencies,not fabricated replacements.

The package identity is content-based and records bugfix starting source0ba602f and exact tested staged tree89cc46a9;finalpublication SHA is in local FINAL_COMPLETION_STATE.json. This avoids a self-referential archive/commit hash. Internal content manifest and external publication metadata have different purposes.
