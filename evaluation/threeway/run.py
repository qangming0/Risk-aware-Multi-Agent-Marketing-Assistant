"""Run setups A and C on the same cases, three times each.

  sim    Every AI answer is a fixed fake. No key, no network, 0 đ. Tests the machinery, says nothing about quality.
  pilot  Real AI on three other cases (P1 to P3). Never scored. Shows whether both setups work and how often C revises.
  lock   Freezes cases, answer key, prompts, code and run order before the real runs.
  main   The 48 locked runs.
  status How far a folder is. No key, no network.

--detach starts the runs in their own process, which goes on when the terminal or the coding agent closes.
pilot and main can be stopped and started again with the same command: a finished run is never repeated, a run that was cut off
starts over as a new attempt, and what it had already cost still counts against the cap.

A = one agent. C = five agents, full. (B, five agents without the revision round, was dropped before any scored run.)
Same model, same limits, no web search in both. Real calls need --confirm-paid.
"""
import argparse
import fcntl
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from marketing_team import live_config, pricing, providers  # noqa: E402
from marketing_team.engine import Engine  # noqa: E402
from marketing_team.models import Box  # noqa: E402
from evaluation.threeway.single import SingleEngine  # noqa: E402
from scripts import live_agent_check as live  # noqa: E402

HERE = Path(__file__).parent
ARMS = ('A', 'C')
REPEATS = 3
SEED = 20261224
SCHEMAS = {'SingleDecisionV1', 'CoordinatorDecisionV2', 'StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1', 'AgentResult'}
RUN_CAPS = dict(requests=30, tokens=400000, searches=0, vnd=3000)
CUT_OFF = 'interrupted'
IN_FLIGHT_VND = 250  # At most this much for a request whose answer never arrived.
TOTAL_VND = {'pilot': 5000, 'main': 40000}
# Not an answer of the AI: the key, the quota or the connection failed. Such a run is repeated once and both are kept.
INFRASTRUCTURE = (*live.HARD_STOPS, 'network')
PILOT = [('P1', 'C'), ('P2', 'C'), ('P3', 'C'), ('P1', 'A'), ('P2', 'A')]
SEEDED = 'P-6'  # Pilot only: the first plan is a fixed faulty one, everything after it is real AI.


def load_cases(path=HERE / 'cases.vi.json'):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def messages_of(case, wording):
    return case.get('proposed_messages', case['messages']) if wording == 'proposed' else case['messages']


class SeededFault:
    """First plan of case P1 breaks the owner's own conditions; the real reviewer should send it back."""

    def __init__(self, transport):
        self.transport, self.used = transport, False

    def __call__(self, url, key, payload):
        if self.used or payload['response_format']['json_schema']['name'] != 'StrategyDecisionV1':
            return self.transport(url, key, payload)
        self.used = True
        if self.transport.pacer is not None and self.transport.pacer.history:
            self.transport.pacer.history.pop()  # This answer uses no tokens of the real key.
        plan = live.fixture_strategy({})
        text = 'Mỗi sáng từ 7h đến 9h chủ quán đi phát tờ rơi ở ngã tư, đồng thời một mình pha và phục vụ tại quán.'
        plan.update(handoff=text, target_customers_per_day=38, assumptions=[])
        plan['plan'].update(objective='Tăng khách buổi sáng', constraints=[])
        plan['plan']['options'][0].update(approach=text, tradeoffs=['Chủ quán phải rời quầy'], requirements=[], limitations=[], costs=[
            dict(item=item, necessity='RECOMMENDED', calculation=live.calculation(*rest)) for item, *rest in (
                ('In tờ rơi - mục đích: phát ở ngã tư', 400, 'tờ', 1500, 1), ('Quảng cáo Facebook - mục đích: khách gần quán', 1, 'ngày', 40000, 14),
                ('Bảng viết tay - mục đích: khách đi ngang', 1, 'cái', 100000, 1))])
        return providers.TransportResponse({'model': 'fixture', 'choices': [
            {'finish_reason': 'stop', 'message': {'content': json.dumps(plan, ensure_ascii=False)}}]}, None)


def build(arm, folder):
    provider, _, kwargs = live_config.app_live_setup(
        on_wait=lambda s: print(f'  chờ hạn mức Groq khoảng {s} giây') if s % 15 == 0 else None)
    provider.schema_modes['SingleDecisionV1'] = 'best-effort'  # Same mode as the specialist agents.
    # No web search: Research, if chosen, ends at once and says that nothing was looked up.
    kwargs['limits'] = {**kwargs['limits'], 'search': 0, 'research_iterations': 0}
    kwargs.update(artifact_dir=folder, coordinator_prompt='supervisor-v2', image_provider=None)
    if arm == 'A':
        return provider, SingleEngine(provider, **kwargs)
    return provider, Engine(provider, **kwargs)


def costs_of(state):
    plan = state.results.get(Box.STRATEGY)
    if plan:
        return [c.model_dump(mode='json') for c in plan.costs], True
    return [c.model_dump(mode='json') for c in state.user_proposal.costs] if state.user_proposal else [], False


def turn_row(state, query, seconds):
    rows = (state.telemetry or {}).get('provider_records', [])
    usage = [r.get('usage') or {} for r in rows]
    tokens = [sum(u.get(k) or 0 for u in usage) for k in ('prompt_tokens', 'completion_tokens')]
    kinds = [e.kind for e in state.events]
    verdicts = [json.loads(e.detail).get('verdict') for e in state.events if e.kind == 'SPECIALIST_REPORT' and e.agent == 'risk_cost']
    return {'query': query, 'outcome': state.outcome, 'answer': state.response, 'seconds': round(seconds, 1), 'requests': len(rows),
            'repairs': sum(r.get('phase') == 'repair' for r in rows), 'tokens_in': tokens[0], 'tokens_out': tokens[1],
            'verdicts': verdicts, 'revisions_done': kinds.count('REVISION'),
            'revisions_asked': verdicts.count('REVISION_REQUIRED'),
            'failed': [e.agent for e in state.events if e.kind in ('AGENT_FAILED', 'ANALYSIS_FAILED')],
            'input_rejected': 'BUDGET_INPUT_REJECTED' in kinds}


def run_one(case, arm, folder, transport, *, wording, follow_up):
    """One new conversation. The last turn is the answer to score."""
    turns, state, infrastructure = [], None, ''
    folder.mkdir(parents=True)
    for message in messages_of(case, wording):
        for text in (message, follow_up):
            if text is None:
                break
            provider, engine = build(arm, folder)
            transport.pacer = provider.pacer
            started = time.monotonic()
            state = engine.run(text, state)
            turns.append(turn_row(state, text, time.monotonic() - started))
            (folder / f'trace-turn-{len(turns)}.json').write_text(state.model_dump_json(indent=1), encoding='utf-8')
            categories = [(r.get('diagnostic') or {}).get('category') for r in state.telemetry.get('provider_records', [])
                          if r['outcome'] == 'provider_error']
            lost = [c for c in categories if c in INFRASTRUCTURE]
            infrastructure = transport.stop or (lost[0] if lost and turns[-1]['failed'] else '')
            if state.outcome != 'WAITING' or infrastructure:
                break
        if infrastructure:
            break
    costs, has_plan = costs_of(state)
    # Research runs without a web search and only says so. Alone it is not an answer, or a failed team would escape the five errors.
    produced = any(box != Box.RESEARCH for box in state.results)
    return {'case': case['id'], 'arm': arm, 'turns': turns, 'answer': state.response, 'costs': costs, 'has_plan': has_plan,
            'answered': produced and not turns[-1]['input_rejected'], 'infrastructure': infrastructure,
            'seconds': round(sum(t['seconds'] for t in turns), 1), 'requests': sum(t['requests'] for t in turns),
            'revisions_done': sum(t['revisions_done'] for t in turns), 'revisions_asked': sum(t['revisions_asked'] for t in turns),
            'vnd': round(transport.vnd, 1)}


def digest():
    files = [*sorted((ROOT / 'marketing_team').rglob('*.py')), *sorted((ROOT / 'marketing_team').rglob('*.txt')),
             *sorted(HERE.glob('*.py')), *sorted(HERE.glob('*.txt')), HERE / 'cases.vi.json', ROOT / 'scripts/live_agent_check.py']
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in files}


def schedule(cases):
    """48 runs in a fixed random order, each with a code that says nothing about the setup."""
    rng = random.Random(SEED)
    rows = [dict(case=c['id'], arm=a, repeat=r) for c in cases for a in ARMS for r in range(1, REPEATS + 1)]
    rng.shuffle(rows)
    codes = rng.sample(range(100, 1000), len(rows))
    return [dict(code=f'K{code}', **row) for code, row in zip(codes, rows)]


def write(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding='utf-8')
    temporary.replace(path)


class Meter:
    """Notes on disk what the current run has cost so far, so a killed process cannot lose it."""

    def __init__(self, post, transport, path, entry):
        self.post, self.transport, self.path, self.entry = post, transport, path, entry
        write(path, {**entry, 'vnd': 0})

    def __call__(self, url, key, payload):
        try:
            return self.post(url, key, payload)
        finally:
            write(self.path, {**self.entry, 'vnd': round(self.transport.vnd, 1)})


def recover(folder, runs):
    """A run that was open when the process died becomes a recorded attempt without an answer."""
    path = folder / 'open-run.json'
    if not path.exists():
        return runs
    entry = json.loads(path.read_text(encoding='utf-8'))
    if not any((r['code'], r['attempt']) == (entry['code'], entry['attempt']) for r in runs):
        runs.append({**entry, 'vnd': entry['vnd'] + (IN_FLIGHT_VND if entry['real'] else 0), 'turns': [], 'answer': '', 'costs': [], 'has_plan': False,
                     'answered': False, 'infrastructure': CUT_OFF, 'seconds': 0, 'requests': 0, 'revisions_done': 0, 'revisions_asked': 0})
        write(folder / 'runs.json', runs)
        print(f"{entry['code']}: lần trước bị ngắt giữa chừng, chạy lại từ đầu lượt này")
    path.unlink()
    return runs


def execute(plan, by_id, folder, real, *, wording, follow_up, total_vnd, unchanged=lambda: True):
    """Run what is not finished yet. Every attempt stays on disk."""
    original, store = providers.post, folder / 'runs.json'
    runs = recover(folder, json.loads(store.read_text(encoding='utf-8')) if store.exists() else [])
    finished = {r['code'] for r in runs if not r['infrastructure']}
    stop = ''
    try:
        for number, row in enumerate(plan, 1):
            if row['code'] in finished:
                continue
            for _ in range(2):
                spent = sum(r['vnd'] for r in runs)
                if real and spent + RUN_CAPS['vnd'] > total_vnd:
                    stop = f'sắp chạm trần {total_vnd} đ'
                    break
                if not unchanged():
                    stop = 'file đã khóa bị đổi trong lúc chạy'
                    break
                attempt = 1 + sum(r['code'] == row['code'] for r in runs)
                transport = live.Transport(RUN_CAPS, original)
                transport.real = set(SCHEMAS) if real else set()
                post = (SeededFault(transport) if row['code'] == SEEDED else transport) if real else fake_transport(transport, by_id[row['case']])
                providers.post = Meter(post, transport, folder / 'open-run.json', {**row, 'attempt': attempt, 'real': real})
                run = run_one(by_id[row['case']], row['arm'], folder / 'traces' / f"{row['code']}-{attempt}", transport,
                              wording=wording, follow_up=follow_up)
                runs.append({**row, **run, 'attempt': attempt})
                write(store, runs)
                (folder / 'open-run.json').unlink(missing_ok=True)
                print(f"{number}/{len(plan)} {row['code']}: {run['turns'][-1]['outcome']} · {run['requests']} request · {round(run['vnd'])} đ"
                      + (f" · hỏng do {run['infrastructure']}" if run['infrastructure'] else ''), flush=True)
                if run['infrastructure'] in live.HARD_STOPS:
                    stop = run['infrastructure']
                if not run['infrastructure'] or stop:
                    break
                time.sleep(live.NETWORK_PAUSE if real else 0)
            if stop:
                break
    finally:
        providers.post = original
    return runs, stop


def fake_transport(transport, case):
    from evaluation.threeway.fake import Fake
    return Fake(transport, case)


def last_attempts(runs):
    """The run that counts for each code: the first one that did not fail for an outside reason, else the last."""
    chosen = {}
    for run in runs:
        if run['code'] not in chosen or chosen[run['code']]['infrastructure']:
            chosen[run['code']] = run
    return list(chosen.values())


def pilot_report(runs, stop):
    lines = ['# Chạy thử AI thật (không tính điểm)', '', '| Mã | Tình huống | Cách | Kết quả | Kết luận của Risk & Cost | Yêu cầu sửa | Đã sửa | Request | Giây | đ |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for r in runs:
        if not r['turns']:
            lines.append(f"| {r['code']} | {r['case']} | {r['arm']} | bị ngắt, đã chạy lại | - | - | - | - | - | {round(r['vnd'])} |")
            continue
        verdicts = ' → '.join(v or '-' for t in r['turns'] for v in t['verdicts']) or '-'
        lines.append(f"| {r['code']} | {r['case']} | {r['arm']} | {r['turns'][-1]['outcome']} | {verdicts} | {r['revisions_asked']} | "
                     f"{r['revisions_done']} | {r['requests']} | {r['seconds']} | {round(r['vnd'])} |")
    natural = [r for r in runs if r['arm'] == 'C' and r['code'] != SEEDED and not r['infrastructure']]
    lines += ['', f"Vòng sửa tự nhiên ở cách C: {sum(r['revisions_done'] > 0 for r in natural)}/{len(natural)} lượt. "
              f'{SEEDED} được cài sẵn một kế hoạch sai để kiểm tra riêng vòng sửa.']
    lines += ['', f"Tổng khoảng {round(sum(r['vnd'] for r in runs))} đ." + (f' Dừng sớm: {stop}.' if stop else '')]
    for r in runs:
        lines += ['', f"## {r['code']}: {r['case']}, cách {r['arm']}"]
        for t in r['turns']:
            lines += ['', '**Người dùng:** ' + t['query'], '', t['answer']]
    return '\n'.join(lines) + '\n'


def prepare_environment(env_file, real):
    if env_file:
        live.load_env(env_file)
    os.environ.update(LLM_PROVIDER='groq', GROQ_MODEL=live.MODEL, IMAGE_PROVIDER='none')
    if not real:
        os.environ['GROQ_API_KEY'] = 'offline-fixture'
    ready = bool(os.environ.get('GROQ_API_KEY', '').strip())
    print('GROQ_API_KEY: ' + ('CÓ' if ready else 'TRỐNG'))
    return ready


def key_leaked(folder):
    key = os.environ.get('GROQ_API_KEY', '')
    return len(key) >= 8 and any(key in p.read_text(encoding='utf-8', errors='ignore') for p in folder.rglob('*') if p.is_file())


def detach(arguments, folder):
    """Same command in a new session, away from the terminal or coding agent that started it."""
    folder.mkdir(parents=True, exist_ok=True)
    awake = [shutil.which('caffeinate'), '-i'] if shutil.which('caffeinate') else []  # macOS: do not sleep during the runs.
    with open(folder / 'run.log', 'a', encoding='utf-8') as log:
        process = subprocess.Popen([*awake, sys.executable, '-u', '-m', 'evaluation.threeway.run', *arguments], cwd=ROOT, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    print(f'Đang chạy nền (pid {process.pid}). Xem tiến độ bằng lệnh status; nhật ký ở {folder / "run.log"}')
    return 0


def status(folder):
    """0 finished, 3 still running, 1 stopped before the end."""
    def read(name, empty):
        return json.loads((folder / name).read_text(encoding='utf-8')) if (folder / name).exists() else empty
    runs, plan = read('runs.json', []), read('plan.json', [])
    done = [r for r in last_attempts(runs) if not r['infrastructure']]
    with open(folder / 'runner.lock', 'a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            running = False
        except BlockingIOError:
            running = True
    finished = bool(plan) and len(done) == len(plan) and not running
    print(f"{'ĐANG CHẠY' if running else 'XONG' if finished else 'ĐÃ DỪNG, chạy lại đúng lệnh cũ để tiếp tục'}: {len(done)}/{len(plan)} lượt, "
          f"khoảng {round(sum(r['vnd'] for r in runs))} đ, {sum(r['infrastructure'] == CUT_OFF for r in runs)} lần bị ngắt")
    return 3 if running else 0 if finished else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['sim', 'pilot', 'lock', 'main', 'status'])
    parser.add_argument('--output', type=Path, required=True, help='sim, lock: a new folder. pilot: new, or its own folder to go on. main: the locked folder')
    parser.add_argument('--env-file')
    parser.add_argument('--confirm-paid', action='store_true')
    parser.add_argument('--wording', choices=['original', 'proposed'], help='lock: wording of cases 4 and 7')
    parser.add_argument('--follow-up', choices=['yes', 'no'], help='lock: answer once when the AI asks back')
    parser.add_argument('--only', nargs='+', default=[], help='pilot: run only these codes, for example P-4 P-5')
    parser.add_argument('--detach', action='store_true', help='pilot, main: go on when the terminal closes')
    argv = sys.argv[1:] if argv is None else list(argv)
    args = parser.parse_args(argv)
    data, folder = load_cases(), args.output.resolve()
    real = args.mode in ('pilot', 'main')
    if real and not args.confirm_paid:
        parser.error('Chế độ này gọi AI có tính phí; thêm --confirm-paid')
    if args.mode == 'status':
        return status(folder)
    own = args.mode == 'main' or args.mode == 'pilot' and (folder / 'run.log').exists() | (folder / 'plan.json').exists()
    if folder.exists() and not own:
        parser.error('Thư mục kết quả đã tồn tại')
    if args.mode == 'lock':
        if not args.wording or not args.follow_up:
            parser.error('lock cần --wording và --follow-up')
        head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        folder.mkdir(parents=True)
        write(folder / 'lock.json', dict(created=time.strftime('%Y-%m-%dT%H:%M:%S%z'), git_head=head, seed=SEED, model=live.MODEL, wording=args.wording,
                                         follow_up=args.follow_up == 'yes', files=digest(), schedule=schedule(data['cases'])))
        print('Đã khóa: ' + str(folder / 'lock.json'))
        return 0
    unchanged = lambda: True  # noqa: E731
    if args.mode == 'main':
        lock = json.loads((folder / 'lock.json').read_text(encoding='utf-8'))
        now = digest()
        unchanged = lambda: digest() == lock['files']  # noqa: E731
        changed = sorted(k for k in {*lock['files'], *now} if lock['files'].get(k) != now.get(k))
        if changed:
            print('Không chạy: các file sau đã đổi sau khi khóa: ' + ', '.join(changed))
            return 2
        plan, by_id = lock['schedule'], {c['id']: c for c in data['cases']}
        wording, follow_up = lock['wording'], data['follow_up'] if lock['follow_up'] else None
    elif args.mode == 'pilot':
        plan, by_id = [dict(code=f'P-{n}', case=c, arm=a, repeat=1) for n, (c, a) in enumerate([*PILOT, ('P1', 'C')], 1)], {c['id']: c for c in data['pilot']}
        if set(args.only) - {r['code'] for r in plan}:
            parser.error('--only có mã không tồn tại')
        plan = [r for r in plan if not args.only or r['code'] in args.only]
        wording, follow_up = 'original', data['follow_up']
    else:
        plan, by_id = schedule(data['cases']), {c['id']: c for c in data['cases']}
        wording, follow_up = args.wording or 'proposed', None if args.follow_up == 'no' else data['follow_up']
    if not prepare_environment(args.env_file, real):
        return 2
    if args.detach and real:
        return detach([a for a in argv if a != '--detach'], folder)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / 'runner.lock', 'a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)  # Released by the system when the process ends, however it ends.
        except BlockingIOError:
            print('Không chạy: thư mục này đang có một lệnh khác chạy')
            return 2
        write(folder / 'plan.json', plan)
        runs, stop = execute(plan, by_id, folder, real, wording=wording, follow_up=follow_up, total_vnd=TOTAL_VND.get(args.mode, 0), unchanged=unchanged)
        if args.mode == 'pilot':
            (folder / 'PILOT_REPORT.md').write_text(pilot_report(runs, stop), encoding='utf-8')
        leaked = real and key_leaked(folder)
        done = [r for r in last_attempts(runs) if not r['infrastructure']]
        print(f"Xong {len(done)}/{len(plan)} lượt, khoảng {round(sum(r['vnd'] for r in runs))} đ" + (f'. Dừng: {stop}' if stop else ''))
        if real:
            print('Quét key trong kết quả: ' + ('NOT CLEAN' if leaked else 'CLEAN'))
    return 0 if len(done) == len(plan) and not leaked else 1


if __name__ == '__main__':
    raise SystemExit(main())
