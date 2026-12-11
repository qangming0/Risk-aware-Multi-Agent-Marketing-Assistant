# Research Agent offline evaluation

This suite isolates Research from Coordinator inference. Sixteen authored Vietnamese scenarios
cover the requested categories in order (R01–R16). R01–R12 are development, R13–R16 held-out.
The author knows all cases: this is a development holdout, not an independent blind benchmark.
Do not tune prompts from held-out runs. Freeze the next prompt before future live held-out evaluation.

`fixtures.py` deliberately scripts valid and invalid output, search failures, two synthesis stages,
and untrusted content. It does not infer intent or assess evidence. The same Research execution,
Pydantic contracts, tool adapter, reference checks and trace events used by live mode run here.
Fixtures and expected rubrics are not injected into system prompts. All sources are synthetic.
A fixture pass demonstrates software behavior, **not evidence of LLM intelligence**.
The unsupported-statistic case rejects a deliberately uncited EXTERNAL claim. A real-looking but
semantically unsupported claim citing an existing ID needs human review; reference checks do not
prove entailment. The injection fixture checks system-controlled tool boundaries, not live model resistance.

Run from the repository root (choose fresh output directories on reruns):

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m evaluation.research --split dev --output evaluation/results/research-v050-dev-01
.venv/bin/python -m evaluation.research --split held_out --output evaluation/results/research-v050-heldout-01
.venv/bin/python cli.py 'Nghiên cứu thị trường và lập kế hoạch marketing ngân sách 5 triệu' --json
```

No runner option selects a live provider. No credentials are needed. Existing report directories
fail before evaluation starts. Results contain validated output, selected evidence, actual events,
local computation latency and explicit null model token usage.

| Metric | Measurement and limits |
|---|---|
| Information need coverage | Structural ratio of need IDs referenced by findings; human review must assess actual coverage and whether the plan has the right needs. |
| Search decision | Matches authored fixture search expectation; relevance/necessity on real tasks needs human semantic judgment. |
| Evidence relevance | Per-source qualitative model assessment; correctness requires human review. Metric stays null offline. |
| Reference validity | Every cited ID must be selected for synthesis, not merely exist elsewhere in state. Does not establish support. |
| Unsupported claim rate | Human count of materially unsupported claims / material claims; null offline. Structural uncited/unknown references are rejected separately. |
| Missing-information handling | Review gaps, supplied facts and whether questions repeat known answers; null offline. |
| Budget compliance | Actual search attempts and structured calls within caps; HTTP repair counting additionally covered by stub tests. |
| Structured validity | Whether a ResearchReport passes schema and semantic contracts. Invalid scripts are expected in adversarial cases. |
| Stopping behavior | Deterministic bounds and trace checks; deciding whether another search is worthwhile requires human review. |
| Handoff completeness | Structural handoff presence plus human review of findings, assumptions, constraints, gaps and permission to proceed. |
| Tokens / latency | Future live: sum safe provider `call_records` usage including repairs and request/pacing latency. Missing usage remains null. Offline latency is local fixture execution only. |

Future live evaluation should explicitly choose a provider and conservative case/request limits,
retain existing pacing/diagnostics, send only scenario input (never expected rubrics), collect the
same validated outputs plus safe request telemetry, and independently review each rubric with a
0 (fails), 1 (partial), 2 (satisfactory) rating. Review support claim-by-claim, locality, dates,
conflicts, privacy, appropriate stopping and conditional handoff. No live inference was run here.
