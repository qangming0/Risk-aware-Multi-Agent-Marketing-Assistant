"""Offline-only candidate protocol for Task C. Never launches an experiment."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.live.cases import load
from evaluation.live.models import ExperimentBudget, RunSettings
from evaluation.live.runner import plan
from evaluation.live.security import digest, source_identity

DATA = ROOT / 'evaluation/task_c'
PROPOSAL = DATA / 'supervisor-v2/candidate.json'


def candidate():
    dataset, cases = load('system', DATA / 'fixed-v2/cases.vi.json')
    budget = ExperimentBudget.model_validate_json((DATA / 'gemini-v1/budget.json').read_bytes())
    settings = RunSettings(
        suite='system', provider='gemini', model='gemini-3.1-flash-lite',
        interface_version='supervisor-v2', protocol='matched',
        configurations=['single', 'static', 'agentic'],
        per_case_requests=8, per_case_logical_calls=6,
    )
    if [c.id for c in cases] != ['SYS09', 'SYS02', 'SYS05', 'SYS07', 'SYS11', 'SYS16']:
        raise ValueError('Unexpected case selection or order')
    blocks = {}
    for case in cases:
        preview = plan([case], settings, budget, dataset)
        if preview['warnings'] or preview['external_requests'] or preview['execution_units'] != 3:
            raise ValueError((case.id, preview['warnings']))
        identity = source_identity(dataset, settings, budget, [case])
        identity['dataset_path'] = dataset.relative_to(ROOT).as_posix()
        blocks[case.id] = dict(identity_sha256=digest(identity),
                               runtime_sha256=identity['runtime_sha256'][case.id],
                               estimated_first_bytes=preview['estimated_first_input_byte_allowance'][case.id])
    return dict(status='PROPOSED_OFFLINE_ONLY', blocks=blocks, settings=identity['settings'],
                dataset=identity['dataset_path'], dataset_sha256=identity['dataset_sha256'],
                source_sha256=identity['source_sha256'], budget_per_block=identity['budget'],
                max_requests=len(blocks)*budget.max_requests,
                max_total_tokens=len(blocks)*budget.max_total_tokens,
                units=len(blocks)*len(settings.configurations))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, help='Write to a new file without replacing a prior candidate')
    args = parser.parse_args()
    data = candidate()
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        with args.export.open('x', encoding='utf-8', newline='\n') as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
            out.write('\n')
    elif data != json.loads(PROPOSAL.read_bytes()):
        raise SystemExit('Candidate differs from current source, inputs, or settings. Review before use.')
    print(f"{data['units']} planned units, zero live requests, {digest(data)}")
