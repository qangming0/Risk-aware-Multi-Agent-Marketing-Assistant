"""Failures of the real run of 2026-12-23 (commit ebc3462): review ownership, plan arithmetic, unassessed sources,
contradictions, and the offline replay. No network."""
import copy
import json
import random

import pytest

from marketing_team import plan_numbers
from marketing_team.live_config import GroqPacer, app_live_setup
from marketing_team.models import Box, Status
from marketing_team.product import is_forecast, questions_for
from marketing_team.product_output import OutputRuleError, prepare_output
from marketing_team.providers import ProviderError
from test_live_product import SECRET
from test_live_recovery import HIGH, LimitWire, generation_error, load_script, real_api, script, turn  # noqa: F401

FACTS = [('Mục tiêu', 'tăng khách buổi chiều từ 14h đến 17h'), ('Thời gian', '2 tuần'), ('Giá vốn mỗi ly', '12.000 đồng'),
         ('Giá bán mỗi ly', '35.000 đồng'), ('Số khách buổi chiều hiện nay', 'khoảng 40 khách mỗi ngày'),
         ('Sức phục vụ buổi chiều', 'tối đa 90 khách mỗi ngày')]
PAYLOAD = {'information': [dict(name=n, value=v, origin='USER', verification='USER_STATED') for n, v in FACTS],
           'budget_vnd': 5000000, 'evidence': {'E1': {}}, 'prior_results': {}}


def line(item, quantity, price, days, percent=None, unit='ly'):
    return dict(item=item, necessity='RECOMMENDED', calculation=dict(
        quantity=quantity, unit=unit, unit_price_vnd=price, discount_percent=percent, days=days))


def real_plan(costs, target=70, handoff='Đăng bài 2-3 lần mỗi tuần từ 14h đến 17h.'):
    """The plan of the real run, with its quantities where the model had written wrong amounts."""
    option = dict(id='A', approach='Happy Hour giảm 20 % giá đồ uống 14\u201117h và quảng cáo Facebook', tradeoffs=['Giảm lãi mỗi ly'],
                  requirements=[], costs=costs, evidence_refs=['E1'], feasibility='FEASIBLE', limitations=[])
    return dict(target_customers_per_day=target, intent='DELIVER', message='', research_support=None, handoff=handoff,
                plan=dict(objective='Tăng khách', options=[option], constraints=[], unknowns=[]),
                decision=dict(selected_option_id='A', rationale='Cân bằng', affected_decision='Chọn cách tăng khách'),
                assessment=dict(sufficiency='CONDITIONAL', confidence='LOW', issues=['Chưa kiểm chứng'], refinement_justified=False,
                                refinement_reason='', termination_reason='Đủ để đánh giá'),
                assumptions=[], limitations=[], revision_reason='', risks=[], material_risk=False)


REAL_COSTS = [line('Quảng cáo Facebook/Instagram', 1, 250000, 14, unit='ngày'),
              line('Chi phí giảm giá Happy Hour', 30, None, 14, percent=20), line('Dự phòng chưa phân bổ', 1, 500000, 1)]


# Python owns the arithmetic

def test_the_real_plan_is_over_budget_once_python_multiplies():
    with pytest.raises(OutputRuleError) as error:
        prepare_output('StrategyDecisionV1', real_plan(copy.deepcopy(REAL_COSTS)), PAYLOAD)
    text = error.value.validation()['errors'][0]['repair_instruction']
    assert '6.440.000 đ' in text and '2.940.000 đ' in text and '5.000.000 đ' in text


def test_amounts_break_even_target_and_review_point_agree():
    output = real_plan([line('Quảng cáo Facebook', 1, 100000, 14, unit='ngày'), line('Giảm giá', 20, None, 14, percent=20)],
                       handoff='Đăng bài lúc 11h. Dùng quảng cáo 100.000 đ mỗi ngày. Tổng chi 9.000.000 đ. '
                               'Dừng chương trình nếu sau ngày 10 không đạt tăng trưởng 15 %.')
    prepare_output('StrategyDecisionV1', output, PAYLOAD)
    assert [c['amount_vnd'] for c in output['plan']['options'][0]['costs']] == [1400000, 1960000]
    text = output['handoff']
    assert '23.000 đ' in text and '147 ly' in text and '11 ly mỗi ngày' in text and 'dưới 51 khách' in text and '16.000 đ' in text
    assert '9.000.000' not in text and '15 %' not in text and 'Dùng quảng cáo 100.000 đ' in text
    assert 'target_customers_per_day' not in output and '_discounts' not in output['plan']['options'][0]


@pytest.mark.parametrize('change,expected', [
    (dict(target=95), 'serving capacity'), (dict(target=45), 'at least 51'),
    (dict(handoff='Chạy quảng cáo liên tục 9 h/ngày (14\u201123h).'), '14h-17h')])
def test_contradictions_get_a_precise_repair(change, expected):
    costs = [line('Quảng cáo', 1, 100000, 14, unit='ngày'), line('Giảm giá', 20, None, 14, percent=20)]
    with pytest.raises(OutputRuleError) as error:
        prepare_output('StrategyDecisionV1', real_plan(copy.deepcopy(costs), **change), PAYLOAD)
    assert expected in error.value.rows[0][2]
    output = real_plan(costs, **change)
    prepare_output('StrategyDecisionV1', output, PAYLOAD, last_attempt=True)  # Still wrong: kept, but said openly.
    assert 'Phép tính của hệ thống' in output['handoff']


def test_opening_hours_are_not_a_schedule_conflict():
    assert plan_numbers.outside_window('Quán mở cửa 7h-22h. Đăng bài 14:00-17:00.', (14, 17)) == []


def test_amount_without_a_calculation_is_never_treated_as_known():
    cost = dict(item='Quảng cáo', amount_vnd=3500000, basis='ESTIMATE', necessity='REQUIRED')
    with pytest.raises(OutputRuleError):
        prepare_output('StrategyDecisionV1', real_plan([dict(cost)]), PAYLOAD)
    output = real_plan([dict(cost)])
    prepare_output('StrategyDecisionV1', output, PAYLOAD, last_attempt=True)
    kept = output['plan']['options'][0]
    assert kept['costs'][0]['amount_vnd'] is None and '3.500.000 đ' in kept['costs'][0]['item'] and kept['feasibility'] == 'CONDITIONAL'


def expensive(times):
    count = [0]

    def edit(output):
        count[0] += 1
        if count[0] <= times:
            for cost in output['plan']['options'][0]['costs']:
                cost['calculation'].update(quantity=200)
    return edit


def test_over_budget_plan_is_repaired_once_and_the_turn_completes(monkeypatch, tmp_path):
    wire = LimitWire(StrategyDecisionV1=expensive(1))
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert state.outcome == 'COMPLETE' and wire.names.count('StrategyDecisionV1') == 2
    assert '8.000.000 đ' in wire.requests[wire.names.index('StrategyDecisionV1') + 1]['messages'][-1]['content']


def test_plan_that_stays_over_budget_never_passes(monkeypatch, tmp_path):
    wire = LimitWire(StrategyDecisionV1=expensive(99))
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert state.outcome == 'PARTIAL' and 'Tổng chi đang vượt ngân sách' in state.response
    assert 'CreativeDecisionV1' not in wire.names and state.results[Box.RISK].assessment == 'REVISION_REQUIRED'
    assert len(wire.names) <= 14


# The runtime binds the reviewed proposal

def issue(number, **values):
    return {**dict(id=f'R{number}', category='FINANCIAL', severity='MEDIUM', likelihood='MODERATE', impact='Giảm lãi mỗi ly',
                   affected_agent='strategy', proposal_element='costs', supporting_facts=[], evidence_refs=[],
                   correction='Giới hạn số ly ưu đãi', constraints=[], blocking=False), **values}


def test_revision_with_wrong_owners_reaches_strategy_without_a_repair(monkeypatch, tmp_path):
    def risk(output):
        if wire.names.count('RiskDecisionV1') == 1:
            output.update(verdict='REVISION_REQUIRED', issues=[issue(1, affected_agent='research'), issue(2, affected_agent='cost')],
                          revision=dict(target='strategy', issue_ids=['R1', 'R2', 'R9'], required_correction='Giảm chi'))
    wire = LimitWire(RiskDecisionV1=risk)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert all(r['outcome'] == 'valid' for r in state.telemetry['provider_records'])
    assert wire.names.count('StrategyDecisionV1') == 2 and wire.names.count('RiskDecisionV1') == 2 and state.outcome == 'COMPLETE'


def test_review_that_still_wants_changes_leaves_a_draft_not_an_approval(monkeypatch, tmp_path):
    def risk(output):
        output.update(verdict='REVISION_REQUIRED', issues=[issue(1, blocking=True, severity='HIGH')],
                      revision=dict(target='strategy', issue_ids=['R1'], required_correction='Giảm chi'))
    state, _ = turn(monkeypatch, tmp_path, LimitWire(RiskDecisionV1=risk))
    assert state.outcome == 'PARTIAL' and state.results[Box.CONTENT].text in state.response
    assert 'Không xem phương án này là đã được duyệt' in state.response and 'cần điều chỉnh' in state.response


def test_any_mix_of_review_fields_is_accepted_and_never_made_milder(monkeypatch, tmp_path):
    rng = random.Random(23122026)
    order = ['ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS', 'REVISION_REQUIRED', 'INSUFFICIENT_INFORMATION', 'NOT_RECOMMENDED']
    for _ in range(25):
        verdict = rng.choice(order)
        issues = [issue(rng.choice((1, 2)), affected_agent=rng.choice(('research', 'cost', 'strategy', 'content')),
                        severity=rng.choice(('LOW', 'MEDIUM', 'HIGH')), blocking=rng.random() < .3,
                        evidence_refs=rng.choice(([], ['E1'], ['E99']))) for _ in range(rng.randint(0, 3))]
        fields = dict(verdict=verdict, issues=issues,
                      revision=rng.choice((None, dict(target=rng.choice(('strategy', 'risk', 'content')), issue_ids=[rng.choice(('R1', 'R7'))],
                                                      required_correction='Giảm chi phí'))),
                      incomplete_action=rng.choice((None, dict(kind=rng.choice(('PARTIAL', 'ASK_USER', 'SUPPORT', 'REASSESS', 'DELIVER')), message='', requests=[]))),
                      missing_information=rng.choice(([], ['Lịch làm của nhân viên'])), unsupported_claims=rng.choice(([], ['Khách sẽ quay lại'])),
                      constraints=rng.choice(([], [dict(constraint='Ngân sách', status='FAIL', explanation='Có thể vượt')])),
                      addressed_issue_ids=rng.choice(([], ['R1'])))
        state, _ = turn(monkeypatch, tmp_path, LimitWire(RiskDecisionV1=lambda o, f=fields: o.update(copy.deepcopy(f))))
        assert not [e for e in state.events if e.kind == 'AGENT_FAILED'], fields
        final = state.results[Box.RISK].assessment
        if final in order[:2]:
            assert verdict in order[:2] and order.index(final) >= order.index(verdict), fields
            assert not any(i['blocking'] for i in issues) and not fields['missing_information'], fields


# Research

def test_missing_double_and_unknown_assessments_are_completed_as_weak(monkeypatch, tmp_path):
    def research(output):
        rows = output['evidence_assessments']
        output['evidence_assessments'] = [rows[0], rows[0], {**rows[0], 'evidence_id': 'E99'}]
        output['findings'][0]['evidence_refs'] = ['E1', 'E99']
    state, _ = turn(monkeypatch, tmp_path, LimitWire(ResearchReport=research))
    rows = [r for r in state.telemetry['provider_records'] if r['schema'] == 'ResearchReport']
    report = state.results[Box.RESEARCH].research
    assert [r['outcome'] for r in rows] == ['valid'] and rows[0]['schema_mode'] == 'best-effort'
    assert [a.evidence_id for a in report.evidence_assessments] == list(state.evidence)
    assert {a.relevance for a in report.evidence_assessments[1:]} == {'WEAK'} and report.findings[0].evidence_refs == ['E1']


def test_sources_are_not_listed_when_nobody_assessed_them(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(fail={'ResearchReport': 9}))
    assert state.evidence and 'Nguồn:\n' not in state.response and 'AI đã tìm được 9 nguồn nhưng chưa tổng hợp được' in state.response


# Bounded requests

def test_unfinished_answer_does_not_use_up_the_semantic_repair(monkeypatch, tmp_path):
    wire = LimitWire(fail={'CreativeDecisionV1': 1}, CreativeDecisionV1=lambda o: wire.names.count('CreativeDecisionV1') == 2 and o.update(plan=None))
    state, _ = turn(monkeypatch, tmp_path, wire)
    rows = [r['outcome'] for r in state.telemetry['provider_records'] if r['schema'] == 'CreativeDecisionV1']
    assert rows == ['provider_error', 'invalid_output', 'valid'] and state.outcome == 'COMPLETE'


@pytest.mark.parametrize('category,requests', [('network', 2), ('server', 2), ('rate_limit', 1), ('authentication', 1)])
def test_only_a_lost_answer_is_requested_again(monkeypatch, tmp_path, category, requests):
    class Broken(LimitWire):
        def __call__(self, url, key, body):
            if 'tavily' not in url and body['response_format']['json_schema']['name'] == 'CreativeDecisionV1':
                self.names.append('CreativeDecisionV1')
                raise ProviderError('External API failed', category=category)
            return super().__call__(url, key, body)
    wire = Broken()
    turn(monkeypatch, tmp_path, wire)
    assert wire.names.count('CreativeDecisionV1') == requests


# Questions

def test_owner_is_not_asked_for_forecasts():
    forecasts = ['Chi phí chính xác cho quảng cáo Facebook/Instagram (CPC, CPM)', 'Tỷ lệ chuyển đổi dự kiến từ quảng cáo sang lượt ghé quán',
                 'Mức giảm giá tối ưu để thu hút khách mà không làm giảm lợi nhuận quá mức']
    known = ['Chi phí giấy phép phát tờ rơi', 'Giá vốn mỗi ly', 'Doanh thu buổi tối']
    assert all(map(is_forecast, forecasts)) and not any(map(is_forecast, known)) and len(questions_for([], known)) == 3


def test_forecasts_are_listed_to_measure_and_do_not_stop_the_turn(monkeypatch, tmp_path):
    def strategy(output):
        output['plan']['unknowns'] = ['Tỷ lệ chuyển đổi từ quảng cáo sang khách ghé quán và chi phí mỗi khách']
    wire = LimitWire(StrategyDecisionV1=strategy)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names[-1] == 'CreativeDecisionV1' and 'Cần đo trong lúc chạy thử' in state.response and not state.product.get('questions')


# Script

def test_three_full_runs_continue_after_a_failure_and_report_the_rate(script, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(GroqPacer, 'window', 0.0)  # Stub answers are instant; real runs are spread over minutes.
    post, calls = real_api(script)
    creative = [0]

    def flaky(url, key, body):
        if 'tavily' not in url and body['response_format']['json_schema']['name'] == 'CreativeDecisionV1':
            creative[0] += 1
            if creative[0] <= 2:
                raise generation_error()
        return post(url, key, body)
    out = tmp_path / 'three'
    assert script.main(['full', '--runs', '3', '--output', str(out), '--confirm-paid'], real_post=flaky) == 1
    result = json.loads((out / 'results.json').read_text(encoding='utf-8'))
    assert [r['five'] for r in result['runs']] == [False, True, True] and result['searches'] == 9
    assert all((out / f'run-{n}' / 'trace-turn-1.json').exists() for n in (1, 2, 3))
    assert 'Đủ 5 agent: 2/3 lượt chạy' in (out / 'REPORT_DATA.md').read_text(encoding='utf-8')


def test_total_cap_and_key_problems_stop_the_series(script, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(script, 'TOTAL_VND', 1500)
    post, _ = real_api(script)
    assert script.main(['full', '--runs', '3', '--output', str(tmp_path / 'cap'), '--confirm-paid'], real_post=post) == 1
    result = json.loads((tmp_path / 'cap' / 'results.json').read_text(encoding='utf-8'))
    assert result['runs_asked'] == 3 and [r['five'] for r in result['runs']] == [True]

    def limited(url, key, body):
        raise ProviderError('External API failed: rate_limit', category='rate_limit', status=429)
    assert script.main(['full', '--runs', '3', '--output', str(tmp_path / '429'), '--confirm-paid'], real_post=limited) == 1
    assert len(json.loads((tmp_path / '429' / 'results.json').read_text(encoding='utf-8'))['runs']) == 1


def test_recorded_answers_are_replayed_without_any_request(script, tmp_path):  # noqa: F811
    post, _ = real_api(script)
    source, out = tmp_path / 'real', tmp_path / 'replay'
    assert script.main(['full', '--output', str(source), '--confirm-paid'], real_post=post) == 0
    trace = json.loads((source / 'trace-turn-1.json').read_text(encoding='utf-8'))
    # A trace of the older version: the review was rejected for its owner and only raw_decision was kept.
    risk = next(r for r in trace['telemetry']['provider_records'] if r['schema'] == 'RiskDecisionV1')
    raw = {**risk.pop('model_output'), 'verdict': 'REVISION_REQUIRED', 'issues': [issue(1, affected_agent='research')],
           'revision': dict(target='strategy', issue_ids=['R1'], required_correction='Giảm chi')}
    risk.update(outcome='invalid_output', raw_decision=raw)
    (source / 'trace-turn-1.json').write_text(json.dumps(trace, ensure_ascii=False), encoding='utf-8')

    def forbidden(*args):
        raise AssertionError('Replay never sends a request')
    assert script.main(['replay', '--from', str(source), '--output', str(out)], real_post=forbidden) == 0
    answers = json.loads((out / 'results.json').read_text(encoding='utf-8'))['replays'][0]['answers']
    assert {a['schema'] for a in answers} == set(script.TARGETS)
    assert next(a for a in answers if a['schema'] == 'RiskDecisionV1')['before'] == 'invalid_output'
    assert all(a['now'] == 'valid' for a in answers)


def test_experiment_wire_and_modes_are_unchanged(monkeypatch):
    from marketing_team.providers import GroqProvider
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    assert GroqProvider().schema_modes.get('ResearchReport') is None and not GroqProvider().product_rules
    assert app_live_setup()[0].schema_modes['ResearchReport'] == 'best-effort'


# The revision loop at real sizes

def long_review(wire, rounds=1):
    text = 'Chi phí ưu đãi có thể vượt phần dự kiến nếu khách tăng nhanh trong khung giờ chiều. ' * 3

    def risk(output):
        if wire.names.count('RiskDecisionV1') <= rounds:
            output.update(verdict='REVISION_REQUIRED', handoff=text * 3,
                          issues=[issue(n, affected_agent='cost', impact=text, correction=text, supporting_facts=[text]) for n in range(6)],
                          revision=dict(target='strategy', issue_ids=['R1'], required_correction=text))
    return risk


@pytest.mark.parametrize('limit,configured', [(HIGH, '8000'), (None, '')])
def test_long_revision_loop_reaches_creative(monkeypatch, tmp_path, limit, configured):
    """Also when Groq never reports a limit and none is configured: the fallback may slow a turn, not end it."""
    wire = LimitWire(limit)
    wire.edits['RiskDecisionV1'] = long_review(wire)
    state, _ = turn(monkeypatch, tmp_path, wire, tpm=configured)
    assert not [e for e in state.events if e.kind == 'AGENT_FAILED']
    assert wire.names[-5:] == ['StrategyDecisionV1', 'RiskDecisionV1'] * 2 + ['CreativeDecisionV1'] and state.outcome == 'COMPLETE'
    revision = json.loads(wire.requests[-3]['messages'][1]['content'])['revision_context'][0]
    assert len(revision['review']['issues']) == 6 and revision['previous_result']['costs']


def test_a_configured_low_limit_still_refuses_what_cannot_fit(monkeypatch, tmp_path):
    wire = LimitWire(None)
    wire.edits['RiskDecisionV1'] = long_review(wire)
    state, _ = turn(monkeypatch, tmp_path, wire, tpm='8000')
    assert state.outcome == 'PARTIAL' and any(e.detail == 'PacingStop' for e in state.events)


def test_one_response_without_headers_keeps_the_reported_limit():
    pacer = GroqPacer(8000)
    pacer.limit({'x-ratelimit-limit-tokens': 250000})
    assert pacer.fit_completion({'x': 'a' * 60000}, 8000, {}) == 8000 and pacer.wait_needed(26000, 100.0, {}) == 0


def test_replay_uses_the_recorded_limit_through_a_revision(script, tmp_path):  # noqa: F811
    post, calls = real_api(script)
    reviews = [0]

    def revising(url, key, body):
        data = post(url, key, body)
        if calls[-1] == 'RiskDecisionV1':
            reviews[0] += 1
            message = data['choices'][0]['message']
            output = json.loads(message['content'])
            wire = type('W', (), {'names': ['RiskDecisionV1'] * reviews[0]})
            long_review(wire)(output)
            message['content'] = json.dumps(output, ensure_ascii=False)
        return data
    source, out = tmp_path / 'real', tmp_path / 'replay'
    assert script.main(['full', '--output', str(source), '--confirm-paid'], real_post=revising) == 0
    assert script.main(['replay', '--from', str(source), '--output', str(out)]) == 0
    replay = json.loads((out / 'results.json').read_text(encoding='utf-8'))['replays'][0]
    assert replay['finished'] == script.FIVE and replay['outcome'] == 'COMPLETE' and not replay['agent_failed']
    assert [a['schema'] for a in replay['answers']].count('RiskDecisionV1') == 2
