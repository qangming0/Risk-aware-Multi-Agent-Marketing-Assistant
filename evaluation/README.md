# Coordinator evaluation — v0.4.1

This runner evaluates **raw Coordinator Analysis**, independently of specialist execution. It does not call the engine, policy normalization, Research, Strategy, Creative or Risk & Cost. This boundary exposes Coordinator mistakes that engine guardrails would otherwise correct. It does not evaluate final answers, feedback loops or end-to-end safety.

## Run

From the repository root, using the existing virtual environment:

```bash
.venv/bin/python -m evaluation.coordinator --provider mock --split dev --output evaluation/results/dev-mock
.venv/bin/python -m evaluation.coordinator --provider mock --split held_out --output evaluation/results/heldout-mock
.venv/bin/python -m pytest -q
```

Mock uses the existing keyword classifier, ignores prompt changes and is **not evidence of LLM intelligence**. It requires no credentials. HTTP stubs in tests exercise the live adapter's contracts, budgets and arithmetic; they are not actual live evaluations.

For a real model, configure `OPENAI_API_KEY` through the environment and optionally `OPENAI_MODEL`. The app does not load `.env` automatically. No Tavily or image credentials are needed for this runner. Start with this bounded development comparison:

```bash
.venv/bin/python -m evaluation.coordinator --provider live --split dev --prompt baseline --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-dev-baseline
.venv/bin/python -m evaluation.coordinator --provider live --split dev --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-dev-current
```

Each command permits at most **three cases and six HTTP requests**, including the existing maximum of one repair per case. Together these two commands permit twelve requests. Case selection is deterministic in dataset order; the first three cases are a smoke check, not representative of all categories. Increase limits explicitly for broader development evaluation. The default live caps are also 3 cases / 6 requests / 4,000 completion tokens per request. The token cap bounds output, not total input tokens or a dollar amount. There are no transport retries or hidden specialist calls.

After reviewing development outputs and freezing a chosen prompt:

```bash
.venv/bin/python -m evaluation.coordinator --provider live --split held_out --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-heldout-current
```

Use separate output paths; existing files in a selected output directory are overwritten. `--dataset PATH` supports another versioned dataset; `--split all` selects both splits but is discouraged for prompt tuning. A missing key writes a not-run report and exits **2**, without any mock fallback. Exit **1** means invalid output, provider failure or incomplete API budget. Exit **0** means all selected analyses validated; it does **not** mean all rubric checks passed.

The provider sends strict JSON schema by default and uses the existing bounded repair mechanism. For an explicitly chosen legacy model, existing `OPENAI_SCHEMA_ENFORCEMENT=false` selects JSON-object mode with Pydantic validation. API compatibility still needs verification against the selected model. Usage is read from the provider's actual response, and `max_completion_tokens` is sent only when configured; see the [official Chat Completions API reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).

## Dataset and review

`dataset.vi.json` contains **40 authored Vietnamese cases: 28 development and 12 held-out**. Every case specifies a goal, all eight boxes, acceptable necessity sets with reasons, clarification behavior, assumption policy, scope, and review notes. Relevant cases add information provenance/importance/impact checks, risks, exclusions, alternative required paths and multi-turn context. No business input field is mandatory across every query.

The dataset was authored before the prompt changes. Held-out cases were not used to revise the prompt after execution. `manifest.json` pins the dataset, held-out subset and baseline/current prompt hashes; prompt snapshots are in `prompts/`. Updating these deliberately requires a new evaluation revision. The author knows the cases: this is a development holdout, not a blind or independently adjudicated benchmark. Do not tune the current prompt to held-out failures. Add fresh held-out cases for the next tuning round.

These are **provisional human rubrics**. Multiple labels may be acceptable, but the model should justify meaningful alternatives. A first label supplies a canonical reference, not the only valid execution path. Histories and previous analyses are authored context fixtures, not chained model rollouts. Open-ended goals, assumptions, exclusions, risk explanations and semantic justification require human review of validated `analysis` alongside the case annotation. The runner never sends expected annotations to the provider.

## Metrics

Every output directory contains `results.json` (validated analyses, per-case checks, safe API telemetry and metadata), `cases.csv` (compact case status/failure summary), and `report.md` (metrics, failure categories and case details).

| Measure | Definition |
|---|---|
| Requirement macro F1 | Acceptance-adjusted four-class F1 across all boxes. If a prediction is an allowed alternative, truth is assigned that label; otherwise truth is the first canonical label. Average only classes with actual or predicted support. Also report canonical F1 and per-class counts. This permissive score depends on allowed sets and is not standard single-label benchmark F1. |
| Required box recall | Correct REQUIRED predictions / boxes whose **only** acceptable label is REQUIRED. Alternative required paths have separate checks. |
| Unnecessary activation | REQUIRED/RECOMMENDED predictions where neither is allowed / all such negative box opportunities. False discovery among activated boxes is also recorded. No actual specialist execution is implied. |
| Clarification accuracy | Derived ASK / CONDITIONAL / NO_ASK falls within acceptable behaviors. Uses blocking question, Clarification box and task-relevant missing-information metadata. |
| Risk detection recall | Positive risk cases with `material_risk` or REQUIRED/RECOMMENDED Risk / annotated positive risk cases. This does not establish quality of risk reasoning. |
| Context preservation | Passing annotated context checks / context checks. Budgets compare exactly, distinguishing `null` from zero; text uses case/accent-insensitive aliases. |
| Information checks | Presence and provenance/importance/impact/value checks when annotated. Goal anchors and unsupported user-stated numeric values are additional diagnostics. These are lexical/structured proxies, not semantic judges. |
| Structured validity | Valid final Analysis / cases with observed valid/invalid structured output. Provider errors without output are excluded; successful-analysis rate includes them. Initial validity excludes transport failures/refusals. |
| Repair rate | Cases making a second request / cases making any API request. A repair prevented by the global API limit is not counted as an executed repair. Mock is N/A. |
| Tokens / latency | Sum only reported prompt/completion/total tokens, including repairs, with usage coverage. Unavailable usage is null; partial usage is not a complete total. Case wall time includes validation/repair/provider wait; mock latency is only local fixture computation. |

Invalid attempted cases contribute missing predictions to task metrics; budget-skipped and missing-key cases are **not scored**. Zero denominators produce null/N/A, not perfect scores. A valid schema does not prove a correct goal or plan. `case_rubric_pass_rate` includes diagnostic failures and should be reviewed with their details.

No keys, raw provider error bodies or unvalidated model outputs are retained. Inputs and validated analyses use the application's existing redaction. Use synthetic evaluation data; redaction is not a guarantee of anonymity for arbitrary business inputs.

## Recorded results and next step

See [v0.4.1 release report](../docs/releases/v0.4.1.md) and the four archived runs under `results/`. Both development mock prompt variants are identical by design. The held-out mock results describe fixture limitations. Live was not run because `OPENAI_API_KEY` was unavailable; its report contains null accuracy metrics and zero calls.

Next, run the bounded live baseline/current development comparison, review semantic false positives and missing requirements manually, then expand the development sample across categories before evaluating a freshly frozen prompt on held-out cases. Avoid selecting a prompt from a three-case smoke test.
