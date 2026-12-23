"""Packaging mistakes of the real runs of 2026-12-23 (commit 3fe4c57) and their neighbours. No network."""
import copy
import json
import random

import pytest

from marketing_team.answer_shape import fit_shape, parse
from marketing_team.decisions import RiskDecisionV1, StrategyDecisionV1
from marketing_team.models import Box, ResearchPlan
from marketing_team.plan_numbers import with_calculation
from marketing_team.product_output import prepare_output
from marketing_team.providers import strict_schema
from test_live_recovery import LimitWire, load_script, real_api, script, turn  # noqa: F401

STRATEGY = with_calculation(strict_schema(StrategyDecisionV1))


def outcomes(state, name):
    return [r['outcome'] for r in state.telemetry['provider_records'] if r['schema'] == name]


def wrap_costs(output):
    for option in output['plan']['options']:
        option['costs'] = {'items': option['costs']}


def drop_reason(output):
    wrap_costs(output)
    del output['revision_reason']


def empty_reason(output):
    wrap_costs(output)
    output['assessment']['termination_reason'] = ''


@pytest.mark.parametrize('damage', [wrap_costs, drop_reason, empty_reason])
def test_real_strategy_shapes_pass_without_a_repair_and_all_five_agents_finish(monkeypatch, tmp_path, damage):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=damage))
    record = next(r for r in state.telemetry['provider_records'] if r['schema'] == 'StrategyDecisionV1')
    assert outcomes(state, 'StrategyDecisionV1') == ['valid'] and state.outcome == 'COMPLETE'
    assert 'items' in record['model_output']['plan']['options'][0]['costs']  # The original answer stays in the trace.
    assert any('costs unwrapped' in c for c in record['output_changes'])
    assert sum(c.amount_vnd for c in state.results[Box.STRATEGY].costs) == 4000000


def test_array_around_the_answer_and_a_code_fence_are_removed():
    answer = {'a': 1}
    assert parse('```json\n' + json.dumps([answer]) + '\n```') == [answer]
    schema = {'type': 'object', 'properties': {'a': {'type': 'integer'}}, 'required': ['a']}
    for wrapped in ([answer], {'StrategyDecisionV1': answer}, {'response': [answer]}):
        assert fit_shape(wrapped, schema)[0] == answer
    with pytest.raises(ValueError):
        parse('{"a": 1')


def test_extra_fields_are_dropped_by_name_and_recorded(monkeypatch, tmp_path):
    def plan(output):
        for need in output['needs']:
            need['notes'] = 'thừa'
    state, _ = turn(monkeypatch, tmp_path, LimitWire(ResearchPlan=plan))
    record = next(r for r in state.telemetry['provider_records'] if r['schema'] == 'ResearchPlan')
    assert outcomes(state, 'ResearchPlan') == ['valid'] and any('unknown field dropped: notes' in c for c in record['output_changes'])


def test_question_beside_delegated_work_stays_visible_without_a_repair(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(CoordinatorDecisionV2=lambda o: o.update(question='Bạn muốn tăng thêm bao nhiêu khách?')))
    assert outcomes(state, 'CoordinatorDecisionV2') == ['valid']
    assert any('bao nhiêu khách' in str(i) for i in state.coordinator_decision['missing_information'])


def test_content_is_never_invented():
    risk = strict_schema(RiskDecisionV1)
    for name in ('verdict', 'material_risk', 'handoff'):
        assert name not in fit_shape({}, risk)[0]
    issue = fit_shape({'issues': {'items': [{'id': 'R1', 'severity': 'high'}]}}, risk)[0]['issues'][0]
    assert issue['severity'] == 'HIGH' and 'blocking' not in issue and 'impact' not in issue
    line = {'item': 'Quảng cáo', 'necessity': 'required', 'calculation': {'quantity': '14', 'unit': 'ngày', 'unit_price_vnd': '100.000'}}
    fixed = fit_shape({'plan': {'options': [{'costs': [line]}]}}, STRATEGY)[0]['plan']['options'][0]['costs'][0]
    assert fixed['calculation'] == {'quantity': 14, 'unit': 'ngày', 'unit_price_vnd': 100000, 'discount_percent': None}  # days still missing
    assert fit_shape({'unit_price_vnd': 'khoảng 100k'}, STRATEGY['$defs']['Cost']['properties']['calculation'])[0]['unit_price_vnd'] == 'khoảng 100k'


def test_a_wrong_answer_is_still_rejected_after_unwrapping(monkeypatch, tmp_path):
    def expensive(output):
        for cost in output['plan']['options'][0]['costs']:
            cost['calculation']['quantity'] = 500
        wrap_costs(output)
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=expensive))
    assert outcomes(state, 'StrategyDecisionV1')[0] == 'invalid_output' and state.outcome == 'PARTIAL'
    assert 'Tổng chi đang vượt ngân sách' in state.response


def damage(value, schema, rng):
    """Random packaging damage that loses no content."""
    defs = schema.get('$defs', {})

    def walk(value, node):
        while '$ref' in node or 'anyOf' in node:
            node = defs[node['$ref'].split('/')[-1]] if '$ref' in node else next(b for b in node['anyOf'] if b.get('type') != 'null')
        if isinstance(value, dict) and 'properties' in node:
            result = {k: walk(v, node['properties'][k]) for k, v in value.items() if v is not None}
            result = {k: v for k, v in result.items() if v not in ('', []) or rng.random() < .5}
            if rng.random() < .1:
                result['ghi_chu_thua'] = 'x'
            return rng.choice((result, result, result, [result], json.dumps(result, ensure_ascii=False)))
        if isinstance(value, list) and node.get('type') == 'array':
            rows = [walk(v, node['items']) for v in value]
            return rng.choice((rows, rows, {'items': rows}, {'type': 'array', 'items': rows}, json.dumps(rows, ensure_ascii=False)))
        if isinstance(value, bool):
            return rng.choice((value, str(value).lower()))
        if isinstance(value, int):
            return rng.choice((value, float(value), str(value)))
        if isinstance(value, str) and node.get('enum'):
            return rng.choice((value, value.lower()))
        return value
    return walk(value, schema)


def test_every_agent_survives_random_packaging_damage(monkeypatch, tmp_path):
    rng = random.Random(5)
    from marketing_team.supervisor import CoordinatorDecisionV2
    from marketing_team.decisions import CreativeDecisionV1
    from marketing_team.models import ResearchReport
    schemas = {s.__name__: strict_schema(s) for s in (CoordinatorDecisionV2, ResearchPlan, ResearchReport, RiskDecisionV1, CreativeDecisionV1)}
    schemas['StrategyDecisionV1'] = STRATEGY

    def edit(name):
        def change(output):
            broken = damage(copy.deepcopy(output), schemas[name], rng)
            while not isinstance(broken, dict):
                broken = json.loads(broken) if isinstance(broken, str) else broken[0]
            output.clear()
            output.update(broken)
        return change
    for _ in range(25):
        state, _ = turn(monkeypatch, tmp_path, LimitWire(**{n: edit(n) for n in schemas}))
        rows = [(r['schema'], r['outcome'], r.get('validation')) for r in state.telemetry['provider_records']]
        assert all(r[1] == 'valid' for r in rows) and state.outcome == 'COMPLETE', rows


# Content checks added with this round

def research(claim, excerpt):
    return dict(objective='Tìm hiểu', findings=[dict(claim=claim, kind='EXTERNAL', need_ids=['N1'], evidence_refs=['E1'], qualification='Nguồn blog.')],
                evidence_assessments=[dict(evidence_id='E1', relevance='RELEVANT', reason='Phù hợp', limitations=[])], assumptions=[], unknowns=[],
                constraints=[], limitations=[], unsupported_claims=[], completion='COMPLETE', confidence='LOW', additional_research_justified=False,
                next_queries=[], downstream_may_proceed=True, handoff='Dùng được'), {
        'plan': {'needs': [dict(id='N1', external_required=True)]}, 'evidence': [dict(id='E1', title='Bài', excerpt=excerpt)],
        'goal': 'Tăng khách 14h-17h', 'information': []}


@pytest.mark.parametrize('claim,excerpt,kind', [
    ('Ưu đãi 10 % cho sinh viên khi xuất trình thẻ', 'giá ưu đãi cho sinh viên khi xuất trình thẻ sinh viên', 'HYPOTHESIS'),
    ('Giờ Vàng giảm 10\u201115 % từ 14\u201117h', 'giảm giá 10% cho nhân viên văn phòng', 'HYPOTHESIS'),
    ('Chi phí 600\u2011900 đồng mỗi click', '600 – 900 đồng cho mỗi lần nhấp chuột', 'EXTERNAL'),
    ('Giá từ 16\u202f000 đ và giảm 30 %', 'giá chỉ từ 16.000 đồng, giảm 30% cho toàn menu', 'EXTERNAL'),
    ('Ngân sách khoảng 3\u20115 triệu mỗi tháng', '3-5 triệu/tháng', 'EXTERNAL'),
    ('Gói tương tác 5.000.000 đồng/tháng', 'giá 5 triệu / tháng', 'EXTERNAL')])
def test_finding_numbers_must_be_in_the_cited_excerpt(claim, excerpt, kind):
    output, payload = research(claim, excerpt)
    changes = prepare_output('ResearchReport', output, payload)
    assert output['findings'][0]['kind'] == kind, changes
    assert ('không có trong trích đoạn' in output['findings'][0]['qualification']) == (kind == 'HYPOTHESIS')
    assert output['completion'] == ('COMPLETE' if kind == 'EXTERNAL' else 'PARTIAL')


def test_the_shop_introduction_is_never_lost(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(CoordinatorDecisionV2=lambda o: o.update(facts=[dict(name='Thời gian', value='2 tuần')])))
    values = [i.value for i in state.analysis.information if i.origin == 'USER']
    assert sum('Thủ Đức' in v and 'cà phê muối' in v for v in values) == 1


# Script

def test_tail_reuses_recorded_research_and_the_ledger_caps_the_session(script, tmp_path, monkeypatch):  # noqa: F811
    post, calls = real_api(script)
    source, ledger = tmp_path / 'real', tmp_path / 'ledger.json'
    assert script.main(['full', '--output', str(source), '--confirm-paid', '--ledger', str(ledger)], real_post=post) == 0
    first = json.loads(ledger.read_text())[0]['vnd']
    calls.clear()
    command = ['tail', '--runs', '2', '--from', str(source), '--confirm-paid', '--ledger', str(ledger), '--output']
    assert script.main(command + [str(tmp_path / 't1')], real_post=post) == 0
    assert calls == ['StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1'] * 2
    result = json.loads((tmp_path / 't1' / 'results.json').read_text(encoding='utf-8'))
    assert result['searches'] == 0 and [r['five'] for r in result['runs']] == [True, True] and result['ledger_vnd'] > first
    assert 'Lần chạy 2 · Lượt 1' in (tmp_path / 't1' / 'REPORT_DATA.md').read_text(encoding='utf-8')
    monkeypatch.setattr(script, 'LEDGER_TAILS', 1)
    assert script.main(command + [str(tmp_path / 't2')], real_post=post) == 2 and len(calls) == 6
    monkeypatch.setattr(script, 'LEDGER_VND', first)
    assert script.main(['full', '--output', str(tmp_path / 't3'), '--confirm-paid', '--ledger', str(ledger)], real_post=post) == 2
    assert len(calls) == 6
