"""Plan one matched block by default. Live runs require explicit CLI authorization."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.live.__main__ import main as evaluate
from evaluation.live.cases import load
from evaluation.live.models import ExperimentBudget, RunSettings
from evaluation.live.security import digest, source_identity

DATA = ROOT / 'evaluation/task_c/fixed-v2'
CONFIGS = ['single', 'static', 'agentic']
MODEL = 'openai/gpt-oss-120b'
LEDGER = ROOT / 'artifacts/live-usage.sqlite3'


def check_room(budget):
    # Include earlier pilots and unreported requests at their reserved amounts.
    used = 0
    if LEDGER.exists():
        with sqlite3.connect(LEDGER.as_uri() + '?mode=ro', uri=True) as db:
            used = db.execute(
                "SELECT coalesce(sum(charge_tokens),0) FROM attempts WHERE provider='groq' AND timestamp>=?",
                (time.time() - 86400,)).fetchone()[0]
    if used + budget.max_total_tokens > 200000:
        raise SystemExit('Insufficient local 24-hour headroom for this block. Keep the original ledger.')


def main():
    dataset, cases = load('system', DATA / 'cases.vi.json')
    for case in cases:
        text = json.dumps(case.context.model_dump(mode='json'), ensure_ascii=False)
        if any(mark in text for mark in ('?', '\ufffd', 'Ã', 'á»', 'áº')):
            raise SystemExit(f'Unexpected encoding in fixed evidence for {case.id}')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=[c.id for c in cases])
    parser.add_argument('--provider', choices=['groq', 'gemini'], default='groq')
    parser.add_argument('--supervisor-v2', action='store_true', help='Use the separate registered Gemini Supervisor comparison')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--authorize-live', action='store_true')
    parser.add_argument('--approval-budget-sha256')
    args = parser.parse_args()
    selected = next(c for c in cases if c.id == args.case)
    gemini = args.provider == 'gemini'
    plan = DATA.with_name('gemini-v1') if gemini else DATA
    budget_path = plan / 'budget.json'
    if args.supervisor_v2:
        if not gemini:
            parser.error('The supervisor-v2 plan uses Gemini only.')
        plan = DATA.with_name('supervisor-v2')
    budget = ExperimentBudget.model_validate_json(budget_path.read_text(encoding='utf-8'))
    settings = RunSettings(suite='system', provider=args.provider, model='gemini-3.1-flash-lite' if gemini else MODEL,
        configurations=CONFIGS, protocol='matched', interface_version='supervisor-v2' if args.supervisor_v2 else 'role-decision-v1',
        groq_compatibility='strict' if gemini else 'shared-best-effort', per_case_requests=8, per_case_logical_calls=6)
    identity = source_identity(dataset, settings, budget, [selected])
    # Keep the preregistration portable. The live runner separately pins the
    # absolute dataset path for resuming on the original machine.
    identity['dataset_path'] = dataset.relative_to(ROOT).as_posix()
    params = ['--suite', 'system', '--provider', args.provider, '--model', settings.model,
              '--interface-version', settings.interface_version, '--groq-compatibility', settings.groq_compatibility,
              '--dataset', str(dataset), '--case', args.case, '--split', 'all',
              '--protocol', 'matched', '--per-case-requests', '8', '--per-case-logical-calls', '6',
              '--budget', str(budget_path), '--ledger', str(LEDGER), '--output', str(args.output)]
    for config in CONFIGS:
        params.extend(['--configuration', config])
    if args.authorize_live:
        if args.supervisor_v2:
            blocks = json.loads((plan / 'candidate.json').read_bytes())['blocks']
            lock = {case_id: block['identity_sha256'] for case_id, block in blocks.items()}
        else:
            lock = json.loads((plan / 'lock.json').read_text(encoding='utf-8'))
        if digest(identity) != lock[args.case]:
            parser.error('Source, dataset or settings differ from the registered plan.')
        if not gemini:
            check_room(budget)
        key_name = args.provider.upper() + '_API_KEY'
        pattern = r'[a-zA-Z0-9_.-]{20,}' if gemini else r'gsk_[a-zA-Z0-9_-]{20,}'
        if not os.getenv(key_name) and (ROOT / '.env').is_file():
            lines = (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines()
            keys = [s.partition('=')[2].strip().strip(chr(34)+chr(39)) for s in lines
                    if s.partition('=')[0].strip() == key_name]
            if len(keys) != 1 or not re.fullmatch(pattern, keys[0]):
                parser.error(f'Invalid local {key_name}')
            os.environ[key_name] = keys[0]
        params.extend(['--authorize-live', '--authorization-id', plan.name + '-' + args.case,
                       '--approval-budget-sha256', args.approval_budget_sha256 or ''])
    else:
        params.append('--dry-run')
    code = evaluate(params)
    if not args.authorize_live and code == 0:
        preview = {'identity': digest(identity), 'runtime': selected.runtime_input()}
        (args.output / 'input.json').write_text(json.dumps(preview, ensure_ascii=False, indent=2), encoding='utf-8')
    return code


if __name__ == '__main__':
    sys.exit(main())
