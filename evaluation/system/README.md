# Offline system experiments

Historical fixture default remains guided-v2. For the current product interface,select --coordinator-interface supervisor-v2 explicitly. Current setup and evidence scopes: [root README](../../README.md).


Three configurations share `SystemAnswer`, `SystemEvaluationCase.runtime_input()` and the same
common scorer. `fixture`, `expected`, IDs, split and rubric are evaluator-only. Providers are
explicit authored scripts: results test software behavior, not model quality or creativity.
The 12 development / 4 held-out cases are author-aware, not a blind benchmark.

- **single**: one logical role handles the complete request and can request local searches/images;
  no specialist calls, delegation or cross-Agent feedback. Multiple bounded calls are permitted
  for tool observations; one logical Agent does not mean one HTTP request.
- **static**: Coordinator selects the initial dependency graph, then fixed specialist scheduling;
  dynamic support, cross-Agent revisions and Research refinement are disabled. Mandatory safety
  gates can still promote independent financial/risk review. A rejected proposal stays partial.
- **agentic**: normal Engine policy with targeted support, feedback revisions and local refinement.

All receive identical runtime facts, constraints, budget, history and evidence. All tool adapters
return the same available fixture evidence. No architecture receives gold output. The single-role
prompt includes planning, uncertainty and self-review rather than an intentionally weak baseline.
Image authorization uses a conservative lexical guard in the single offline adapter; future live
experiments must adjudicate intent equivalence. Single images, like normal Mock images, are Pillow
placeholders. Campaign costs use deterministic arithmetic and remain distinct from API costs.

## Protocols

`matched`: explicit common caps (32 logical decisions, 5 search attempts, 2 images); use `--limit`
to preregister a smaller identical budget for all architectures. Repairs will additionally require
matched physical-request caps in future live experiments. `natural`: retain each workflow's bounded
normal defaults, reporting resource use rather than forcing equal call counts. Neither protocol
rewards delegation counts. More steps are mechanism diagnostics, not a quality score.

```bash
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration agentic --split all --output /tmp/cs311-system-new
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration single --protocol matched --split dev --limit llm=8 --output /tmp/cs311-single-new
.venv/bin/python scripts/offline_validate.py module evaluation.system --configuration agentic --ablation dynamic_support --output /tmp/cs311-no-support-new
```

The runner rejects non-Mock providers and existing output directories. Artifacts are
`run_config.json`, `cases.jsonl`, `metrics.json`, `report.md`. Identity includes dataset SHA256,
prompt asset hashes, provider, Git HEAD/dirty flag and complete configuration. Preserve run files.
Unknown token/request telemetry stays null for scripted adapters. Semantic review is separate:
0=fails, 1=partial, 2=satisfactory; reviewer identity/notes required for actual manual review.
Review intent, claim-by-claim grounding, relevance, decision quality, feasibility, assumptions,
budget realism, risk coverage, creative alignment and usefulness. All ratings remain null until
someone actually reviews the output. Structural checks cannot determine semantic constraint
compliance or required-information coverage; those common metrics remain null.
