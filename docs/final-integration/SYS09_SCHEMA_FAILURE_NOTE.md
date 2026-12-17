# SYS09 schema failure — what is known, what changed, what is still open

Status date: 17/12/2026. Mode of all new checks: **OFFLINE_MOCK / stub transport**. No live API call was made for this note.

## 1. Observed historical failure (unchanged evidence)

Phase 6C continuation p03, case SYS09 (`Lập kế hoạch marketing ngân sách 5 triệu`, budget 5,000,000 VND), execution source `e26d278`. The detailed read-only extraction is kept locally at `artifacts/final-integration/SYS09_ROOT_CAUSE_EVIDENCE.md` (project root, not in Git or the ZIP). The key facts, copied from it:

| Step | Observed |
|---|---|
| Initial Coordinator call (legacy `Analysis` schema, strict mode) | HTTP 200, JSON parsed, then rejected by local semantic validation: `budget_review_order` on `boxes` ("cost and risk review must follow strategy") |
| Repair call (same schema) | **HTTP 400**, provider code `json_validate_failed`, `schema_failure_kind=constrained_generation_failure`, keyword `additionalProperties` mentioned |
| Local outcome | `PARTIAL`, no specialist ran. Text shown: “Không thể phân tích yêu cầu hợp lệ. Hãy thử diễn đạt lại hoặc kiểm tra cấu hình API.” Trace detail: `ProviderError` only |
| Usage | 2 physical attempts, 1 repair, 5,117 reported tokens, 46,077 conservative charge |

Not available and not reconstructed as fact: the full HTTP 400 body, the rejected repair JSON, the exact failing schema path, and both finish reasons. The outbound wire request was never persisted.

## 2. Problem fixed in commit `4e9be3b`

The old message told the user to check the API configuration, but the key and model were working: the initial call succeeded. The real failure was that the model could not produce schema-conforming output on the repair. The message was misleading.

`marketing_team/engine.py` now maps the Coordinator-analysis failure to a category, using only controlled fields (exception type, provider category, sanitized `schema_failure_kind`):

| Category | User message (summary) |
|---|---|
| schema + `constrained_generation_failure` | Model could not produce the required structure; no plan was made; retry or rephrase |
| authentication / unsupported model | Check API key and model name |
| quota / rate limit | Limit reached; retry after reset |
| structured output / local validation | Could not form a valid plan; rephrase or state one goal or budget |
| other | Could not analyse now; retry later |

The outcome stays `PARTIAL`. The `ANALYSIS_FAILED` trace detail now records the category, for example `ProviderError; category=schema; schema_failure_kind=constrained_generation_failure`. Raw provider bodies and exception text are never copied.

**Unchanged:** retries, repair count, caps, schemas, prompts, validators and routing. The fix changes only how an existing failure is reported. It does not make SYS09 succeed.

## 3. Regression evidence (offline)

- `tests/test_sys09_schema_failure_regression.py`: replays the sanitized SYS09 shape (initial 200 → repair HTTP 400 `json_validate_failed`, `additionalProperties`) through the real `GroqProvider` with a stub `urlopen`. It asserts exactly 2 requests, strict schema on both, the same diagnostic fields, `PARTIAL`, no "cấu hình API" text, the category in the trace, no specialist call, and no leak of the fake provider body.
- `tests/test_analysis_failure_messages.py`: covers each category mapping.
- Phase 1 gate (Python 3.14.7): targeted 75 passed; full suite **1014 passed + 4 subtests**; matrix **22/22 jobs**; 0 external network attempts. Record: [finalization verification](evidence-final/current-source-verification.json).

Important difference: the replay uses the current Supervisor-v2 interface (`CoordinatorDecisionV2`). The historical failure used the legacy `Analysis` schema. The replay shows that this failure *shape* is now handled honestly. It does not show that the current schema avoids, or still triggers, the provider error.

## 4. Still open

- Root cause of the HTTP 400 is **unknown**. The `additionalProperties` mention suggests strict-schema generation trouble, but without the body or the rejected JSON it is not proven.
- The initial semantic rejection (`budget_review_order`) belongs to the legacy Analysis path. Supervisor-v2 no longer asks the model for box dependencies, but this has **not** been verified live on SYS09.
- No live rerun of SYS09 was made. Whether the current source completes SYS09 with a real model is `LIVE_VERIFICATION_PENDING` (B01). Running it needs separate approval under [FINAL_LIVE_VALIDATION_PROPOSAL.md](FINAL_LIVE_VALIDATION_PROPOSAL.md).
- Historical results (SYS09 `PARTIAL`, its tokens and repair counts) remain as recorded. They are not rewritten by this fix.
