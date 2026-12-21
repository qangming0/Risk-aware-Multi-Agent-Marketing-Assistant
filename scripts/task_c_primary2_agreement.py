"""Inter-rater agreement for the Supervisor v2 human re-evaluation (round primary2).

Scope: the three primary criteria only (factual_grounding, decision_quality,
constraint_compliance) on the 18 response-only outputs. Two reviewer files are
joined by output_id. Before computing, the two rules agreed by the team are
applied to reviewer A (reviewer B had already scored these outputs this way):

* system-error outputs (no advice, only an error message) -> 0/0/0
* outputs where the AI asks the user back for missing data  -> 2/1/2

Pairs where either reviewer left the criterion null (N/A) are excluded per
criterion. Reports exact agreement, Cohen's kappa, quadratic-weighted kappa,
mean absolute difference, per-reviewer means, and a sensitivity analysis that
drops the rule-adjusted outputs. Standard library only.

Usage:
    python -X utf8 scripts/task_c_primary2_agreement.py A.jsonl B.jsonl \
        --output evaluation/task_c/supervisor-v2/results/primary2/agreement.json \
        [--scores-out evaluation/task_c/supervisor-v2/results/primary2/scores-anonymized.jsonl]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

CRITERIA = ("factual_grounding", "decision_quality", "constraint_compliance")
LEVELS = (0, 1, 2)
SYSTEM_ERROR = ("2fad7521f26a059f6189", "01f9bbb33083945b3347")
ASKS_BACK = ("bace30db937789d8df75", "2703263f9dfff491cbbf", "e9192c74d79204b25383")
RULES = {**{oid: (0, 0, 0) for oid in SYSTEM_ERROR}, **{oid: (2, 1, 2) for oid in ASKS_BACK}}


def load(path: Path) -> dict[str, dict]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row["output_id"]] = row
    return rows


def kappa(pairs: list[tuple[int, int]], weighted: bool) -> float | None:
    n = len(pairs)
    if not n:
        return None
    k = len(LEVELS)
    obs = [[0] * k for _ in range(k)]
    for a, b in pairs:
        obs[a][b] += 1
    rows = [sum(obs[i]) for i in range(k)]
    cols = [sum(obs[i][j] for i in range(k)) for j in range(k)]

    def w(i: int, j: int) -> float:
        return ((i - j) / (k - 1)) ** 2 if weighted else float(i != j)

    observed = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    expected = sum(w(i, j) * rows[i] * cols[j] for i in range(k) for j in range(k)) / n / n
    return None if expected == 0 else 1 - observed / expected


def summarize(pairs: list[tuple[str, int, int]]) -> dict:
    scores = [(a, b) for _, a, b in pairs]
    n = len(scores)
    out = {"pairs": n}
    if not n:
        return out
    exact = sum(a == b for a, b in scores)
    out.update(
        exact=exact,
        exact_rate=round(exact / n, 3),
        cohen_kappa=round(kappa(scores, False), 3),
        quadratic_weighted_kappa=round(kappa(scores, True), 3),
        mean_abs_diff=round(sum(abs(a - b) for a, b in scores) / n, 3),
        mean_a=round(sum(a for a, _ in scores) / n, 3),
        mean_b=round(sum(b for _, b in scores) / n, 3),
        a_higher=sum(a > b for a, b in scores),
        b_higher=sum(b > a for a, b in scores),
        disagreements=[{"output_id": oid, "a": a, "b": b} for oid, a, b in pairs if a != b],
    )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("reviewer_a", type=Path)
    parser.add_argument("reviewer_b", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scores-out", type=Path)
    args = parser.parse_args()

    a_rows, b_rows = load(args.reviewer_a), load(args.reviewer_b)
    common = sorted(set(a_rows) & set(b_rows))
    scores = {}
    for oid in common:
        a = [a_rows[oid]["ratings"].get(c) for c in CRITERIA]
        if oid in RULES:
            a = list(RULES[oid])
        b = [b_rows[oid]["ratings"].get(c) for c in CRITERIA]
        scores[oid] = (a, b)

    result = {
        "round": "primary2",
        "criteria": list(CRITERIA),
        "outputs_a": len(a_rows),
        "outputs_b": len(b_rows),
        "joined": len(common),
        "rules_applied_to_a": {"system_error_000": list(SYSTEM_ERROR), "asks_back_212": list(ASKS_BACK)},
        "null_policy": "pair excluded per criterion when either score is null",
        "full": {},
        "excluding_rule_adjusted": {},
    }
    pooled_full, pooled_sens = [], []
    for i, criterion in enumerate(CRITERIA):
        pairs = [(oid, a[i], b[i]) for oid, (a, b) in scores.items() if a[i] is not None and b[i] is not None]
        sens = [p for p in pairs if p[0] not in RULES]
        missing = [oid for oid, (a, b) in scores.items() if a[i] is None or b[i] is None]
        result["full"][criterion] = {**summarize(pairs), "excluded_null": missing}
        result["excluding_rule_adjusted"][criterion] = summarize(sens)
        pooled_full += pairs
        pooled_sens += sens
    result["full"]["pooled"] = {k: v for k, v in summarize(pooled_full).items() if k != "disagreements"}
    result["excluding_rule_adjusted"]["pooled"] = {
        k: v for k, v in summarize(pooled_sens).items() if k != "disagreements"
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.scores_out:
        lines = [
            json.dumps(
                {"output_id": oid, "rule_adjusted_a": oid in RULES,
                 "a": dict(zip(CRITERIA, a)), "b": dict(zip(CRITERIA, b))},
                ensure_ascii=False,
            )
            for oid, (a, b) in scores.items()
        ]
        args.scores_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for criterion in CRITERIA:
        f, s = result["full"][criterion], result["excluding_rule_adjusted"][criterion]
        print(f"{criterion}: n={f['pairs']} exact={f['exact']} kappa={f['cohen_kappa']} "
              f"wkappa={f['quadratic_weighted_kappa']} | without rules n={s['pairs']} kappa={s['cohen_kappa']}")


if __name__ == "__main__":
    main()
