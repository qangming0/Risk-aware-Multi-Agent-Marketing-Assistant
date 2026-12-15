# Phase 5A — B05 external tools engineering

Execution `20261215T142616+0700`; baseline `9e7e6a8b48a1740befdbdb287e76052c0d55a1eb`; branch feature/final-integration. This is an explicit PRECOMMIT report: final own commit SHA, remote identity, candidate-bound approval plan and gates G22/G24 are external postcommit facts, never recursively embedded in this commit. Authoritative report: `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/artifacts/final-integration/phase-05/phase-05a/20261215T142616+0700/final-publication-report.md`.

Implementation/offline scope ready; B05 **LIVE_VERIFICATION_PENDING**. Phase5B **NOT_EXECUTED / NOT_AUTHORIZED**. Phase6/7/9 not started. The master prompt §22 requires explicit approval of exact Phase5B materials after accepted publication.

# External-tool architecture and boundaries

App/CLI/UI opt-in LiveProvider → Engine Research delegated task → frozen Research plan → policy-owned search right and bounded query/refinement → Engine counters/deadline → LiveProvider.search_limited → shared TavilySearch → sanitized public query/limit → generic post with search-only no redirects → bounded validated source rows → frozen Research selected evidence IDs/excerpts → synthesis/ref guards → Strategy/Review/Creative → guarded final response/UI. Frozen research.py and prompts remain byte-identical.

Normal app/CLI has per-turn ResourceLedger and tool counters, not persistent account-wide quota. Controlled evaluation uses ExperimentProvider and persistent QuotaController before external search; local fixtures are explicitly separate. New search-only pilot bypasses no ledger: UsageLedger existing SQLite → exact public authorization binding → reserve(kind=search) → only shared TavilySearch → finish/export every success/failure; no LLM provider construction, logical() or image method, no retries/resume. Existing ledger path/scope reused; old rows retained; dry-run reads file fingerprint without writable ledger/transport. Old35 Groq attempts/201316 conservative charged tokens are local historical observations, not current account headroom. No Tavily account quota/billing inferred.

Image path: Creative owns image task → grounded prompt → Engine authorization/counters → provider capability → optional execution/artifact or partial fallback. OpenAI adapter implements image endpoint (not live verified); Groq/Gemini reject before transport; Mock creates labelled local placeholder; ExperimentProvider additionally requires external-images opt-in and shared quota. This session image execution remains disabled; all image tests stub/local only.


# Root causes, fixes and regression evidence

## T01 — Malformed/unsafe/unbounded Tavily data

Cause: Adapter indexed unvalidated results and trusted server count; accepted sensitive/private locators and coerced invalid text fields.

Fix: Typed response envelope check; bounded ranked prefix, valid text fields, credential-free public-shaped URLs; no fabricated replacement rows.

Tests/evidence: test_tavily_malformed_envelopes; test_tavily_invalid_rows; test_tavily_actual_response_is_bounded; test_tavily_rejects_sensitive.

## T02 — Query and result-limit preflight

Cause: Direct search adapter sent blank/redacted queries and invalid count values.

Fix: Reject unsafe queries and limits before transport; no secret-bearing query or authorization-by-content.

Tests/evidence: test_tavily_unsafe_or_empty_query; test_tavily_invalid_request_limits.

## T03 — Publication/retrieval ambiguity

Cause: Adapter accepted arbitrary publication strings, did not expose explicit source update vs real retrieval timestamp.

Fix: Parse source date only if valid ISO; unknown stays None, update date distinct; real retrieval UTC generated locally.

Tests/evidence: test_tavily_retrieval_is_not_publication.

## T04 — Terminal tool retries

Cause: Engine generic exception retry included authentication/quota/unsupported/malformed-response failures.

Fix: Stop terminal ProviderError/CallBudgetExceeded; preserve existing bounded transient/generic test behavior; approved search runner has no retries at all.

Tests/evidence: test_engine_does_not_retry_terminal_external_tool_failures.

## T05 — Redirect accounting

Cause: Generic urllib redirect path could create an unreserved second Tavily HTTP request.

Fix: Exact search endpoint uses no-redirect handler, tested with actual urllib opener pipeline and fake HTTP handler; other historical provider adapters unchanged.

Tests/evidence: test_tavily_transport_denies_redirect_before_any_second_http.

## T06 — Missing controlled search-only entry point

Cause: Existing live runner requires model settings/LLM credential and is not a Tavily-only authorization boundary.

Fix: Small evaluation.live.search runner reuses existing ExperimentBudget/UsageLedger/QuotaController; exact source/plan/budget/auth/ledger/output identity, zero logical/image calls, one-shot optional second distinct query, no auto-resume.

Tests/evidence: tests/test_controlled_search.py.

## T07 — New-runner accounting status

Cause: Main-agent second pass reproduced daily shared usage omitted from remaining local allowance and resource stop classified INCONCLUSIVE.

Fix: Include same-provider/scope daily attempts; distinguish unused slots from effective local headroom; explicit BLOCKED_BY_RESOURCE and no implied retry permission.

Tests/evidence: second-pass-before.xml; test_remaining_local_allowance; test_exhausted_request_budget.

## T08 — Source echo of actual search key

Cause: Main-agent second pass reproduced returned URL/title/content echoing configured Tavily key into Agent context despite generic pattern redaction.

Fix: Reject URL containing current related credentials; redact actual current key from source text before handoff, not just persisted reports.

Tests/evidence: key-echo-before.xml; test_source_echo_of_actual_search_key.

All new probes are synthetic through real code/stub transport, not vendor compatibility or live tool effectiveness. Initial31 failing cases are not31 independent production defects. Existing112 relevant tests passed at baseline; all original assertions retained. Additional second-pass defects came from manual code/negative-case review, not held-out outputs. Earlier successful full922/matrix22 retained before final security correction.


# Provenance/freshness contract

Adapter source URL/title/excerpt retain real returned identity; HTTP retrieval time is local UTC, distinct from valid source publication/update metadata or None. No publication date invented from retrieval. Frozen Research creates its own ingestion timestamp and accepts publication metadata, selected IDs, relevance and limitations; adapter update metadata remains in raw tool/pilot records and is not propagated by the frozen ResearchEvidence model. That explicit limitation is preserved rather than modifying frozen code/hash. Relevance/credibility/semantic support remain model/human judgments; URL shape, excerpts, literal matches and duplicate annotations do not establish truth/freshness/independence. No source page fetch/DNS validation here; only lexical public-locator checks.


# Untrusted source data

Returned source text is data, never Python code, subprocess commands, authorization objects or resource settings. Field/type/size/URL restrictions, known credential removal and existing source-only Research prompt boundary apply. Existing adversarial Research injection/IRRELEVANT/refinement/cap tests remain in full suite. Keys are never included in LLM context or public artifacts; a synthetic source-key echo counterexample was fixed before final release. Search redirects cannot make an unreserved request. No source URL is fetched by this adapter. Hostname checks do not prove DNS/public resolution; semantic prompt injection can still influence an LLM in future live runs and is not eliminated by deterministic rules. No independent semantic judge, security framework or arbitrary execution tool added.


# Explicit main-agent second-pass review

No independent subagent/human review is claimed. Re-read transport/redirect branch, source privacy/shape/date semantics, Engine exception categories and every search-runner approval/source/ledger/output/count/stop path. Adversarial probes found two new-runner accounting/status issues and three manifestations of source-key echo. Actual failing XML/logs preserved before correction. Verify exact authorization denial before any ledger/provider; dry-run byte-identical existing ledger; source mismatch/dirty source; no reusing public authorization; genuine urllib redirect refusal; malformed/empty results; reserve-before-HTTP; optional second query condition; all actual failure classifications and disabled images. Targeted accepted XML proves controls after fixes. Full source frozen before final matrix; earlier922 successful checks preserved when unrelated key-echo proof justified final correction. No held-out-answer tuning.


# Remaining limitations and approval boundary

No Tavily connection, live search result, provider account/model access or real image generation demonstrated. TAVILY_API_KEY and GROQ_API_KEY absent at checked project configuration; other credentials not required. Local ledger cannot observe account-wide usage. No billing price/cost invented. Parsed ISO publication/update strings are metadata, not independently verified dates; unknown stays unknown. Frozen Research does not propagate adapter update metadata. Public URL syntax/host checks do not establish DNS/public resolution, credibility, source-page availability, factual truth or semantic entailment. Returned text remains prompt-injection risk for future LLM work; finite Phase4 grounding retains documented FP/FN. App direct execution lacks persistent experiment authorization layer; only exact controlled runner is proposed for this approval. No Phase5B or Phase6 executed. Final source identity is assigned after candidate commit; candidate-bound plan must match clean local/remote source and unchanged existing ledger before asking approval. Configuration presence is not access.

Deadlines are cooperative; transport uses45s socket timeout, not forced whole-request cancellation. Full JSON decoding precedes bounded result selection, so no hard upstream response-byte memory cap is claimed. No fetched source-page/DNS/public-resolution verification.


## Actual verification

- Full guarded regression: 925/925, +69 vs accepted856, no fail/errors/skips/deselections/removals.
- New targeted cases:69 passed. Baseline relevant existing suite112 passed; synthetic initial33 included31 failing cases/2 passing. No fabricated historical replay.
- Matrix:22/22; system144/144; outcomes/resource comparisons in matrix-summary.json.
- Comparable workflows:19/19; support1/revisions4, five-role SCRIPTED only.
- Original existing test files, historical prompts/datasets/output/locks and previous evidence unchanged. No new prompt version/public schema/dependency.
- Known credential statuses: Tavily ABSENT/Groq ABSENT; no probes or wholesale environment capture.
- Existing persistent ledger stays byte-identical. Dry-run opens no writable ledger and sends no request; actual tests use local temporary SQLite/stub transport.
- Existing environment reused; fresh installation stays B07.2. Exact-candidate Git clone/full suite/Mock and search-only dry-run remain required after commit.

## Approval proposal

Tavily-only: at most2 HTTP, at most4 results/request, zero LLM/image/repairs/transport retries. First public query: `coffee shop off peak promotions public case study`. Second: `site:epa.gov food service wasted food prevention guide`, only after a valid first response with zero usable sources, for distinct institutional-source verification. A valid first source stops immediately; no automatic full allowance use.

Reuse existing ledger `/home/minhnq/School/CS311/CS311_MultiAgent_Baseline_v0.1/cs311_baseline/artifacts/live-usage.sqlite3`, quota scope local-default. Preserve rows; no reset/new ledger to obtain headroom. Max1 request/minute,65s spacing, local2/day,180s per query,300s experiment, one consecutive failure stops. Retrieval metadata is not freshness truth; no source page fetch/LLM synthesis. Missing keys/source drift/ledger drift/dirty source block execution. Exact approved source/plan/budget IDs, command, output path, ledger fingerprint and success/stop criteria live in final external approval-materials-candidate.json after candidate binding; preliminary plan is not eligible for execution. Only environment TAVILY_API_KEY is read by the runner; no key in command/approval text.

## Acceptance snapshot

| Gate | Expected | Precommit status |
|---|---|---|
| G01 | Accepted Phase4 verified | PASS |
| G02 | Prior evidence/original workspace | PASS |
| G03 | External-tool architecture | PASS |
| G04 | Tavily offline adapter | PASS |
| G05 | Source provenance | PASS |
| G06 | Freshness uncertainty | PASS |
| G07 | Search failures | PASS |
| G08 | Research search/refinement bounds | PASS |
| G09 | External content trust boundary | PASS |
| G10 | Image provider matrix | PASS |
| G11 | Optional image fallback | PASS |
| G12 | Authorization/resource accounting | PASS |
| G13 | Credential readiness | PASS |
| G14 | Confirmed defects addressed | PASS |
| G15 | Documented second-pass review | PASS |
| G16 | Targeted regressions | PASS |
| G17 | Integrated scripted workflows | PASS |
| G18 | Full guarded regression | PASS |
| G19 | Full supported offline matrix | PASS |
| G20 | Historical assets/security | PASS |
| G21 | No unauthorized API/network | PASS |
| G22 | Exact Phase5B approval materials | BLOCKED |
| G23 | Documentation/evidence | PASS |
| G24 | Exact-candidate clean checkout | BLOCKED |


G22/G24 are necessarily postcommit-dependent. All applicable precommit checks must pass before the candidate; final24/24 must pass before accepted publication. Final evidence-manifest.json includes raw-byte SHA256/size/purpose and excludes its own hash. Previous evidence directories are immutable. Significant failed probes and successful-before-security-correction checks are retained with distinct names. All project API counts remain0.
