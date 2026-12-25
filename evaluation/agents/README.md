# Specialist offline evaluation — revision 1

`strategy.vi.json`, `risk_cost.vi.json`, `creative.vi.json` each contain 12 development and 4 held-out
authored scenarios. They exercise production Engine execution, typed contracts, deterministic
validators, reference/proposal integrity, feedback, refinement and bounded failures. These are
nonblind, author-aware software fixtures, not independent model-quality benchmarks.

`AgentFixtureProvider` provisions scripted responses from fixture type outside the prompt boundary.
The production prompt receives task/context/upstream results/feedback only, never scenario IDs,
expected answers, split or rubric. Unanticipated programming exceptions propagate; only expected
provider/contract failures are classified REJECTED. One new validation fixture initially used
`Cost(item='Unknown')`, correctly rejected by the existing meaningful-item contract; the fixture
was corrected to an actual unquoted fee label, preserving all assertions and original tests.

```bash
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent strategy --split dev --output /tmp/strategy-dev-new
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent strategy --split held_out --output /tmp/strategy-heldout-new
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent risk_cost --split all --output /tmp/review-new
.venv/bin/python scripts/offline_validate.py module evaluation.agents --agent creative --split all --output /tmp/creative-new
```

Outputs preserve structured results, events, telemetry, exceptions by type, source/dataset/prompt
hashes and null semantic scores. Existing directories are refused. No provider selection or live
execution exists in this runner. Scripted token/physical-request telemetry is null; HTTP stub tests
separately verify live adapter repair/request accounting. Mock images are local Pillow placeholders.

Review Strategy selections/trade-offs and support necessity; review financial/risk coverage and
whether proposed revisions actually resolve issues; review Creative alignment, factual claims,
placeholders and usefulness. Use 0=fails, 1=partial, 2=satisfactory with reviewer/notes, never infer
ratings from fixture pass counts. Missing semantic review stays NOT_EVALUATED. Material natural-
language constraints and semantic evidence entailment require future real outputs and human review.
New asset identities are pinned in `tests/fixtures/integrity/offline-manifest.json`; future changes
require a new deliberate revision. Original Coordinator and Research assets stay frozen separately.
