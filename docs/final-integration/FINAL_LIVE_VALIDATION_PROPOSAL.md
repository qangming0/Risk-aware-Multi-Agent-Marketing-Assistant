# Final live validation proposal — NOT AUTHORIZED / NOT EXECUTED

> **Cập nhật 23/12/2026: đề xuất này đã được thay thế** bởi các quan sát live ngày 23/12 trên bản demo CaféCrew, xem [evidence-final/live-cafecrew-20261223/](evidence-final/live-cafecrew-20261223/README.md). Trên bản đã chốt (`19d5275`, Groq `openai/gpt-oss-120b` + Tavily): 3/3 lượt đầy đủ có đủ năm agent, cả ba PARTIAL, ba lượt tốn 6.457,5 đ theo giá niêm yết. Biến thể `64aed4d`: 2/3 lượt đủ năm agent, đã hoàn tác. Đề xuất bên dưới (LC01–LC04, runtime `d67f905`) không được chạy và chỉ còn giá trị lịch sử.

> **Cập nhật 18/12/2026 — pin bên dưới đã cũ.** Proposal này ghim runtime `d67f905`. Sau đó runtime đã đổi ở `7486671` (cập nhật ngân sách marketing nhiều lượt) và `4e9be3b` (thông báo lỗi Coordinator trung thực, regression SYS09). Live **chưa chạy lại** trên runtime hiện hành; budget và giới hạn bên dưới được tính cho `d67f905`. Muốn thực thi phải ghim lại source hiện hành (`4e9be3b` hoặc mới hơn), kiểm lại budget và xin phê duyệt riêng. Nội dung bên dưới giữ nguyên.

Exact proposed execution source: `d67f90514097a0fd1c25430be13339601ccc1a30`. This is the immutable local consolidation runtime checkpoint;the final documentation/package commit may be newer but must have identical runtime/prompt/evaluation objects. Execute only this pinned checkpoint in a clean isolated checkout after separate explicit approval. No remaining Phase6C authorization is reused.

Provider:Groq;model:`openai/gpt-oss-120b`;interface:`supervisor-v2`;temperature0.0;seedNone;completion4096. Groq preset:`shared-best-effort` for the established specialist boundary;Coordinator strict schema,all local structural/semantic/context validators retained. No transport retries,fallback,external search or image generation.

| Scenario | Logical max | HTTP max | Repair max | Reserved tokens | Estimated upper token USD |
|---|---:|---:|---:|---:|---:|
|LC01|3|4|1|147456|0.08192000|
|LC02|5|7|2|258048|0.14336000|
|LC03|8|10|2|368640|0.20480000|
|LC04|3|4|1|147456|0.08192000|
|GLOBAL|19|25|6|921600|0.51200000|

Every HTTP reserves32768input+4096output tokens. Planning ratesUSD0.50input/1.00output per1M,above the inspected officialUSD0.33/0.71 rates;observed-rate maximum would beUSD0.34304000. Estimated token charge excludes fees/taxes and does not authorize spending. Prices can change;do not execute if actualrates exceed planningrates without a revised approval. [Official Groq model card](https://console.groq.com/docs/model/openai/gpt-oss-120b).

Exact inputs are in live-validation/cases.json;no expected labels or fixture selectors are sent to the model. LC04 history is explicitly authored user-provided hypothetical context,not fabricated measured model output. It checks fixed-history cap binding,not an actual prior live State/review session;that narrower distinction must remain in acceptance. LC03 reuses four real Tavily source leads from Phase5B with600character truncation,originalhashes andUNKNOWNfreshness/credibility. It establishes consumption only,not fresh search or source quality.

Scientific purposes/expected observations:LC01 simple semantic role selection and Creative placeholders;LC02 Strategy-owned allocation and independent bound review,revision/re-review only if naturally requested and within caps;LC03 Research report/evidence IDs consumed by actual Strategy/Creative products while retaining unknowns;LC04 currentzero cap overriding user-supplied older5M and no stale approval claim. LLM decides selected work;no forcedCOMPLETE,role participation,support,revision or favorable rerun. HonestPARTIAL/WAITING/BLOCKED is retained.

Sequence LC01→LC02→LC03→LC04 once. Each case has its own sealed budget/no borrowing;global25HTTP/19logical/6repair ceiling is the sum,not additional capacity. A budget reservation with missing usage is not reclaimed. Stop all remaining cases on technical failure after the one-per-logical bounded repair,identity mismatch,unsupportedmodel/schema/auth/quota/transportfailure,cap/deadline exhaustion or unaccountedusage. A legitimatesemanticPARTIAL/WAITING can be recorded without rerun;continue only if no technical/resource stop occurred.

Preserve source/prompt/schema/adapter/dataset/budget identity,raw sanitized public outputs,invalidinitialresponses,repairfeedback,HTTPdiagnostics/finishreason/usage,eventhandoff/reviewIDs,financial totals,uncertainties andpersistentledger records. No private reasoning,API key or Authorization headers. Credentials and confirmed DefaultProject/quota scope may be reused;verify unchanged identities,available ledger/quota/spending headroom at execution,without an inference probe.

No live call is scientifically necessary merely to submit a conservative report. This small acceptance proposal targets final-source reliability gaps,not a rerun of all18Cexperiments or a search for better outcomes. C source9061450 and ratings remain historical. Separate human approval is mandatory;no authorizationID has been activated.

Preparation example (OFFLINE ONLY;no provider constructed):
```bash
python scripts/offline_validate.py module evaluation.live --suite system --provider groq --model openai/gpt-oss-120b --interface-version supervisor-v2 --groq-compatibility shared-best-effort --temperature 0 --configuration agentic --protocol matched --dataset docs/final-integration/live-validation/cases.json --case LC01 --limit 1 --budget docs/final-integration/live-validation/LC01-budget.json --dry-run --output /tmp/cs311-lc01-plan-new
```

Future execution is NOT instructed here. After exact approval,an operator must use the existing evaluation.live CLI at the pinned source,load existing credentials securely without printing them,use the existing persistent ledger/quota scope and exact case budget SHA,add a newly approved distinct authorizationID and --authorize-live,and gate between cases. Do not invent a new executor or bypass source checks. Dataset/budget files may be copied from the final published docs into the clean pinned runtime checkout;their exact hashes must match this proposal.

Preparation/source identity and per-case budget hashes:live-validation/pricing-and-scope.json. Inputs and maxima are concrete;no account billing or model compatibility PASS is claimed.
