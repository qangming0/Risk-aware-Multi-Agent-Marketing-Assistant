# Repository consolidation — current summary

> Snapshot tại 7e443c8. Trạng thái mới hơn (finalization 17/12/2026, source `4e9be3b`, 1014 tests + 4 subtests): xem [MASTER_TASK_TRACKER.md](MASTER_TASK_TRACKER.md) và [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Nội dung bên dưới giữ nguyên.

Starting source: `560bb905110e440767afc7911adbe3c0146b2cbe`, preserved in Git history and local `recovery/pre-consolidation-560bb90`. Runtime checkpoint: `d67f90514097a0fd1c25430be13339601ccc1a30`. Final canonical verification source: `7e443c8` (full identity and per-file blobs in [verification](evidence-final/current-source-verification.json)). Subsequent publication changes are documentation, verification evidence and packaging only.

Engineering gate **PASS** within the scope below. Human acceptance, Office rendering, scientific re-evaluation and main integration remain separate decisions. No live API call, main merge, release or tag was executed.

## Confirmed changes

- Simplified provisional DIRECT finalization: removed an artificial exception while preserving PARTIAL, unknown costs, no specialist promotion and genuine FAILED diagnostics.
- Replaced misleading API-configuration advice for ambiguous budget input with a Vietnamese request for one explicit cap. Local rejection remains PARTIAL; validators and call limits are unchanged.
- Removed five verified unused import symbols in four production modules. No public API, Agent role, prompt, specialist contract, model default or historical interface was removed.
- Declared the already-used optional Matplotlib build dependency; retained historical pins and installed versions. Added portable Arial/DejaVu report fonts. Fresh installation was not performed.
- Consolidated current setup/architecture instructions into the root README and a small documentation index, retaining historical documents and evidence paths.
- Packaging now consumes a PASS current-source verification record, checks source blobs and includes placeholder-only `.env.example`; real secrets and environments remain excluded.

The initial inventory contains **2,701 tracked files / 84,218,407 bytes**, across all 14 requested categories, with zero unknown classifications. Vendor tools, aliases and historically meaningful duplicate evidence were retained. **Zero tracked files deleted or moved.** Removed only 47 individually verified ignored CPython cache files; their paths, hashes and sizes are in the local cleanup ledger. Tests may recreate caches.

## Observed verification

| Scope | Actual result |
|---|---|
| Focused runtime tests during implementation | 84 passed; zero external network; protected assets verified |
| Final canonical matrix at `7e443c8` | **984 tests + 4 subtests; 22/22 jobs PASS; zero external network** |
| Controlled comparison | 4 existing cases × Single/Static/Agentic = 12 OFFLINE_MOCK runs; 4/4 fixture expectations per architecture |
| Production CLI | Help and explicit supervisor caption JSON passed through the offline guard |
| Actual Chrome / Streamlit Mock | 8 queries, 8 downloaded trace JSON files, 1 readable downloaded PNG; timeline visually inspected |
| Budget sequence | 5M → 2M → 0; allocations 4M → 1.6M → 0; distinct proposal/review identities |
| Honest partial/reset | Independent review PARTIAL; ambiguous cap PARTIAL with actionable message; fresh conversation clears messages and old cap |
| Security / integrity | Protected hashes unchanged; synthetic redaction fixture only; no secret finding; local dependency consistency passed |
| Documentation links | Local Markdown path checks passed; external URLs/anchors not network-certified |
| Report | **48 pages**, source/PDF hashes recorded; no empty or out-of-page text; all-page contact sheets inspected; existing 11 figures unchanged |
| Presentation | 16-slide editable PPTX; ZIP/XML parse PASS; source-layout PDF preview; **OFFICE_RENDERING_PENDING** |

These results do not measure semantic quality or billing. No comparable before subset was rerun, so no numerical quality-improvement claim is made. Matrix evidence covers settled source, not later runtime changes (none permitted in this closure).

## Milestones and remaining boundaries

R00–R11 and R13/R15/R16 passed. R12 is **HUMAN_REQUIRED**: [four-case live proposal](FINAL_LIVE_VALIDATION_PROPOSAL.md), source `d67f905`, at most **19 logical / 25 HTTP / 6 repairs / 921,600 reserved tokens / USD 0.512** estimated token ceiling before fees, zero new search/image requests and zero transport retries. It is not authorized or executed. R14 builds and assistant inspection passed; actual Office rendering remains pending. R17 packaging integrity and per-file checks passed (449 selected files plus the internal manifest). R18/R19 publication identities and final status are recorded externally in durable state and the final user report.

Historical C experiments retain runtime `9061450`, original failures and ratings. Original raw C archives remain **NOT_AVAILABLE**. The 391/393 maximum human ratings cannot reliably rank architectures; genuine calibrated re-evaluation is **HUMAN_REQUIRED**. Cached evidence does not establish freshness, credibility or fresh search quality. Fresh-environment installation and university-specific submission compliance are not certified.

## Reproduce and demonstrate

Use the [root README](../../README.md) for exact fresh-clone, dependency and Mock CLI/UI commands, and [build instructions](BUILD_REPRODUCIBILITY.md) for optional deliverables. Demo the caption, poster/5M plan, 2M follow-up, zero-budget follow-up, ambiguous cap, independent review, trace/artifact download and new conversation. Stay in Mock; scripted fixtures are labelled.

The submission ZIP and per-file manifest are under `output/submission/`. Its external `ARCHIVE_VERIFICATION.json` records the archive SHA256; an archive cannot contain its own checksum. Final publication SHA is recorded outside the archive in local `artifacts/final-integration/repository-consolidation/CONSOLIDATION_STATE.json` and the final user report.

After human approval only, fetch feature/main, verify their exact accepted SHAs, merge the published feature SHA into a clean main checkout with `git merge --no-ff --no-commit <approved-feature-SHA>`, review the staged merge, commit and push main normally. Stop on an unexpected main SHA or conflicts. This procedure was prepared, not executed; no release/tag is proposed automatically.

Detailed durable records: `artifacts/final-integration/repository-consolidation/` contains the state, inventory, cleanup/change ledgers, full matrix/browser logs, validation evidence and final report. These local logs are excluded from the submission; the compact verification and selected browser evidence are [shareable here](evidence-final/consolidation/browser-summary.json). The [master tracker](MASTER_TASK_TRACKER.md) remains authoritative for original member tasks.
