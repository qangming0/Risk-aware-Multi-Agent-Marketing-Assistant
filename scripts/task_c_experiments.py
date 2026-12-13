"""Reproducible offline C04 matrix; never constructs a live provider."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(destination):
    destination.mkdir(parents=True, exist_ok=False)
    dataset = ROOT / 'evaluation/system/cases.vi.json'
    cases = json.loads(dataset.read_text(encoding='utf-8'))
    assets = [dataset, ROOT / 'docs/report/EXPERIMENT_PROTOCOL.md',
              ROOT / 'docs/report/HUMAN_EVALUATION.md',
              *sorted((ROOT / 'marketing_team').glob('*.py')),
              *sorted((ROOT / 'marketing_team/prompts').glob('*.txt')),
              *sorted((ROOT / 'evaluation/system').glob('*.py')),
              *sorted((ROOT / 'evaluation/live').glob('*.py'))]
    lock = {'baseline': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'live_status': 'NOT_RUN_MISSING_CREDENTIALS', 'human_status': 'NOT_EVALUATED',
            'live_cases': [c['id'] for c in cases if c['id'] not in ('SYS12', 'SYS14')],
            'planned_live_units': 42,
            'assets_sha256': {p.relative_to(ROOT).as_posix(): digest(p) for p in assets}}
    (destination / 'protocol-lock.json').write_text(json.dumps(lock, indent=2) + '\n', encoding='utf-8')
    with (destination / 'case-catalog.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['case_id', 'split', 'user_input', 'live_semantic_included', 'exclusion'])
        for c in cases:
            writer.writerow([c['id'], c['split'], c['user_input'], c['id'] in lock['live_cases'],
                             {'SYS12': 'scripted fault', 'SYS14': 'zero-resource stress'}.get(c['id'], '')])


def summarize(run_root):
    rows = []
    for path in sorted(run_root.glob('*/metrics.json')):
        metrics = json.loads(path.read_text(encoding='utf-8'))
        identity = json.loads(path.with_name('run_config.json').read_text(encoding='utf-8'))
        cases = [json.loads(s) for s in path.with_name('cases.jsonl').read_text(encoding='utf-8').splitlines()]
        telemetry = [c['telemetry'] for c in cases]
        rows.append({'run': path.parent.name, 'provider': identity['provider'], 'cases': metrics['cases'],
                     'fixture_passed': metrics['fixture_expectations_passed'], **metrics['outcomes'],
                     'logical_calls': sum(t['logical_llm_invocations'] for t in telemetry),
                     'delegations': sum(t['delegations'] for t in telemetry),
                     'support': sum(t['support_reroutes'] for t in telemetry),
                     'revisions': sum(t['revisions'] for t in telemetry),
                     'median_mock_ms': round(statistics.median(t['duration_ms'] for t in telemetry), 3),
                     'real_api_calls': metrics['real_api_calls'], 'semantic_quality': None})
    if not rows:
        raise ValueError('No results to summarize')
    with (run_root / 'summary.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (run_root / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New directory; refuses overwrite')
    args = parser.parse_args()
    output = args.output.resolve()
    prepare(output)
    jobs = [(f'{protocol}-{config}', config, protocol, None)
            for protocol in ('matched', 'natural') for config in ('single', 'static', 'agentic')]
    jobs += [(f'ablation-{name}', 'agentic', 'matched', name)
             for name in ('dynamic_support', 'cross_agent_feedback', 'research_refinement')]
    executions = []
    for name, config, protocol, ablation in jobs:
        command = [sys.executable, '-X', 'utf8', str(ROOT / 'scripts/offline_validate.py'),
                   'module', 'evaluation.system', '--configuration', config, '--protocol', protocol,
                   '--split', 'all', '--output', str(output / name)]
        if ablation:
            command += ['--ablation', ablation]
        result = subprocess.run(command, cwd=ROOT, env={**os.environ, 'PYTHONUTF8': '1'},
                                capture_output=True, text=True, encoding='utf-8')
        (output / f'{name}.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        guards = []
        for line in result.stdout.splitlines():
            try:
                item = json.loads(line)
            except ValueError:
                continue
            if isinstance(item, dict) and item.get('offline_guard'):
                guards.append(item)
        executions.append({'job': name, 'exit_code': result.returncode, 'guards': guards})
        print(f'{name}: exit {result.returncode}', flush=True)
    (output / 'execution.json').write_text(json.dumps(executions, indent=2) + '\n', encoding='utf-8')
    summarize(output)
    return int(any(j['exit_code'] or not j['guards'] for j in executions))


if __name__ == '__main__':
    raise SystemExit(main())
