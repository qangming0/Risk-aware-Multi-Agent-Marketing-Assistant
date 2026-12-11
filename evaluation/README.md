> Stage 3 migration (09/12/2026): live CLI experiments now use the explicit authorization/budget
> gate in `evaluation.live`. Old live CLI examples below are historical and cannot bypass that gate.
> Mock commands and legacy programmatic evaluator interfaces remain compatible. See
> [live runner guide](live/README.md) and [current plan](../docs/development/v0.5.0-live-evaluation-plan.md).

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

For OpenAI, configure `OPENAI_API_KEY` through the environment and optionally `OPENAI_MODEL`. For Groq, use the commands below under Groq Cloud. The app does not load `.env` automatically. No Tavily or image credentials are needed for this runner. The OpenAI development comparison is:

```bash
.venv/bin/python -m evaluation.coordinator --provider openai --split dev --prompt baseline --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-dev-baseline
.venv/bin/python -m evaluation.coordinator --provider openai --split dev --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-dev-current
```

Each command permits at most **three cases and six HTTP requests**, including the existing maximum of one repair per case. Together these two commands permit twelve requests. Case selection is deterministic in dataset order; the first three cases are a smoke check, not representative of all categories. Increase limits explicitly for broader development evaluation. The default live caps are also 3 cases / 6 requests / 4,000 completion tokens per request. The token cap bounds output, not total input tokens or a dollar amount. There are no transport retries or hidden specialist calls.

After reviewing development outputs and freezing a chosen prompt:

```bash
.venv/bin/python -m evaluation.coordinator --provider openai --split held_out --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 4000 --output evaluation/results/live-heldout-current
```

Use separate output paths; the CLI refuses directories containing existing report files. `--dataset PATH` supports another versioned dataset; `--split all` selects both splits but is discouraged for prompt tuning. A missing key writes a not-run report and exits **2**, without any mock fallback. Exit **1** means invalid output, provider failure or incomplete API budget. Exit **0** means all selected analyses validated; it does **not** mean all rubric checks passed.

The provider sends strict JSON schema by default and uses the existing bounded repair mechanism. For an explicitly chosen legacy model, existing `OPENAI_SCHEMA_ENFORCEMENT=false` selects JSON-object mode with Pydantic validation. API compatibility still needs verification against the selected model. Usage is read from the provider's actual response, and `max_completion_tokens` is sent only when configured; see the [official Chat Completions API reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).

## Groq Cloud

Configure the shell without putting a key in source or shell history:

```bash
export LLM_PROVIDER=groq
export GROQ_MODEL=openai/gpt-oss-120b
read -rsp 'Groq API key: ' GROQ_API_KEY
export GROQ_API_KEY
```

Single Coordinator smoke case, with at most two HTTP attempts including repair:

```bash
.venv/bin/python -m evaluation.coordinator --provider groq --split dev --prompt current --limit 1 --max-live-cases 1 --max-api-calls 2 --max-completion-tokens 2000 --output evaluation/results/groq-smoke-current-01
```

Then run the bounded development baseline/current comparison separately:

```bash
.venv/bin/python -m evaluation.coordinator --provider groq --split dev --prompt baseline --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 2000 --output evaluation/results/groq-dev-baseline-01
.venv/bin/python -m evaluation.coordinator --provider groq --split dev --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 2000 --output evaluation/results/groq-dev-current-01
```

For rate-limit-aware reruns of those same three-case pilots, keep the model and output cap unchanged and use fresh directories:

```bash
export GROQ_MODEL=openai/gpt-oss-120b
.venv/bin/python -m evaluation.coordinator --provider groq --split dev --prompt baseline --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 2000 --min-request-interval-seconds 65 --output evaluation/results/groq-dev-baseline-paced-65s-01
sleep 65
.venv/bin/python -m evaluation.coordinator --provider groq --split dev --prompt current --limit 3 --max-live-cases 3 --max-api-calls 6 --max-completion-tokens 2000 --min-request-interval-seconds 65 --output evaluation/results/groq-dev-current-paced-65s-01
```

`--min-request-interval-seconds` defaults to **0** and accepts finite nonnegative seconds. In live mode it uses a monotonic clock to space request starts, including the one permitted repair. The first request starts immediately. Processing time counts toward the interval: a request taking two seconds is followed by a 63-second wait at interval 65. Mock never sleeps. The interval applies only to a single provider instance; the explicit shell wait separates these two runs. If a previous run returned 429, also honor its Retry-After and any daily quota reset before starting either command. Pacing is conservative scheduling, not a guarantee against organization-wide token/request limits.

Every HTTP attempt retains its phase (initial/repair), whether a response was received, a safe finish reason, and a validation outcome. Invalid responses retain only categories (JSON parsing, schema/Pydantic, semantic, empty/incomplete/truncated output, or envelope), allowlisted error codes and schema-owned field paths. Unknown path keys become `<field>`; raw invalid text, input values, validation messages, contexts and raw provider errors are never saved. A rate-limited repair preserves the original validation diagnostic alongside the 429 diagnostic. One repair remains the maximum; there are no automatic transport retries or paid-provider fallbacks.

Success and error responses capture only `retry-after`, `x-ratelimit-limit-tokens`, `x-ratelimit-remaining-tokens`, `x-ratelimit-reset-tokens`, `x-ratelimit-limit-requests`, `x-ratelimit-remaining-requests`, and `x-ratelimit-reset-requests`. Quotas are numeric, resets are validated duration strings, Retry-After dates become seconds, and unexpected values are omitted. Metadata includes these observations, the pacing configuration, intentional wait, summed request processing/transport latency, and end-to-end evaluation duration. Per-case JSON/CSV and Markdown retain the initial/final validation outcomes and whether a repair was attempted or rate-limited.

Existing `mean_latency_ms` keeps its original definition: end-to-end case time including validation, repairs and pacing. Added request latency excludes intentional pacing but includes network and response decoding; pure model compute time cannot be isolated. Evaluation duration excludes writing report files. Incomplete runs are explicitly marked **INCOMPLETE EXPERIMENT** and must not be compared directly as baseline/current results; first obtain completed runs with matching cases and settings. Previous reports, prompts, labels and dataset hashes are unchanged. This pacing change has only deterministic tests; no real requests were made while implementing it.

These commands permit two, six, and six requests respectively, not a guaranteed token/dollar total. A 2,000-token completion cap may truncate a long Analysis or consume capacity on reasoning tokens; increase it explicitly only after reviewing the smoke result and account limits. Input tokens also count toward quota. Do not tune the frozen prompts or labels during provider integration. Choose a new directory suffix for each rerun; prior OpenAI and mock reports remain intact.

`--provider groq` explicitly selects Groq regardless of `LLM_PROVIDER`; `--provider openai` explicitly selects OpenAI. The legacy `--provider live` uses `LLM_PROVIDER`, defaulting to OpenAI when unset. Default `--provider mock` stays offline. Metadata, per-case results, CSV, Markdown, and API records identify the selected provider and model. API records additionally retain the server's `response_model` when supplied; otherwise it remains null.

Groq uses the fixed endpoint `https://api.groq.com/openai/v1/chat/completions`, only `GROQ_API_KEY`, and the shared adapter. OpenAI keys are never substituted. Groq always requests strict JSON Schema even if OpenAI legacy mode is configured. No streaming, tools, or OpenAI-only request fields are added; `max_completion_tokens` is shared. Image generation is unsupported and fails without contacting OpenAI. Coordinator evaluation uses neither Tavily nor images.

Compatibility was checked against [Groq's structured-output requirements](https://console.groq.com/docs/structured-outputs): the actual Analysis and AgentResult wire schemas have required properties, closed objects, nullable unions, enums, and resolvable `$defs`/`$ref`. Existing `minLength`/`minimum` constraints are retained, as are every Pydantic and semantic check. HTTP stubs exercise actual serialized requests and semantic repair. The user subsequently reported a successful GPT-OSS-120B Coordinator smoke test: one valid Analysis, one API call, 3,495 tokens. That single case does not establish broad model quality or all schema paths. Unsupported schema responses fail closed; there is no automatic JSON-mode downgrade. No real requests were made while implementing pacing.

The [Groq rate-limit documentation](https://console.groq.com/docs/rate-limits) currently lists GPT-OSS-120B free-plan limits of 30 RPM, 1,000 RPD, 8,000 TPM and 200,000 TPD; exact organization limits may differ and change. Check your account Limits page. The runner does not predict tokenization or enforce organization-wide quotas. It preserves case/request/output caps, counts failed HTTP attempts and repairs, and stops the provider instance after any 429. No automatic transport retries occur. Other terminal configuration failures (authentication, unsupported model/schema) also stop subsequent cases. Skipped cases receive no accuracy scores.

`Retry-After` seconds or HTTP dates are converted to a safe numeric delay and exported; the runner does not retry after that delay. Wait at least that long before starting a new run; exhausted daily quota requires waiting for reset. Diagnostics distinguish authentication, quota, rate limit, unsupported model, schema, network, server, request, refusal and invalid structured output. Ambiguous 429 responses are conservatively rate limits. Bodies, messages, keys and unvalidated outputs are not persisted. A network/server failure fails its case without retry and may allow the next case within the configured cap. No paid-provider fallback exists.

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
