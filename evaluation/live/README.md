# Stage 3 — Gated live evaluation infrastructure

Examples below are historical harness usage, not spending authorization. [FINAL_LIVE_VALIDATION_PROPOSAL.md](../../docs/final-integration/FINAL_LIVE_VALIDATION_PROPOSAL.md) is a historical Groq proposal; it does not authorize Gemini or changed source. Any new workload requires a separate proposal and approval. Do not resume stopped Phase6C or rerun incomplete outputs without a new decision.


Preparation implemented; no real API execution was authorized or performed. Mock is the default.
Application version remains 0.4.1. The five production Agents and their canonical contracts remain.

## Entry points

```bash
.venv/bin/python -m evaluation.live --suite coordinator --provider groq --model openai/gpt-oss-120b --case dev-01 --budget evaluation/live/proposed-smoke-budget.json --dry-run --output artifacts/dry-smoke-new
.venv/bin/python -m evaluation.live --schema-report
.venv/bin/python -m evaluation.system --live-evaluation --provider groq --model openai/gpt-oss-120b --case SYS02 --budget evaluation/live/proposed-smoke-budget.json --dry-run --output artifacts/dry-system-new
.venv/bin/python -m evaluation.agents --live-evaluation --agent strategy --provider groq --model openai/gpt-oss-120b --case LS02 --budget evaluation/live/proposed-smoke-budget.json --dry-run --output artifacts/dry-strategy-new
```

Run from repository root. Output paths must be NEW. The offline guard changes cwd, so use absolute
budget/output paths when calling through `scripts/offline_validate.py`. Dry-run never constructs a
live provider or opens a usage ledger, and needs no credentials. Missing budget/model prevents live
execution. A proposed budget file is not approval. Live requires ALL of:

- explicit `--provider groq|openai|gemini`, `--model`, complete `--budget`;
- `--authorize-live`, a public `--authorization-id`, and exact normalized `--approval-budget-sha256`
  printed by dry-run;
- locally configured credentials for that selected provider; no other provider/key substitution;
- a unique output directory and persistent `--ledger` (default `artifacts/live-usage.sqlite3`).

The authorization label binds transactionally to one experiment in the ledger. Repeating it in a
new directory cannot create a fresh budget. Resume may bind another explicit label to the same
experiment, but cannot increase/reset its budget. A new authorized experiment needs a new label.
This is an operator/CLI opt-in boundary, not an OS sandbox against arbitrary Python programs.

Legacy Coordinator module live CLI flags now route through this same gate. Old live examples with
implicit limits must migrate; programmatic `evaluation.coordinator.main(argv)` remains compatible
for existing tests/libraries. Normal interactive App/CLI execution is separate from experiment runs.
Original system/specialist CLIs remain Mock-only unless `--live-evaluation` selects the gated path.

## Runtime/data boundary

Scopes: coordinator, research, strategy, risk_cost, creative, specialists, system. Coordinator uses
the original 40-case dataset by default. System uses the original 16-case dataset. New specialist
live inputs are `cases.vi.json` (10 dev, 2 held-out), with explicit user facts, constraints, evidence,
proposal inputs and feedback. They do NOT reproduce the old ScriptProvider fixture selectors.
Use `--dataset`, `--split`, repeated `--case`, `--limit`, `--repetitions` explicitly. Default limit is 1.
Evaluator IDs/splits/expected/rubric are never passed to production prompts. Runtime identity is
hashed separately from dataset identity. Source/prompt/configuration/generation hashes are pinned.

The live system path injects the actual production ExperimentProvider into the common Engine/
single-role adapter. Single has no specialist delegation. Static disables support/revisions/Research
refinement while preserving safety gates. Agentic uses normal bounded routing. All get the same
facts/evidence. Live output does not score offline scripted completion expectations; this metric is
null. Exclude SYS12 (scripted fault selector) and SYS14 (zero-resource software stress) from semantic
comparisons; preserve them in original offline tests. No benchmark labels were changed.

## Quota ledger and limits

ExperimentBudget requires explicit physical/logical/repair/output/input/total-token limits, RPM,
optional TPM/RPD, pacing, search/image counts, case/experiment duration, consecutive failures,
transport retry count and maximum backoff. Optional TPM/RPD/total values must explicitly be null if
not supported/known. No current vendor plan limits are hardcoded. Proposed values are software caps,
not observations of the user's account. A UTF-8 byte/framing bound is deliberately conservative;
it is not a tokenizer. Raw schema/input byte allowances, configured maxima, estimates and the
archived one-case observation are distinguished in dry-run. API cost remains unknown.

SQLite `BEGIN IMMEDIATE` reserves every transport attempt BEFORE sending, including failures,
repairs and bounded retries. A crashed/unknown request keeps its reservation, never free usage.
Rows record experiment/case/unit/Agent/provider/model, attempt number, UTC timestamp, status,
category, reported tokens, conservative token charge, latency, repair/retry reason and validation.
Missing usage remains null; conservative charges are separate. Local rows cannot observe other
applications/account-wide usage. All local cooperating runs must share the same ledger/quota scope.
Do not change/delete the ledger to get more quota. `--per-case-requests` and `--per-case-logical-calls`
provide equal unit caps for matched comparisons; the experiment cap also spans every case/config/
repetition. Natural execution retains normal Engine bounds within approved global caps. An
underfunded comparison stops incomplete and must not be treated as a completed quality comparison.

Retry-After is persisted and never shortened. Rate/network/server retries require an explicit
nonzero retry budget and fit bounded waits/deadlines. Defaults propose zero transport retries.
Authentication, provider quota, unsupported model/schema terminate. Not every 429 is temporary.
Consecutive failures count failed transports and terminal invalid structured cycles; an initial
invalid output successfully repaired is not a terminal failed cycle. No automatic paid fallback.
Case and experiment wall deadlines include downtime on resume. They are cooperative: in-flight
urllib transport still has its existing 45-second timeout and cannot be forcibly cancelled.

External search/image execution needs separate flags, credentials/capability and nonzero approved
budgets. Default searches only read the same locally supplied evidence; that is not live market
search. Image failure preserves useful text. Groq images are unsupported by the adapter. OpenAI
image model is explicitly recorded; image execution with a non-null hard total token cap is refused
because this adapter cannot measure image token billing. Start smoke/pilots with both budgets 0.

## Resume and artifacts

Keep experiment.json and the original SQLite ledger. Identity includes model, strict wire mode,
source/prompts, dataset, actual runtime inputs, budget, configurations, ablations, repetitions and
generation settings. Changed identities/missing ledger reject resume. Successful case artifacts are
immutable and never rerun. Incomplete cases require `--retry-incomplete`; orphaned transport after a
crash also requires this flag. Old attempts remain visible and charged. Output summaries/review/
usage exports are versioned; historical exports never overwritten. POSIX flock prevents simultaneous
writers to one output directory; SQLite serializes cooperating request reservations across runs.

```bash
# Future use only, with the SAME original settings and approved budget:
.venv/bin/python -m evaluation.live --suite coordinator --provider groq --model openai/gpt-oss-120b --case dev-01 --budget evaluation/live/proposed-smoke-budget.json --authorize-live --authorization-id stage3-smoke-01 --approval-budget-sha256 01ebb12da38d7daced9adef2474020f60e7cf638aa5774b15a30d56978dcc622 --ledger artifacts/live-usage.sqlite3 --resume artifacts/live-smoke-coordinator-01 --retry-incomplete
```

Explicit retry can clear resolved authentication/consecutive-failure stops; spent limits do not
reset. Quota/model-identity/token-overrun stops remain terminal. Expired duration budgets need a
new authorized experiment; do not change budget identity under an existing run. Exactly-once billing
cannot be guaranteed after a transport crash: unknown attempts stay charged conservatively.

## Raw responses, human review and analysis

Only the public structured-content channel is retained, with credential/PII redaction and omission
of reasoning/private fields. No provider reasoning streams, private chain-of-thought, full error
bodies or headers/credentials are stored. Initial/final validation status is saved separately; a
redacted invalid public response is not presented as valid output. Hashes/paths are preserved as
identifiers rather than corrupted by content-redaction regexes. Redaction is not complete DLP.

Review exports use seeded randomized order and anonymous IDs. Share `review.jsonl`/`rubric.md`, not
`private-mapping.json`. Architecture can still be inferred from prose: blinding is imperfect.
Isolated Agent review includes redacted model-public outputs so reviewers can distinguish model
judgment from Python guard overrides. System review shows the common final answer, hiding pipeline
metadata; evaluators can inspect private traces for error attribution. All 11 ratings start null.
Use 0=fails, 1=partial, 2=satisfactory, null=not evaluated/not applicable with notes; reviewer and
notes are required for ratings. No LLM judge or automatically fabricated human score exists.

```bash
.venv/bin/python -m evaluation.live --analyze artifacts/live-smoke-coordinator-01 --annotations artifacts/reviewer-a.jsonl --analysis-output artifacts/analysis-new
```

Analysis separates completed/incomplete cases, declared task outcomes, API/logical/repair counts,
observed usage/coverage, latency mean/median, failure categories and genuine ratings. Paired semantic
differences require matching reviewed completed cases/repetitions. Multiple reviewer ratings are
averaged per paired unit, duplicate reviews by the same reviewer rejected. No significance claim
is inferred. A machine-completed evaluation case can validly return WAITING/PARTIAL/NEED_REVISION;
completion rate is not intelligence or task success. Error-attribution labels stay null until review.

## Supervisor interface (Option B, offline verified only)

Use `--interface-version supervisor-v2` with `--suite system` for compact CoordinatorDecisionV2 plus existing typed specialists. Static/Agentic share this semantic interface; Single stays independent. Zero transport retries are required. Source identity pins supervisor schema/prompt/adapter; old live approvals cannot authorize changed source. Coordinator raw public decisions and canonical analysis are stored separately in `coordinator_traces`, with role-policy/handoff events in system output. `--dry-run` remains request-free. Historical `legacy` / `role-decision-v1` and frozen artifacts remain available; no live Option B verification has occurred.
