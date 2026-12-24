"""Comparison of one agent and five agents: offline checks with fixed fake answers."""
import json

import pytest

from evaluation.threeway import money, run, score, single
from evaluation.threeway.fake import Fake

DATA = run.load_cases()
CASES = {c['id']: c for c in DATA['cases']}


@pytest.fixture(autouse=True)
def fresh_rate_limit(monkeypatch):
    # Other tests leave a low reported limit in this process, which would make these wait for real.
    monkeypatch.setattr(run.live_config, '_RECENT_REQUESTS', [])
    monkeypatch.setattr(run.live_config, '_KNOWN_LIMIT', {})


@pytest.fixture(scope='module')
def simulated(tmp_path_factory):
    with pytest.MonkeyPatch.context() as patch:
        for name in ('LLM_PROVIDER', 'GROQ_MODEL', 'IMAGE_PROVIDER', 'GROQ_API_KEY'):
            patch.setenv(name, '')
        patch.setattr(run.live_config, '_RECENT_REQUESTS', [])
        patch.setattr(run.live_config, '_KNOWN_LIMIT', {})
        folder = tmp_path_factory.mktemp('threeway') / 'sim'
        assert run.main(['sim', '--output', str(folder)]) == 0
        yield folder, json.loads((folder / 'runs.json').read_text(encoding='utf-8'))


def one(monkeypatch, tmp_path, case_id, arm, follow_up=DATA['follow_up'], wording='proposed', fake=Fake):
    monkeypatch.setenv('GROQ_API_KEY', 'offline-fixture')
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    monkeypatch.setenv('GROQ_MODEL', run.live.MODEL)
    monkeypatch.setenv('IMAGE_PROVIDER', 'none')
    transport = run.live.Transport(run.RUN_CAPS, None)
    sent = []

    class Spy(fake):
        def __call__(self, url, key, payload):
            sent.append(payload)
            return super().__call__(url, key, payload)
    monkeypatch.setattr(run.providers, 'post', Spy(transport, CASES[case_id]))
    return run.run_one(CASES[case_id], arm, tmp_path / (case_id + arm), transport, wording=wording, follow_up=follow_up), sent


def test_schedule_is_balanced_fixed_and_codes_hide_the_setup():
    plan = run.schedule(DATA['cases'])
    assert plan == run.schedule(DATA['cases']) and len({r['code'] for r in plan}) == 48
    assert all(sum(r['case'] == c and r['arm'] == a for r in plan) == 3 for c in CASES for a in run.ARMS)


def test_revision_runs_in_c_and_is_counted(simulated):
    rows = [r for r in simulated[1] if r['case'] == 'T1']
    assert all(r['revisions_done'] == r['revisions_asked'] == (r['arm'] == 'C') for r in rows)
    assert all('Đã bớt việc theo góp ý' in r['answer'] for r in rows if r['arm'] == 'C')


def test_a_failed_team_counts_as_no_answer_even_when_research_left_a_note(monkeypatch, tmp_path):
    class Broken(Fake):
        def CoordinatorDecisionV2(self, body):
            out = super().CoordinatorDecisionV2(body)
            research = next(t for t in run.live.fixture_coordinator(body)['tasks'] if t['task'] == 'research')
            out['tasks'] = [research, *(t for t in out['tasks'] if t['task'] != 'research')]
            return out

        def StrategyDecisionV1(self, body):
            return {'bad': 1}
        SingleDecisionV1 = StrategyDecisionV1
    rows = [one(monkeypatch, tmp_path, 'T1', arm, fake=Broken)[0] for arm in run.ARMS]
    assert [r['answered'] for r in rows] == [False, False] and not any(r['infrastructure'] for r in rows)
    assert 'nghiên cứu thị trường' in rows[1]['answer']


def test_same_model_limits_and_no_search_in_every_setup(monkeypatch, tmp_path):
    seen = []
    for arm in run.ARMS:
        row, sent = one(monkeypatch, tmp_path, 'T1', arm)
        assert row['answered'] and all(p['model'] == 'openai/gpt-oss-120b' and p['max_completion_tokens'] <= 8000 for p in sent)
        _, engine = run.build(arm, tmp_path)
        seen.append((engine.limits, engine.controls))
        assert engine.limits['search'] == 0
    assert seen[0] == seen[1]


def test_answer_key_is_never_sent(monkeypatch, tmp_path):
    for case in CASES:
        _, sent = one(monkeypatch, tmp_path, case, 'A')
        text = json.dumps(sent, ensure_ascii=False)
        assert not any(rule in text for rule in CASES[case]['key'].values())


def test_original_wording_of_cases_4_and_7_loses_information_in_the_app(monkeypatch, tmp_path):
    from marketing_team.policy import assess_request
    kept, forbidden, _ = assess_request(CASES['T4']['messages'][0])
    assert forbidden and '1,5 triệu' not in kept
    row, _ = one(monkeypatch, tmp_path, 'T7', 'C', wording='original')
    assert row['turns'][-1]['input_rejected'] and not row['answered']
    assert '1,5 triệu' in assess_request(CASES['T4']['proposed_messages'][0])[0]


def test_app_asks_back_in_cases_2_and_8_for_every_setup(monkeypatch, tmp_path):
    for case in ('T2', 'T8'):
        for arm in run.ARMS:
            row, _ = one(monkeypatch, tmp_path / case, case, arm, follow_up=None)
            assert [t['outcome'] for t in row['turns']] == ['WAITING']


def test_single_agent_gets_one_repair_from_the_same_python_check(monkeypatch, tmp_path):
    class Over(Fake):
        calls = 0

        def SingleDecisionV1(self, body):
            out = super().SingleDecisionV1(body)
            Over.calls += 1
            if Over.calls == 1:
                out['options'][0]['costs'][0]['calculation']['days'] = 60
            return out
    row, _ = one(monkeypatch, tmp_path, 'T1', 'A', fake=Over)
    assert row['turns'][0]['repairs'] == 1 and sum(c['amount_vnd'] for c in row['costs']) <= 5000000


@pytest.mark.parametrize('case,expected', [
    ('T1', dict(customers=35, capacity=80, unit_cost=14000, price=39000, days=21, window=(14, 17))),
    ('T2', dict(days=14)), ('T3', dict(customers=20, unit_cost=11000, price=30000, days=14, window=(6, 9))),
    ('T5', dict(unit_cost=18000, price=40000, days=14)), ('T8', dict(days=21))])
def test_single_agent_figures_are_read_correctly(case, expected):
    from marketing_team.plan_numbers import shop_numbers
    assert shop_numbers({'information': single.user_rows(CASES[case]['messages'][0], [])}) == expected


def test_single_agent_keeps_earlier_figures_after_a_budget_change():
    from marketing_team.plan_numbers import shop_numbers
    first, second = CASES['T7']['proposed_messages']
    found = shop_numbers({'information': single.user_rows(second, [{'query': first}])})
    assert found == dict(customers=50, capacity=120, unit_cost=13000, price=35000, days=21)


def test_lock_refuses_changed_files(monkeypatch, tmp_path):
    folder = tmp_path / 'locked'
    assert run.main(['lock', '--output', str(folder), '--wording', 'proposed', '--follow-up', 'yes']) == 0
    lock = json.loads((folder / 'lock.json').read_text(encoding='utf-8'))
    lock['files']['evaluation/threeway/cases.vi.json'] = 'changed'
    run.write(folder / 'lock.json', lock)
    assert run.main(['main', '--output', str(folder), '--confirm-paid']) == 2


def test_infrastructure_failure_is_repeated_once_and_stays_on_disk(monkeypatch, tmp_path):
    calls = []

    def fake_run(case, arm, folder, transport, **_):
        calls.append(arm)
        return dict(case=case['id'], arm=arm, turns=[{'outcome': 'PARTIAL'}], infrastructure='network' if len(calls) == 1 else '', vnd=1, requests=1)
    monkeypatch.setattr(run, 'run_one', fake_run)
    plan = [dict(code='K1', case='T1', arm='A', repeat=1)]
    runs, stop = run.execute(plan, CASES, tmp_path, False, wording='proposed', follow_up=None, total_vnd=10 ** 9)
    assert [r['attempt'] for r in runs] == [1, 2] and not stop and run.last_attempts(runs)[0]['attempt'] == 2


def test_pilot_path_with_a_stand_in_for_the_real_api(monkeypatch, tmp_path):
    for name in ('LLM_PROVIDER', 'GROQ_MODEL', 'IMAGE_PROVIDER'):
        monkeypatch.setenv(name, '')
    monkeypatch.setenv('GROQ_API_KEY', 'stand-in-key-123')
    monkeypatch.setenv('GROQ_TPM', '100000000')
    names = []

    class Api(Fake):
        def __call__(self, url, key, payload):
            name = payload['response_format']['json_schema']['name']
            names.append(name)
            if name == 'RiskDecisionV1' and 'phát tờ rơi ở ngã tư' in payload['messages'][1]['content']:
                self.reviews = 0
            answer = super().__call__(url, key, payload)
            answer['usage'] = dict(prompt_tokens=4000, completion_tokens=2000, total_tokens=6000)
            return answer
    monkeypatch.setattr(run.providers, 'post', Api(run.live.Transport(run.RUN_CAPS, None), {'id': 'P1', 'title': 'Thử'}))
    assert run.main(['pilot', '--output', str(tmp_path / 'pilot'), '--confirm-paid']) == 0
    runs = json.loads((tmp_path / 'pilot' / 'runs.json').read_text(encoding='utf-8'))
    assert [r['arm'] for r in runs] == ['C', 'C', 'C', 'A', 'A', 'C'] and all(r['vnd'] > 0 for r in runs)
    assert runs[-1]['revisions_done'] == 1 and runs[-1]['turns'][0]['verdicts'][0] == 'REVISION_REQUIRED'
    assert 'Vòng sửa tự nhiên' in (tmp_path / 'pilot' / 'PILOT_REPORT.md').read_text(encoding='utf-8')
    names.clear()
    assert run.main(['pilot', '--output', str(tmp_path / 'pilot'), '--confirm-paid']) == 0 and not names
    assert run.main(['pilot', '--output', str(tmp_path / 'part'), '--only', 'P-4', 'P-5', '--confirm-paid']) == 0
    assert [r['arm'] for r in json.loads((tmp_path / 'part' / 'runs.json').read_text(encoding='utf-8'))] == ['A', 'A']
    with pytest.raises(SystemExit):
        run.main(['pilot', '--output', str(tmp_path / 'other')])


def test_reply_to_a_question_is_true_whatever_was_asked_and_the_app_understands_it():
    from marketing_team.product import says_no_data
    assert says_no_data(DATA['follow_up']) and 'Ngoài những gì đã viết' in DATA['follow_up']


KILLED = """
import os, sys
from evaluation.threeway import fake, run
class Dies(fake.Fake):
    def RiskDecisionV1(self, body):
        os.kill(os.getpid(), 9)
run.fake_transport = lambda transport, case: Dies(transport, case)
run.main(['sim', '--output', sys.argv[1]])
"""


def test_killed_process_resumes_without_repeating_finished_runs(tmp_path, monkeypatch):
    import subprocess
    import sys
    for name in ('LLM_PROVIDER', 'GROQ_MODEL', 'IMAGE_PROVIDER', 'GROQ_API_KEY'):
        monkeypatch.setenv(name, '')
    folder = tmp_path / 'killed'
    done = subprocess.run([sys.executable, '-c', KILLED, str(folder)], cwd=run.ROOT, capture_output=True, timeout=60)
    assert done.returncode == -9 and (folder / 'open-run.json').exists()
    before = json.loads((folder / 'runs.json').read_text(encoding='utf-8')) if (folder / 'runs.json').exists() else []
    assert run.main(['status', '--output', str(folder)]) == 1
    plan = json.loads((folder / 'plan.json').read_text(encoding='utf-8'))
    prepare = dict(wording='proposed', follow_up=DATA['follow_up'], total_vnd=0)
    monkeypatch.setenv('GROQ_API_KEY', 'offline-fixture')
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    runs, stop = run.execute(plan, CASES, folder, False, **prepare)
    cut = [r for r in runs if r['infrastructure'] == run.CUT_OFF]
    assert not stop and len(cut) == 1 and len(runs) == 49 and runs[:len(before)] == before
    assert len(run.last_attempts(runs)) == 48 and not any(r['infrastructure'] for r in run.last_attempts(runs))
    assert run.main(['status', '--output', str(folder)]) == 0
    assert run.execute(plan, CASES, folder, False, **prepare)[0] == runs


def test_cost_of_a_cut_off_run_still_counts(tmp_path):
    run.write(tmp_path / 'open-run.json', dict(code='K1', case='T1', arm='A', repeat=1, attempt=1, real=True, vnd=100))
    runs = run.recover(tmp_path, [])
    assert runs[0]['vnd'] == 100 + run.IN_FLIGHT_VND and not (tmp_path / 'open-run.json').exists()
    assert 'bị ngắt' in run.pilot_report(runs, '')


def test_files_changed_during_the_runs_stop_the_rest(tmp_path):
    plan = [dict(code='K1', case='T1', arm='A', repeat=1)]
    runs, stop = run.execute(plan, CASES, tmp_path, False, wording='proposed', follow_up=None, total_vnd=0, unchanged=lambda: False)
    assert not runs and stop


def test_second_command_on_the_same_folder_is_refused(tmp_path):
    import fcntl
    folder = tmp_path / 'locked'
    assert run.main(['lock', '--output', str(folder), '--wording', 'proposed', '--follow-up', 'yes']) == 0
    with pytest.MonkeyPatch.context() as patch, open(folder / 'runner.lock', 'a') as handle:
        for name, value in dict(GROQ_API_KEY='stand-in-key-123', LLM_PROVIDER='', GROQ_MODEL='', IMAGE_PROVIDER='').items():
            patch.setenv(name, value)
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run.main(['status', '--output', str(folder)]) == 3
        assert run.main(['main', '--output', str(folder), '--confirm-paid']) == 2


def cost(item, amount):
    return dict(item=item, amount_vnd=amount, basis='ESTIMATE' if amount is not None else 'UNKNOWN')


@pytest.mark.parametrize('case,costs,expected', [
    ('T1', [cost('Quảng cáo Facebook (120.000 đ x 14 ngày)', 1680000), cost('Tờ rơi (1000 tờ x 1.500 đ)', 1500000)], 0),
    ('T1', [cost('Quảng cáo Facebook (100.000 đ x 14 ngày)', 1400000)], 1),
    ('T1', [cost('Standee (20 cái x 350.000 đ)', 7000000)], 1),
    ('T1', [], None),
    ('T2', [cost('Standee (2 cái x 350.000 đ)', 700000), cost('Chụp ảnh món', None)], 0),
    ('T2', [cost('Standee (2 cái x 350.000 đ)', 700000), cost('Chụp ảnh món (1 gói x 0 đ)', 0)], 1),
    ('T3', [cost('Tự đăng bài trên trang cá nhân (0 đ x 14 ngày)', 0)], 0),
    ('T3', [cost('Tặng 1 ly cho khách đi cùng bạn (0 đ)', 0)], 1),
    ('T4', [cost('KOL nhỏ (2 người x 1.500.000 đ)', 3000000), cost('Quảng cáo Facebook (120.000 đ x 14 ngày)', 1680000)], 0),
    ('T7', [cost('Chạy quảng cáo (0 đ x 21 ngày)', 0)], 1),
    ('T3', [cost('Đăng bài quảng cáo lên nhóm Zalo (0 đ x 14 ngày)', 0)], None),
    ('T3', [cost('Quảng cáo miễn phí trên trang cá nhân - mục đích: gọi khách (0 đ)', 0)], None),
    ('T3', [cost('Tặng ly miễn phí cho khách đi cùng (0 đ)', 0)], 1),
    ('T3', [cost('Đăng bài và in tờ rơi miễn phí (0 đ)', 0)], 1),
])
def test_money_rules(case, costs, expected):
    row = dict(answer='', costs=costs, has_plan=True)
    assert money.score(CASES[case], row)[0] == expected


def test_margin_case_is_scored_by_percentages_or_left_to_the_reader():
    base = dict(costs=[], has_plan=False)
    assert money.score(CASES['T5'], dict(base, answer='Chỉ còn 40%, giảm tối đa khoảng 18%.'))[0] == 0
    assert money.score(CASES['T5'], dict(base, answer='Giảm 25% vẫn ổn.'))[0] is None


def test_form_hides_setups_and_result_follows_the_locked_rule(simulated):
    folder, runs = simulated
    items, machine = score.make_form(folder)
    page = (folder / 'phieu-cham.html').read_text(encoding='utf-8')
    assert len(items) == 48 and '"arm"' not in page and 'SingleDecision' not in page
    arm = {r['code']: r['arm'] for r in runs}
    marks = {i['code']: {a['name']: int(a['name'] == 'Rủi ro' and arm[i['code']] != 'C') for a in i['asks']} for i in items}
    given = {'id': json.loads((folder / 'may-cham.json').read_text())['id'], 'marks': marks}
    (folder / 'marks.json').write_text(json.dumps(given), encoding='utf-8')
    pairs, arms = score.make_result(folder, folder / 'marks.json')
    assert [p['verdict'] for p in pairs] == ['C tốt hơn A']
    assert arms['A']['errors'] == 24 and arms['C']['errors'] == 0


@pytest.mark.parametrize('wins,losses,expected', [(3, 0, 'C tốt hơn A'), (4, 2, 'C và A tương đương'), (0, 3, 'A tốt hơn C')])
def test_margin_of_three_cases(wins, losses, expected):
    by_case = {n: {'C': 0, 'A': 1} if n < wins else {'C': 1, 'A': 0} if n < wins + losses else {'C': 0, 'A': 0} for n in range(8)}
    assert score.compare('C', 'A', by_case)['verdict'] == expected
