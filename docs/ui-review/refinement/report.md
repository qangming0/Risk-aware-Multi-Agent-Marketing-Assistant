# CS311 targeted workspace refinement

Workspace verification: PASS. All 26 tests pass. Chrome/Playwright passes at eight viewport sizes with no reported browser errors, horizontal overflow, clipped tested controls, unnamed text inputs or contrast failures in 44 visible-state samples. This is targeted workspace QA, not a complete WCAG certification.

[Before/after comparison and state screenshots](compare.html) · [Browser results](after/results.json) · [Preserved source hashes](preserved-files.json)

## Scope and direction

Applied Unslop, Design Taste and Hallmark in app-screen polish scope. Product: a coffee-shop marketing advisory team. Character: calm, precise and warm. World: working briefs, critique and a review ledger. Moments: actual structured results and recorded collaboration. Signature: identifiable agents and separate necessity/execution statuses.

Preserved the existing warm neutral palette, system typography, Streamlit framework and default sidebar/conversation/inspector architecture. No new theme, framework, project, decorative images, simulated progress or invented activity. Landing-page hero, photograph, section-height, word-budget and grid rules were excluded as explicitly requested. Unslop credit remains Damir Sokolovsky (@heydamir), CC BY 4.0.

Edited `app.py`, `ui/presentation.py`, `ui/workspace.css`, `.streamlit/config.toml` and `scripts/capture-ui.mjs`. Added `ui/response.py` and seven focused presentation tests in `tests/test_presentation.py`. No existing application file was deleted. Hash comparison confirms all six `marketing_team/*.py` files and both original test files remain byte-for-byte unchanged. Agent prompts, routing, models, policies, providers and advisory boundaries are unchanged. No dependency was added.

## Implemented refinement

**Agent observability.** Adjacent delegation, tool, result and revision events are grouped without reordering or dropping a source event. Each group identifies the recorded agent, task, step range and available response status. Revisions and requests for collaboration are explicit; tool names are localized. Overview counts are calculated from the actual events. Finalization appears only when `FINALIZE` exists. Every group exposes its original events through disclosure; the existing full event dataframe and original JSON download remain available. No timestamps, durations or live execution have been fabricated.

**Responses.** Actual agent results determine which sections appear. Recommendations, costs, assumptions, risks, mitigations and assessments have separate headings. Equal results shared by multiple boxes appear once. Live coordinator synthesis is retained when present, and the original response remains under “Phản hồi gốc”. Direct answers and requests without structured results stay ordinary prose. Session messages retain their own result snapshots, so follow-ups do not replace earlier findings.

Vietnamese amounts use digit grouping and the đồng symbol, for example `4.000.000 ₫`. Known internal enum labels are translated for display; URLs, original results and downloaded JSON are preserved. Budget summaries require a nonempty canonical structured cost list with every amount known, nonnegative and integral. Missing amounts never become zero, partial amounts are never presented as a total, and duplicate review costs are never added twice. A reference cap and unallocated/over-budget difference appear only when the analysis contains a valid cap. These are proposals, not actual expenditure or approval.

**Requirement ledger.** All eight boxes and the four necessity values remain intact. Each task has a role-specific Material icon, clear execution status and a separate necessity column. Completed, failed and blocked states retain readable text as well as semantic color. Technical enum values sit behind disclosure. Nested technical disclosures no longer inherit the outer row’s expand/collapse marker.

**Workspace.** A native keyboard-operable toggle hides and restores the inspector while retaining the default three panels. Generated images have a full-width preview and a larger native dialog, dismissible with Escape. The empty state has a restrained type hierarchy and a visible composer label. Sidebar agent names, roles and observed participation are separated; inactive agents say “Chưa tham gia”, rather than implying that a task is waiting. Mobile navigation remains the native collapsible sidebar. Development toolbar controls are disabled through the viewer configuration.

## Verification

- All 19 original tests passed unchanged; seven presentation tests also passed: **26 passed**. Command: `PYTHONPATH=/tmp/cs311-test-deps .venv/bin/python -m pytest -q`.
- New tests cover currency and enum localization without URL changes; valid, unknown and zero budget values; no cost double counting or source mutation; exact chronological retention of all events; real revision/re-routing targets; no fabricated finalization; conditional fact sections; escaped external text; and all necessity values.
- Actual local Chrome was driven through the installed Playwright at 1440×900, 1280×800, 1920×1080, 1024×768, 820×1180, 768×1024, 390×844 and 320×740. Each size has empty, conversation, budget, requirements, timeline and artifact captures. Phone captures include the opened sidebar and the end of the full eight-box ledger.
- Browser interaction checks cover mock budget/poster generation, actual revision and re-routing records, raw event disclosure, PNG/JSON downloads, follow-up history, session reset, prompt submission, a caption without a budget card, an unknown-cost risk review, a direct answer without a structured template, blocked external action, and Live-mode reset without an API call.
- Keyboard checks exercise Enter on a requirement disclosure, a visible 2px focus outline, Space on the inspector toggle, and Escape to close the expanded image dialog. Visible composer naming and native text-input accessible names are checked.
- Contrast sampling uses computed foreground colors composited against ancestor backgrounds, with 4.5:1 for ordinary text and 3:1 for large text. All **44 sampled visible states** pass. Overflow and clipped-control checks pass at all eight sizes. Role glyph rendering is checked, not just the presence of icon markup.
- Visual inspection found and corrected Streamlit stripping inline SVG icons, a clipped phone toggle label, unintended alignment of the icon span in result headings, inherited nested disclosure markers and an unthemed informational surface. Final screenshots were inspected for the corrected icons, aligned results, mobile controls, full ledger, critique/revision, collaboration and final outcome.
- Hallmark stylesheet lint: **0 FAIL, 0 REFLEX, 0 WARN**. Its optional rendered tier reports that `puppeteer-core` is absent. The browser verification above uses installed Playwright; no Hallmark rendered-lint pass is claimed. `node --check scripts/capture-ui.mjs` passes.

## Remaining limitations

- Execution is synchronous. Activity is an honest record available after the engine runs; this UI does not stream agent events or replay them as live progress.
- The existing event model does not retain intermediate rejected budget amounts or the full discarded critique. The timeline shows the actual recorded revision target/status, tool events and final structured critique. It cannot reconstruct the missing intermediate text without changing the backend.
- Browser result scenarios use actual execution through `MockProvider`, clearly labeled as Mock. Live API calls were not made. Rendering tests cover the data structures used by both modes, but do not certify external provider behavior.
- These are Chrome viewport checks, not physical-device, Safari or assistive-technology testing. Contrast was sampled in the visible captured states, not exhaustively across every possible provider output. No complete accessibility certification or performance benchmark is claimed.
- Native Streamlit controls and panel scrolling remain. The inspector hides as a whole; individual requirements and technical records use independent disclosures. No additional responsive framework or application shell was introduced.

No external assets, client photographs, assumed product metrics or additional material are required for this refinement.
