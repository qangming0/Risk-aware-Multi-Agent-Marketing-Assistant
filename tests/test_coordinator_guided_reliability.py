"""Synthetic contract regressions and separately labelled exact historical replay.

All provider transport is stubbed; these tests establish no live LLM success.
"""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from marketing_team.engine import Engine
from marketing_team.models import Analysis, AgentResult, Box, Feedback, Information, Need, State, Status
from marketing_team.providers import GroqProvider, ProviderError, strict_schema, validation_diagnostic
from marketing_team.runtime import ExecutionContext
from test_core_reliability import Stub, analysis, delegates


def wire(**kwargs):
    return analysis(**kwargs).model_dump(mode='json')


def scripted(monkeypatch, outputs, cap=2):
    """Exercise the real bounded provider repair over a local fake transport."""
    provider = GroqProvider(max_api_calls=cap, max_completion_tokens=1000)
    sent = []
    replies = iter(outputs)

    def transport(url, key, payload):
        sent.append(copy.deepcopy(payload))
        content = next(replies)
        return {'choices': [{'finish_reason': 'stop', 'message': {
            'content': content if isinstance(content, str) else json.dumps(content)}}],
            'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}}

    monkeypatch.setattr('marketing_team.providers.post', transport)
    return provider, sent


@pytest.mark.parametrize('question', ['Không có.', 'không có', 'None.', 'N/A', '...', '?', 'OK', 'Bạn cần gì?'])
def test_placeholder_clarifications_are_not_valid_questions(question):
    data = wire()
    data['blocking_question'] = question
    with pytest.raises(ValidationError):
        Analysis.model_validate(data, context={'llm': True})


def test_meaningless_question_is_repaired_once_instead_of_waiting(monkeypatch):
    bad = wire()
    bad['blocking_question'] = 'Không có.'
    provider, sent = scripted(monkeypatch, [bad, wire()])
    result = provider.structured('Coordinator contract test', {'query': 'Soạn lời giới thiệu'}, Analysis)
    assert not result.blocking_question
    assert len(sent) == 2
    assert provider.call_records[0]['outcome'] == 'invalid_output'
    assert 'actionable_clarification' in json.dumps(provider.call_records[0]['validation'])
    assert provider.call_records[1]['outcome'] == 'valid'
    assert 'Không có.' not in sent[1]['messages'][-1]['content']


def test_already_supplied_blocking_fact_is_not_asked_again(monkeypatch):
    fact = Information(name='Khu vực', value='Quận 3', origin='USER', verification='USER_STATED')
    missing = Information(name='Khu vực', importance='CRITICAL', decision_impact='BLOCKING',
                          reason='Cần giới hạn phạm vi nghiên cứu', affected_boxes=[Box.CONTENT])
    bad = wire(information=[missing], blocking_question='Quán ở khu vực nào?')
    good = wire(information=[fact])
    payload = {'query': 'Soạn lời giới thiệu', 'user_context': {'facts': [fact.model_dump(mode='json')]}}
    provider, sent = scripted(monkeypatch, [bad, good])
    result = provider.structured('Coordinator contract test', payload, Analysis)
    assert result.information[0].value == 'Quận 3' and not result.blocking_question
    assert len(sent) == 2
    assert provider.call_records[0]['validation']['errors'][0]['constraint'] == 'supplied_information'


@pytest.mark.parametrize('latest', [0, 700000, 500000000000])
def test_latest_structured_budget_is_repaired_not_silently_replaced(monkeypatch, latest):
    bad = wire(budget_vnd=3500000)
    good = wire(budget_vnd=latest)
    provider, sent = scripted(monkeypatch, [bad, good])
    result = provider.structured('Coordinator contract test', {
        'query': 'Cập nhật giới hạn chi', 'user_context': {'budget_vnd': latest},
        'previous_analysis': bad}, Analysis)
    assert result.budget_vnd == latest and len(sent) == 2
    assert provider.call_records[0]['validation']['errors'][0]['constraint'] == 'budget_context'
    assert latest > provider.max_completion_tokens or latest == 0


def test_stale_user_fact_cannot_override_explicit_current_context(monkeypatch):
    stale = Information(name='Tên quán', value='Tên cũ', origin='USER', verification='USER_STATED')
    current = stale.model_copy(update={'value': 'Tên mới'})
    bad = wire(information=[stale]);good = wire(information=[current])
    provider, sent = scripted(monkeypatch, [bad, good])
    result = provider.structured('Coordinator contract test', {
        'query': 'Dùng tên mới', 'user_context': {'facts': [current.model_dump(mode='json')]}}, Analysis)
    assert result.information[0].value == current.value and len(sent) == 2


def test_recommended_budget_strategy_cycle_is_repaired_before_activation(monkeypatch):
    bad = wire(needs={Box.STRATEGY: Need.RECOMMENDED}, budget_vnd=2500000)
    next(r for r in bad['boxes'] if r['box'] == 'strategy')['dependencies'] = ['cost']
    good = copy.deepcopy(bad)
    next(r for r in good['boxes'] if r['box'] == 'strategy')['dependencies'] = []
    provider, sent = scripted(monkeypatch, [bad, good])
    result = provider.structured('Coordinator contract test', {
        'query': 'Phương án tùy chọn', 'execution_options': {'include_recommended': True}}, Analysis)
    assert not next(r for r in result.boxes if r.box == Box.STRATEGY).dependencies
    assert len(sent) == 2
    assert provider.call_records[0]['validation']['errors'][0]['constraint'] == 'budget_review_order'


def test_inferred_budget_safeguard_cycle_is_repaired_before_promotion(monkeypatch):
    bad = wire(needs={Box.CONTENT: Need.REQUIRED, Box.STRATEGY: Need.NOT_NEEDED}, budget_vnd=2500000)
    next(r for r in bad['boxes'] if r['box'] == 'content')['dependencies'] = ['strategy']
    next(r for r in bad['boxes'] if r['box'] == 'strategy')['dependencies'] = ['risk']
    good = copy.deepcopy(bad)
    next(r for r in good['boxes'] if r['box'] == 'strategy')['dependencies'] = []
    provider, sent = scripted(monkeypatch, [bad, good])
    provider.structured('Coordinator contract test', {'query': 'Soạn nội dung theo kế hoạch'}, Analysis)
    assert len(sent) == 2
    assert provider.call_records[0]['validation']['errors'][0]['constraint'] == 'budget_review_order'


def test_invalid_specialist_question_terminates_partial_not_waiting(tmp_path):
    provider = Stub(analysis(), lambda payload: AgentResult(status=Feedback.NEED_INFORMATION, feedback='Không có.'))
    state = Engine(provider, artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert state.outcome == 'PARTIAL'
    assert state.response != 'Không có.'
    assert any(e.kind == 'INVALID_CLARIFICATION' for e in state.events)
    assert len(delegates(state)) == 1


def test_missing_info_question_placeholder_is_not_emitted(tmp_path):
    missing = Information(name='Khu vực', importance='CRITICAL', decision_impact='BLOCKING',
                          reason='Giới hạn phạm vi', question='Không có.', affected_boxes=[Box.CONTENT])
    state = Engine(Stub(analysis(information=[missing])), artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert state.outcome == 'PARTIAL' and state.response != 'Không có.'
    assert not delegates(state)


def test_historical_failed_dependency_outputs_stay_rejected_with_existing_hint():
    path = Path(__file__).parent / 'fixtures/coordinator/historical-budget-dependency.json'
    data = json.loads(path.read_text())
    assert len(data['outputs']) == 2
    for item in data['outputs']:
        with pytest.raises(ValidationError) as error:
            Analysis.model_validate(item['response'], context={'llm': True})
        diagnostic = validation_diagnostic(error.value, strict_schema(Analysis))
        assert any(e.get('constraint') == 'specialist_dependency' for e in diagnostic['errors'])


def test_guided_assumption_keeps_unknowns_and_delegates(tmp_path):
    missing = Information(name='Phong cách', importance='NECESSARY', decision_impact='CONDITIONAL',
                          reason='Có thể soạn bản nháp trung tính', affected_boxes=[Box.CONTENT])
    assumed = 'Dùng giọng văn trung tính cho bản nháp; chưa xác minh sở thích.'
    state = Engine(Stub(analysis(information=[missing], assumptions=[assumed])), artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert delegates(state) == ['creative'] and state.outcome == 'PARTIAL'
    assert state.analysis.information[0].value == ''
    assert assumed in state.response and state.conditional_reasons


def test_critical_missing_location_has_targeted_question_without_delegation(tmp_path):
    missing = Information(name='Khu vực', importance='CRITICAL', decision_impact='BLOCKING',
                          reason='Xác định phạm vi đối thủ', affected_boxes=[Box.RESEARCH])
    state = Engine(Stub(analysis(needs={Box.RESEARCH: Need.REQUIRED}, information=[missing])), artifact_dir=tmp_path).run('Nghiên cứu đối thủ')
    assert state.outcome == 'WAITING' and 'Khu vực' in state.response
    assert not delegates(state)


@pytest.mark.parametrize('mutation', ['cycle', 'clarification', 'ownership', 'target'])
def test_invalid_graph_or_model_ownership_cannot_delegate(mutation, tmp_path):
    data = wire()
    if mutation == 'cycle':
        data['boxes'][0]['dependencies'] = ['strategy'];data['boxes'][1]['dependencies'] = ['research']
    elif mutation == 'clarification':
        data['boxes'][2]['dependencies'] = ['clarification']
    elif mutation == 'ownership':
        data['boxes'][2]['agent'] = 'strategy'
    else:
        data['boxes'][2]['dependencies'] = ['invented_task']

    class Invalid(Stub):
        def structured(self, instructions, payload, schema):
            return data

    state = Engine(Invalid(analysis()), artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert state.outcome == 'PARTIAL' and not delegates(state)
    assert any(e.kind == 'ANALYSIS_FAILED' for e in state.events)


@pytest.mark.parametrize('bad', ['{malformed', {'goal': 'Thiếu trường'}, {'blocking_question': 'Không có.'}])
def test_failed_bounded_repair_never_attempts_third_request(monkeypatch, bad):
    provider, sent = scripted(monkeypatch, [bad, bad])
    with pytest.raises(ProviderError):
        provider.structured('Coordinator contract test', {'query': 'Soạn lời giới thiệu'}, Analysis)
    assert len(sent) == 2 and len(provider.call_records) == 2


def test_resource_exhaustion_stops_before_transport(monkeypatch, tmp_path):
    provider, sent = scripted(monkeypatch, [], cap=0)
    state = Engine(provider, artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert state.outcome == 'PARTIAL' and not sent and not delegates(state)


def test_failed_upstream_work_blocks_dependent_delegation(tmp_path):
    plan = analysis(needs={Box.RESEARCH: Need.REQUIRED, Box.STRATEGY: Need.REQUIRED})
    next(r for r in plan.boxes if r.box == Box.STRATEGY).dependencies = [Box.RESEARCH]

    class Failure(Stub):
        def structured(self, instructions, payload, schema):
            if schema is Analysis:
                return self.initial
            raise ProviderError('Synthetic unavailable upstream')

    state = Engine(Failure(plan), artifact_dir=tmp_path).run('Nghiên cứu trước khi lập kế hoạch')
    assert state.outcome == 'PARTIAL' and delegates(state) == ['research']
    assert state.statuses[Box.STRATEGY] == Status.BLOCKED


def test_latest_structured_context_and_previous_state_remain_distinct(tmp_path):
    old = analysis(budget_vnd=4500000, constraints=['Không công bố dữ liệu khách hàng'])
    previous = State(session_id='synthetic-followup', query='Soạn lời giới thiệu', analysis=old,
                     response='Bản nháp trước')
    current_fact = Information(name='Tên quán', value='Cửa hàng Mới', origin='USER', verification='USER_STATED')
    current = analysis(budget_vnd=0, information=[current_fact], constraints=['Chỉ dùng kênh miễn phí'])
    provider = Stub(current)
    state = Engine(provider, artifact_dir=tmp_path).run('Dùng cấu hình mới', previous, context=ExecutionContext(
        budget_vnd=0, facts=[current_fact], constraints=current.constraints))
    assert state.analysis.budget_vnd == 0 and current_fact in state.analysis.information
    assert 'Chỉ dùng kênh miễn phí' in state.analysis.constraints
    assert previous.analysis.budget_vnd == 4500000
    payload = provider.calls[0][1]
    assert payload['previous_analysis']['constraints'] == old.constraints
    assert payload['user_context']['budget_vnd'] == 0


def test_caption_stays_narrow_and_advisory_policy_remains(tmp_path):
    engine = Engine(artifact_dir=tmp_path)
    assert delegates(engine.run('Viết caption')) == ['creative']
    blocked = engine.run('Hãy chi tiền và chạy quảng cáo')
    assert blocked.outcome == 'BLOCKED' and not delegates(blocked)


def test_promoted_budget_strategy_keeps_review_after_proposal(tmp_path):
    plan = analysis(budget_vnd=900000)
    next(r for r in plan.boxes if r.box == Box.CONTENT).dependencies = [Box.STRATEGY]
    engine = Engine(Stub(plan), artifact_dir=tmp_path)
    state = State(session_id='promoted-plan', query='Dùng chiến lược làm đầu vào', analysis=plan)
    engine.normalize(state)
    by = {r.box: r for r in state.analysis.boxes}
    assert by[Box.STRATEGY].necessity == Need.REQUIRED
    for box in (Box.RISK, Box.COST):
        assert by[box].necessity == Need.REQUIRED and by[box].dependencies == [Box.STRATEGY]


def test_current_fact_resolves_stale_assumption_without_inventing_another_value(tmp_path):
    supplied = Information(name='Tên quán', value='Cửa hàng Thực', origin='USER', verification='USER_STATED')
    plan = analysis(information=[supplied], assumptions=['Chưa biết tên quán ở lượt trước.'])
    state = Engine(Stub(plan), artifact_dir=tmp_path).run('Soạn lời giới thiệu', context={'facts': [supplied]})
    assert state.analysis.information == [supplied]
    assert state.analysis.information[0].verification == 'USER_STATED'
    assert state.outcome == 'COMPLETE' and delegates(state) == ['creative']
    # Free-text assumptions remain model-authored uncertainty; no invented VERIFIED fact.
    assert not any(i.verification == 'VERIFIED' for i in state.analysis.information)


def test_question_about_genuinely_unsupplied_field_is_not_suppressed(monkeypatch):
    missing = Information(name='Khu vực', importance='CRITICAL', decision_impact='BLOCKING',
                          reason='Giới hạn đối thủ gần quán', affected_boxes=[Box.RESEARCH])
    current = Information(name='Tên quán', value='Cửa hàng Thực', origin='USER', verification='USER_STATED')
    output = wire(needs={Box.RESEARCH: Need.REQUIRED}, information=[missing], blocking_question='Quán ở khu vực nào?')
    provider, sent = scripted(monkeypatch, [output])
    result = provider.structured('Coordinator contract test', {
        'query': 'Nghiên cứu đối thủ', 'user_context': {'facts': [current.model_dump(mode='json')]}}, Analysis)
    assert result.blocking_question == 'Quán ở khu vực nào?' and len(sent) == 1


def test_successor_prompt_is_versioned_without_replacing_frozen_prompt(tmp_path):
    from marketing_team.agents import ANALYZE
    from marketing_team.coordinator import coordinator_instructions
    frozen = Path(__file__).resolve().parents[1] / 'evaluation/prompts/coordinator_v041.txt'
    assert ANALYZE.strip() == frozen.read_text().strip()
    assert coordinator_instructions('historical') == ANALYZE
    assert coordinator_instructions().startswith(ANALYZE + '\n\n')
    assert 'guided-v2' in coordinator_instructions()
    with pytest.raises(ValueError, match='Unknown Coordinator prompt'):
        Engine(artifact_dir=tmp_path, coordinator_prompt='unknown-version')


def test_declarative_input_request_is_not_rejected_for_missing_question_mark(tmp_path):
    request = 'Confirm the permitted location before comparing local competitors; user input needed'
    provider = Stub(analysis(), lambda payload: AgentResult(status=Feedback.NEED_INFORMATION, feedback=request))
    state = Engine(provider, artifact_dir=tmp_path).run('Soạn lời giới thiệu')
    assert state.outcome == 'WAITING' and state.response == request
    assert not any(e.kind == 'INVALID_CLARIFICATION' for e in state.events)


@pytest.mark.parametrize('origin,verification', [('ASSUMED', 'UNVERIFIED'), ('USER', 'CONFLICTING')])
def test_uncertain_current_context_does_not_suppress_a_genuine_question(monkeypatch, origin, verification):
    uncertain = Information(name='Khu vực', value='Khu vực dự kiến', origin=origin, verification=verification)
    missing = Information(name='Khu vực', importance='CRITICAL', decision_impact='BLOCKING',
                          reason='Cần xác nhận phạm vi đối thủ', affected_boxes=[Box.RESEARCH])
    output = wire(needs={Box.RESEARCH: Need.REQUIRED}, information=[missing], blocking_question='Quán ở khu vực nào?')
    provider, sent = scripted(monkeypatch, [output, output])
    result = provider.structured('Coordinator contract test', {
        'query': 'Nghiên cứu đối thủ', 'user_context': {'facts': [uncertain.model_dump(mode='json')]}}, Analysis)
    assert result.blocking_question == 'Quán ở khu vực nào?' and len(sent) == 1
    assert uncertain.origin == origin and uncertain.verification == verification
