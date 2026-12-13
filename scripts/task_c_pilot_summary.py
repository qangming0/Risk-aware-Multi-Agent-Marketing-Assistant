"""Export selected pilot metrics across all attempts, excluding prompts and raw responses."""
import argparse
import hashlib
import json
from pathlib import Path


def summarize(folder):
    manifest = json.loads((folder / "experiment.json").read_text(encoding="utf-8"))
    identity = manifest["identity"]
    usage = max(folder.glob("usage-final-*.jsonl"))
    rows = [json.loads(line) for line in usage.read_text(encoding="utf-8").splitlines()]
    if any(row["experiment"] != manifest["experiment_id"] for row in rows):
        raise ValueError("Usage export belongs to another experiment")
    attempts = []
    covered = []
    for path in sorted((folder / "units").glob("*.attempt-*.json")):
        unit = json.loads(path.read_text(encoding="utf-8"))
        records = [r for r in rows if r["id"] in unit["request_ids"]]
        covered.extend(r["id"] for r in records)
        result = unit["result"] or {}
        attempts.append({
            "case": unit["case_id"], "configuration": unit["configuration"],
            "attempt": int(path.stem.split("-")[-1]), "status": unit["status"],
            "outcome": (result.get("answer") or {}).get("outcome"),
            "events": [[e["kind"], e["agent"]] for e in result.get("events", [])],
            "artifact_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "requests": [{k: r[k] for k in ("agent", "repair", "status", "category",
                         "total_tokens", "latency_ms", "timestamp_utc")} for r in records],
        })
    if sorted(covered) != sorted(r["id"] for r in rows):
        raise ValueError("Attempt records do not cover the final usage export exactly once")
    tokens = [r["total_tokens"] for r in rows if r["total_tokens"] is not None]
    return {
        "scope": "Development pilot only, excluded from matched comparison",
        "git_head": manifest["git_head"], "identity_sha256": manifest["identity_sha256"],
        "dataset_sha256": identity["dataset_sha256"], "budget": identity["budget"],
        "model": identity["settings"]["model"], "provider": manifest["provider_mode"],
        "requests": len(rows), "requests_with_usage": len(tokens),
        "observed_tokens": sum(tokens) if tokens else None, "semantic_quality": None,
        "attempts": sorted(attempts, key=lambda a: (a["case"], a["attempt"])),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = summarize(args.folder)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
