# Build and submission reproducibility

Application setup/Mock commands: FINAL_DEMO_GUIDE.md and README.md. No credentials are required for Mock. The pre-bugfix971-test evidence is historical. The authorized runtime correction passed one new canonical gate:984tests+4subtests,22jobs,plus48targeted tests. No new model experiment was run.

Documentation build tools are separate from application dependencies. Observed figure environment: Matplotlib3.11.2,Pillow12.3.0;existing accepted report environment uses requirements-report.txt. No packages were installed during completion. Fresh installation/recreation of optional build environments has not been validated here.

```bash
python3 scripts/build_final_figures.py
python3 scripts/build_final_presentation.py
# Use existing report-enabled interpreter for the two commands below:
python scripts/render_final_presentation_preview.py
python scripts/build_task_c_report.py --font-dir PATH_TO_EXISTING_FONTS
```

Report builder expects arial.ttf/arialbd.ttf filenames with Vietnamese coverage. Existing manual-QA report-fonts were reused. The build regenerates the historical offline chart as a side effect;finalization preserved its original bytes. Do not overwrite protected/evidence assets when reproducing a report. Newfigures have PNGandSVG sources;PPTXtext/layout iseditable andchartimages are regenerated fromscripts,not nativePowerPointcharts.

PresentationPDF is explicitly a source-layout preview. Existing LibreOfficeWriter could not importPPTX because Impress was absent;actual Office render pending. OpenPPTX andexport PDF in a supported environment before submission.

Submission ZIP is assembled from an explicit source/docs/summary allowlist plus protected dependencies,not the filesystem wholesale. It excludes secrets,envs,caches,rawhumanprivate mappings,unnecessarylogs andduplicate UIreview archives. The manifest lists every includedfile,size,purpose,SHA256. Archive is outside its selected inputtree andnever includes itself. MissingCarchives are listed as external dependencies,not fabricated replacements.

The package identity is content-based and records bugfix starting source0ba602f and exact tested staged tree89cc46a9;finalpublication SHA is in local FINAL_COMPLETION_STATE.json. This avoids a self-referential archive/commit hash. Internal content manifest and external publication metadata have different purposes.
