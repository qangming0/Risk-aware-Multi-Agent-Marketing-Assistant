"""Summarize finished blocks, retaining failed and unstarted comparisons."""
import argparse
import csv
import json
from pathlib import Path

from task_c_fixed import ROOT, DATA, CONFIGS, digest
from task_c_pilot_summary import summarize


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def collect(data=DATA):
    dataset_dir = DATA if data.name in ('gemini-v1', 'supervisor-v2') else data
    rows = []
    blocks = {}
    if data.name == 'supervisor-v2':
        blocks_plan = read(data / 'candidate.json')['blocks']
        locks = {case: item['identity_sha256'] for case, item in blocks_plan.items()}
    else:
        locks = read(data / 'lock.json')
    for case, expected in locks.items():
        folder = ROOT / 'artifacts' / (data.name + '-' + case)
        units = {}
        if folder.exists():
            manifest = read(folder / 'experiment.json')
            identity = manifest['identity']
            if digest(identity) != manifest['identity_sha256']:
                raise ValueError(f'{case}: manifest mismatch')
            identity['dataset_path'] = (dataset_dir / 'cases.vi.json').relative_to(ROOT).as_posix()
            if digest(identity) != expected:
                raise ValueError(f'{case}: inputs differ from {data.name}')
            summary = read(max(folder.glob('summary-*.json')))
            block = summarize(folder)
            if block['requests'] != summary['local_usage_rows']:
                raise ValueError(f'{case}: incomplete usage export')
            block['scope'] = ('Excluded: corrupted Vietnamese evidence' if data.name == 'fixed-v1'
                              else f'{data.name} live comparison with simulated local evidence')
            block['stop_reason'] = summary['stop_reason']
            blocks[case] = block
            for attempt in block['attempts']:
                if attempt['case'] != case or attempt['configuration'] not in CONFIGS:
                    raise ValueError('Unexpected comparison unit')
                units.setdefault(attempt['configuration'], []).append(attempt)
        for config in CONFIGS:
            attempts = units.get(config, [])
            latest = attempts[-1] if attempts else {}
            calls = [r for a in attempts for r in a['requests']]
            observed = [r['total_tokens'] for r in calls if r['total_tokens'] is not None]
            latency = [r['latency_ms'] for r in calls if r['latency_ms'] is not None]
            rows.append(dict(case=case, configuration=config,
                             execution=latest.get('status', 'not_started'),
                             outcome=latest.get('outcome'), attempts=len(attempts),
                             requests=len(calls), repairs=sum(r['repair'] for r in calls),
                             usage_observed=len(observed),
                             tokens=sum(observed) if observed else None,
                             http_ms=round(sum(latency), 2) if latency and len(latency)==len(calls) else None,
                             semantic_quality=None))
    return rows, blocks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--version', choices=['fixed-v1', 'fixed-v2', 'gemini-v1', 'supervisor-v2'], default=DATA.name)
    args = parser.parse_args()
    output = args.output
    rows, blocks = collect(DATA.with_name(args.version))
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'comparison.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output / 'metrics.json').write_text(json.dumps(blocks, indent=2) + '\n', encoding='utf-8')
