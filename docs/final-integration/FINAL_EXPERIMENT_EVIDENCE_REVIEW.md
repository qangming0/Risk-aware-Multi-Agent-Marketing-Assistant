# Final experiment evidence review

Observed source: runtime9061450, member C branch10b077f; final candidate source differs. No experiments rerun.

| Case | Configuration | Execution | Outcome | HTTP | Repairs | Tokens | HTTP seconds |
|---|---|---|---|---:|---:|---:|---:|
| SYS09 | single | completed | PARTIAL | 4 | 0 | 8438 | 23.057 |
| SYS09 | static | incomplete | PARTIAL | 3 | 1 | 8601 | 18.471 |
| SYS09 | agentic | incomplete | PARTIAL | 4 | 2 | 10293 | 36.304 |
| SYS02 | single | completed | PARTIAL | 3 | 0 | 4772 | 14.559 |
| SYS02 | static | completed | COMPLETE | 3 | 0 | 8407 | 8.598 |
| SYS02 | agentic | incomplete | PARTIAL | 4 | 1 | 12784 | 9.372 |
| SYS05 | single | completed | PARTIAL | 5 | 2 | 9702 | 12.091 |
| SYS05 | static | incomplete | PARTIAL | 2 | 1 | 3246 | 3.804 |
| SYS05 | agentic | completed | WAITING | 2 | 1 | 3298 | 7.408 |
| SYS07 | single | completed | PARTIAL | 4 | 1 | 8187 | 16.083 |
| SYS07 | static | completed | WAITING | 2 | 1 | 3230 | 4.040 |
| SYS07 | agentic | completed | WAITING | 2 | 1 | 3174 | 3.561 |
| SYS11 | single | completed | PARTIAL | 4 | 0 | 7127 | 10.897 |
| SYS11 | static | completed | COMPLETE | 4 | 1 | 12465 | 11.179 |
| SYS11 | agentic | incomplete | PARTIAL | 6 | 2 | 26064 | 23.661 |
| SYS16 | single | completed | PARTIAL | 4 | 0 | 7134 | 25.000 |
| SYS16 | static | incomplete | PARTIAL | 2 | 1 | 3113 | 6.926 |
| SYS16 | agentic | incomplete | PARTIAL | 2 | 1 | 3129 | 7.669 |

Totals:18runs/sixcases/threeconfigurations;11execution-completed;2COMPLETE,13PARTIAL,3WAITING;60HTTP,16repairs,143164reportedtokens;242.68145HTTPseconds. All60requests have reported total-token usage. HTTP durations agree with request-level aggregates within CSV rounding. No monetary invoice or input/output split is inferred.

Twenty-three invalid responses carry16semantic_validation,3contextual_validation,2schema_validation,2adapter_validation labels. These are observed validator labels, not confirmed underlying causes. No aggregate transport/resource-stop/software-failure category is recorded; absence from these records is not a claim such errors cannot occur. WAITING legitimacy requires raw question/context review.

Matched denominator is six scenarios for every architecture,one attempt each. Execution-completed is distinct from COMPLETE answer: Single6/6execution-completed but0/6COMPLETEanswers;Static3/6and2/6;Agentic2/6and0/6. Fixed order/shared case caps,small exposed dataset and local evidence prevent causal/superiority claims. Human means use only per-dimension common cases,not all18outputs automatically.

Evidence classes remain separate: historical baseline fixtures; historical Phase5/6/Groq/Gemini pilots; Option B offline967+4/40targeted; C supervisor live9061450; actual anonymized human summary; final971+4/22jobs verification7d4d2b3; new real-browser Mock evidence at b0c7ddb.

Archives: NOT_AVAILABLE. Appropriate project artifact roots were searched; no replacement archive was fabricated. See evidence-final/ARCHIVE_TRANSFER_MANIFEST.json for transfer requirements and known original unit hashes. Historical Gemini blank/template reviewer files are not new Supervisor evaluations.

Primary sources: evaluation/task_c/supervisor-v2/results/{comparison.csv,metrics.json,human-summary.json}, candidate.json, exported cham-trac-nghiem.html, and prior master-finalization evidence. Raw error body,private reasoning,original execution archive: NOT_AVAILABLE.

The new per-case-comparison.csv is an LF-normalized derivative for review; committed original comparison.csv remains byte-for-byte unchanged.
