# Live CaféCrew observations, 23/12/2026

**Observation, not benchmark; not part of Chapter 6.** These are a few runs of one scenario on the real Groq API. They are kept so that the defense can show a recording of a real run and so that the reliability claim can be checked. They do not change any experimental number in the report.

## What was run

- Date: 23/12/2026.
- Provider/model: Groq `openai/gpt-oss-120b` for text; Tavily basic search for Research; no image generation.
- Scenario: a coffee shop in Thủ Đức near the universities, salted coffee, more customers 14h–17h over 2 weeks, marketing budget at most 5.000.000 đồng, unit cost 12.000 đ, price 35.000 đ, about 40 afternoon customers, capacity 90.
- Run 6: code `19d5275` on feature/ui-redesign. This is the frozen demo tree: the demo runtime `303e64a` is the revert of `64aed4d`, and `git diff 19d5275 303e64a` is empty.
- Run 7: code `64aed4d` (final content patch). It was **reverted** by `303e64a` because only 2 of 3 full runs reached all five agents.
- The demo version differs from the runtimes measured in Chapter 6 (C experiment on `9061450`, finalization gate on `4e9be3b`).

## Results (from the two reports, list prices)

| | Run 6 (`19d5275`, frozen tree) | Run 7 (`64aed4d`, reverted) |
|---|---|---|
| Full runs reaching all five agents | 3/3 | 2/3 (run 2: Creative rejected by the validator twice, `claim_span` then `user_fact_provenance`) |
| Outcome of every full run | PARTIAL | PARTIAL |
| Reason for PARTIAL | research only partly complete; in run 2 also Risk & Cost and the caption | research partly complete; Risk REVISION_REQUIRED after one revision (runs 2, 3); run 1 cost check UNKNOWN; run 2 no caption |
| Asked the user once (WAITING) before going on | runs 1 and 2 | none |
| Risk verdicts | ACCEPTABLE_WITH_CONDITIONS / INSUFFICIENT_INFORMATION / ACCEPTABLE_WITH_CONDITIONS | ACCEPTABLE_WITH_CONDITIONS / REVISION_REQUIRED / REVISION_REQUIRED |
| Cost of the three full runs | 6.457,5 đ (text 3.336 đ + 15 searches × 208 đ) | about 5.100 đ (text 3.230 đ + 9 searches × 208 đ) |
| Session ledger | 8.381,2 đ / cap 10.000 đ | 5.633 đ / cap 10.000 đ |
| Seconds per full run | 33,5–63,8 (including the extra conversation turn) | 46,2 / 46,8 / 54,2 |

Tavily searches are 0 đ while within the 1.000 free credits per month; the figures above count them at 208 đ each.

## Reliability line (verified against both reports)

> Quan sát nhỏ trên một kịch bản (Groq, 23/12/2026): trên bản demo đã chốt, 3/3 lượt chạy đủ cả năm agent nhưng cả ba đều kết thúc PARTIAL, chủ yếu vì phần nghiên cứu chỉ hoàn thành một phần, và hai trong ba lượt phải hỏi lại người dùng một lần trước khi đi tiếp; một biến thể sửa sau đó chỉ đạt 2/3 lượt đủ năm agent (Creative bị bộ kiểm tra từ chối hai lần trong một lượt) nên đã được hoàn tác. Đây không phải kết quả thực nghiệm và không được so sánh với Chương 6.

## Backup trace for the defense

`best-live-trace-run6-run3.json` is run 6, full run 3, conversation turn 1. Present it only as **"bản ghi một lượt chạy thật, kết quả PARTIAL"**, never as a live run. Caveats that must be stated whenever it is shown:

- It is a recording of a real Groq run; the outcome is **PARTIAL**.
- The discount covers **40 cups/day**, as many as today's customers, so most of it goes to existing customers.
- It uses an unrealistic threshold of **0.5 customers per click** (a 50% conversion rate).

It reached all five agents in one conversation turn (33,5 s, 691 đ text), Risk & Cost verdict ACCEPTABLE_WITH_CONDITIONS.

## Files

| File | Source | sha256 (copy = original) |
|---|---|---|
| `best-live-trace-run6-run3.json` | `artifacts/live-3runs-20261223T155714+0700/run-3/trace-turn-1.json` | `1c8c620c9a4fd4f115deae0edfaa39af4a7c17c4a059d2b259971d471cb22902` |
| `REPORT-run6-19d5275.md` | `artifacts/live-3runs-20261223T155714+0700/REPORT.md` | `86882ba2cdcd98b13cc860b07d70f76066629f22d597731225c058029c1b0887` |
| run 7 report (not copied) | `artifacts/live-3runs-20261223T162113+0700/REPORT.md` | `ac9e72a8ced283963bc157b9976cff0b691892a2874c7adf9d36357d5a5dea50` |

The run 7 report was **not copied** into the repository: its key-scan paragraph names the search patterns literally, which trips the plain-string secret check (it contains no key). It is kept with both whole run folders in the out-of-repo backup `~/CS311-demo-backup/` (Windows `%USERPROFILE%\CS311-demo-backup\`), together with the run 6 traces and results.

Secret scan before copying: the regex of `scripts/package_final_submission.py` plus the strings `api_key`, `Authorization`, `Bearer`, `gsk_`, `tvly-`: 0 hits in both copied files.
