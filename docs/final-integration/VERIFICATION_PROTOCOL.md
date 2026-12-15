# Mandatory quality protocol for later phases

1. Preflight: identify Git root, remote, branch/HEAD, worktrees, environment, tracked/staged/untracked state; hash unpublished work and preserve it.
2. Confirm scope and explicit prohibitions; record original deliverable/acceptance criteria and dependencies. Do not expand phase implicitly.
3. Pin baseline identity: source SHA, documentation checkpoint SHA separately, runtime/dataset/prompt/provider identities where relevant.
4. Run before-change verification: appropriate targeted checks, frozen-asset verification, full offline baseline when required; record actual counts and failures.
5. Establish root cause from real trace, input, structured diagnostic and resource accounting; distinguish environment/packaging/integrity/application/provider failures. Preserve unsuccessful evidence.
6. Make minimal authorized implementation changes; preserve contracts/prompts/frozen history unless the task explicitly authorizes changes. Never edit expectations solely to pass.
7. Run meaningful targeted regression tests for the diagnosed problem and unaffected valid-input controls.
8. Run the full supported regression suite under the existing offline guard; record collection/pass/fail/skip/deselection/error counts, duration, warnings and network attempts.
9. Verify protected assets and before/after raw-byte hashes; distinguish normalized-text identities from raw hashes. Never replace frozen hashes to bypass checks.
10. Collect timestamped evidence in a unique new directory, stdout/stderr, sanitized commands, cwd, exit code, duration, expected/actual outcome and PASS/FAIL/BLOCKED/N/A. Redact before persistence; do not log environment wholesale, credentials, private reasoning or private mappings.
11. Apply explicit acceptance gates: missing evidence is BLOCKED, failed checks are FAIL. Never call mock/scripted output live quality; retain negative/incomplete/invalidated results. If any mandatory gate fails, task remains incomplete.
12. Record known limitations and external dependencies separately from achieved acceptance; do not mark future tasks complete from unit-test results.
13. Produce a self-contained final task report, source identity, changes, tests, failures/retries, gate table, evidence index, safety accounting and next-step readiness. Seal SHA256/size/purpose evidence manifest and verify it, excluding its own recursive hash.
14. Create a safe local checkpoint only when authorized and gates pass: review complete staged diff, permit only task scope, scan secrets/large artifacts, record pre-commit source SHA and final commit SHA. Preserve user work; no push/merge/destructive Git operation without separate authorization.
15. No live LLM or external tool API without explicit authorization for that phase/run. Establish provider/model/quota, input privacy, resource caps and output destination before live use. Offline tests must report zero external attempts; loopback UI interactions must be labeled local.

Reproducibility claims must distinguish existing environment, independent clean checkout, fresh dependency installation, live experiment reproduction and academic PDF generation. One does not prove another. Re-run a failed command only after a justified setup change or verified transient condition; retain both attempts. Stop at the phase boundary.
