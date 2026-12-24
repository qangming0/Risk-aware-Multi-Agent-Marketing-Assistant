"""Live answers shaped like Groq's real ones: reformatted facts, overclaims, wrong owners. No network."""
import json

import pytest

from marketing_team.live_config import app_live_setup
from marketing_team.engine import Engine
from marketing_team.models import Box
from marketing_team.product_output import bind_fact, numbers, prepare_output
from marketing_team.providers import create_provider
from test_live_product import Clock, LongWire, SECRET
from test_supervisor_v2 import decision, task

# The message and the fact values below are the ones from the live run of 2026-12-23 (commit 60ff10f).
MESSAGE = """Quán cà phê của tôi ở Thủ Đức, TP.HCM, gần khu đại học, bán chủ lực cà phê muối.
Mục tiêu: tăng khách buổi chiều từ 14h đến 17h.
Thời gian: 2 tuần.
Ngân sách marketing tối đa 5 triệu đồng.
Giá vốn mỗi ly: 12.000 đồng.
Giá bán mỗi ly: 35.000 đồng.
Số khách buổi chiều hiện nay: khoảng 40 khách mỗi ngày.
Sức phục vụ buổi chiều: tối đa 90 khách mỗi ngày.
Kênh hiện có: trang Facebook của quán và một nhân viên viết bài.

Hãy nghiên cứu, lập kế hoạch marketing, đánh giá rủi ro và viết caption cho cà phê muối."""

FIRST = [('Ngân sách', '5,000,000'), ('Giá vốn mỗi ly', '12,000'), ('Giá bán mỗi ly', '35,000'),
         ('Kênh hiện có', 'Facebook page, một nhân viên viết bài'), ('Thời gian', '2 tuần')]
REPAIRED = [('Ngân sách', '5,000,000 VND'), ('Giá vốn', '12,000 VND'), ('Giá bán', '35,000 VND'),
            ('Khách buổi chiều', '40 khách/ngày'), ('Sức phục vụ', '90 khách/ngày'),
            ('Kênh', 'Facebook page và một nhân viên viết bài')]


@pytest.mark.parametrize('name,value,expected', [
    ('Giá vốn', '12,000 VND', '12.000 đồng'), ('Giá bán mỗi ly', '35k', '35.000 đồng'),
    ('Ngân sách', '5,000,000 VND', 'Ngân sách marketing tối đa 5 triệu đồng'),
    ('unit_cost', '12,000 VND', 'Giá vốn mỗi ly: 12.000 đồng'),
    ('Khách hiện tại', '40 khách/ngày', 'khoảng 40 khách mỗi ngày'),
    ('Kênh', 'Facebook page và một nhân viên viết bài', 'trang Facebook của quán và một nhân viên viết bài'),
    ('Vị trí', 'Thủ Đức, TP.HCM', 'Thủ Đức, TP.HCM')])
def test_same_fact_written_differently_is_stored_in_the_users_words(name, value, expected):
    assert bind_fact(name, value, MESSAGE) == expected and expected in MESSAGE


@pytest.mark.parametrize('name,value', [
    ('Giá bán', '53.000 VND'), ('Giá vốn mỗi ly', '120,000 VND'),
    ('Giá bán', '12.000 đồng'),  # A real number from another line is still wrong here.
    ('Số khách buổi chiều', '90 khách/ngày'), ('Lợi nhuận mỗi ly', '23.000 đồng'), ('Ngân sách', '50 triệu'),
    ('Giờ mở cửa', '7h-22h'), ('Tên quán', 'Cà phê Mưa'), ('Khách hàng mục tiêu', 'nhân viên văn phòng cao cấp')])
def test_changed_or_invented_facts_are_rejected(name, value):
    assert bind_fact(name, value, MESSAGE) is None


def test_number_formats_compare_by_value():
    assert numbers('12.000 đồng') == numbers('12,000 VND') == numbers('12k') and numbers('5 triệu') == numbers('5,000,000')
    assert numbers('1,5 triệu') == numbers('1.500.000') and numbers('20%') != numbers('20') and numbers('14:00') == numbers('14h')


class GroqLikeWire(LongWire):
    def __init__(self, coordinator_facts=(FIRST,), **edits):
        super().__init__()
        self.coordinator_facts, self.edits = list(coordinator_facts), edits

    def __call__(self, url, key, body):
        data = super().__call__(url, key, body)
        if 'tavily' in url:
            return data
        name, output = self.names[-1], json.loads(data['choices'][0]['message']['content'])
        if name == 'CoordinatorDecisionV2':
            facts = self.coordinator_facts[min(self.names.count(name), len(self.coordinator_facts)) - 1]
            output['facts'] = [dict(name=n, value=v) for n, v in facts]
        if name in self.edits:
            self.edits[name](output)
        data['choices'][0]['message']['content'] = json.dumps(output, ensure_ascii=False)
        return data


def run(monkeypatch, tmp_path, wire, query=MESSAGE, previous=None):
    for name, value in {'LLM_PROVIDER': 'groq', 'IMAGE_PROVIDER': 'none', 'GROQ_API_KEY': SECRET,
                        'TAVILY_API_KEY': 'tvly-' + SECRET}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('GROQ_TPM', raising=False)
    clock = Clock()
    monkeypatch.setattr('marketing_team.providers.post', wire)
    provider, _, kwargs = app_live_setup(clock=clock, sleep=clock.sleep)
    return Engine(provider, artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', **kwargs).run(query, previous)


def facts_of(state):
    return {i.name: i.value for i in state.analysis.information if i.origin == 'USER'}


@pytest.mark.parametrize('facts', [FIRST, REPAIRED])
def test_facts_from_the_failed_live_run_now_reach_all_five_agents(monkeypatch, tmp_path, facts):
    wire = GroqLikeWire([facts])
    state = run(monkeypatch, tmp_path, wire)
    assert wire.names == ['CoordinatorDecisionV2', 'ResearchPlan', 'ResearchReport', 'StrategyDecisionV1',
                          'RiskDecisionV1', 'CreativeDecisionV1']
    assert state.outcome == 'COMPLETE' and all(value in MESSAGE for value in facts_of(state).values())
    assert {'12.000 đồng', '35.000 đồng', 'khoảng 40 khách mỗi ngày', 'tối đa 90 khách mỗi ngày'} <= set(facts_of(state).values())
    record = state.telemetry['provider_records'][0]
    assert record['output_changes'] and record['model_output']['facts'][0]['value'] == facts[0][1]


def test_changed_price_gets_a_precise_repair_and_never_reaches_the_plan(monkeypatch, tmp_path):
    wrong = [('Giá vốn mỗi ly', '12,000 VND'), ('Giá bán mỗi ly', '53,000 VND')]
    wire = GroqLikeWire([wrong, wrong])
    state = run(monkeypatch, tmp_path, wire)
    first = state.telemetry['provider_records'][0]
    assert first['outcome'] == 'invalid_output' and first['validation']['errors'][0]['path'] == ['facts', 1, 'value']
    repair = wire.requests[1]['messages'][-1]['content']
    assert 'facts[1].value' in repair and 'facts[0]' not in repair and '53' not in repair
    assert facts_of(state)['Giá bán mỗi ly'] == '35.000 đồng'
    assert not any('53' in json.dumps(r['messages'], ensure_ascii=False) and '53,000' in json.dumps(r['messages'], ensure_ascii=False)
                   for r in wire.requests)


def test_groq_style_overclaims_are_lowered_not_rejected(monkeypatch, tmp_path):
    def research(o):
        o.update(completion='COMPLETE', unknowns=['Chưa có số liệu riêng cho Thủ Đức'], downstream_may_proceed=False)

    def strategy(o):
        o['assessment'].update(sufficiency='SUFFICIENT', confidence='MEDIUM', issues=['Chưa kiểm chứng hiệu quả'])
        o['plan']['options'][0]['costs'][0]['basis'] = 'USER_STATED'

    def creative(o):
        o['draft'].update(text='Chiều nay ghé quán gần khu đại học, thử một ly cà phê muối nhé!', placeholders=[], claims=[
            dict(text='chiều nay ghé quán  gần khu đại học', kind='USER_FACT', fact_name='Địa điểm', evidence_refs=[], qualification='Người dùng nêu'),
            dict(text='[Tên quán]', kind='PLACEHOLDER', fact_name=None, evidence_refs=[], qualification='Chưa có')])
        o['assessment']['issues'] = ['Cần tên quán']
        o['action'] = dict(kind='DELIVER', message='', requests=[])
    wire = GroqLikeWire(ResearchReport=research, StrategyDecisionV1=strategy, CreativeDecisionV1=creative)
    state = run(monkeypatch, tmp_path, wire)
    records = state.telemetry['provider_records']
    assert [r['outcome'] for r in records] == ['valid'] * len(records), [r.get('validation') for r in records]
    assert state.outcome == 'PARTIAL'  # Lowered claims never become a complete answer.
    assert state.results[Box.RESEARCH].research.completion == 'PARTIAL'
    assert state.results[Box.STRATEGY].costs[0].basis == 'ESTIMATE'
    assert 'Chiều nay ghé quán gần khu đại học' in state.results[Box.CONTENT].text


def test_review_with_open_gaps_asks_then_still_drafts_after_the_answer(monkeypatch, tmp_path):
    def risk(o):
        o.update(verdict='ACCEPTABLE_WITH_CONDITIONS', missing_information=['Chi phí giấy phép phát tờ rơi'])
    first = run(monkeypatch, tmp_path, GroqLikeWire(RiskDecisionV1=risk))
    assert first.outcome == 'WAITING' and first.product['questions'] == ['Bạn có thông tin về chi phí giấy phép phát tờ rơi không?']
    wire = GroqLikeWire(RiskDecisionV1=risk)
    second = run(monkeypatch, tmp_path, wire, 'Tôi chưa có số liệu này.', first)
    assert 'CreativeDecisionV1' in wire.names and second.outcome == 'PARTIAL'
    assert any('giấy phép' in item for item in second.product['unconfirmed'])


def test_revision_sent_to_the_reviewer_itself_goes_to_strategy(monkeypatch, tmp_path):
    def risk(o):
        if wire.names.count('RiskDecisionV1') > 1:
            return
        o['issues'][0].update(affected_agent='cost', blocking=True, severity='HIGH')
        o.update(verdict='REVISION_REQUIRED', revision=dict(target='cost', issue_ids=['R1'], required_correction='Giảm khoản thử nghiệm'))
    wire = GroqLikeWire(RiskDecisionV1=risk)
    state = run(monkeypatch, tmp_path, wire)
    assert wire.names.count('StrategyDecisionV1') == 2 and wire.names[-1] == 'CreativeDecisionV1' and state.outcome == 'COMPLETE'


def test_every_failed_rule_has_an_instruction(monkeypatch, tmp_path):
    def strategy(o):
        o['risks'] = [dict(level='LOW', issue='-', mitigation='')]
    wire = GroqLikeWire(StrategyDecisionV1=strategy)
    state = run(monkeypatch, tmp_path, wire)
    bad = [r for r in state.telemetry['provider_records'] if r['schema'] == 'StrategyDecisionV1'][0]
    assert 'meaningful issue' in bad['validation']['errors'][0]['repair_instruction']


def test_failure_message_does_not_ask_for_what_the_user_gave(monkeypatch, tmp_path):
    def broken(o):
        o['tasks'] = []  # DELEGATE without work: nothing here may choose the work instead.
    state = run(monkeypatch, tmp_path, GroqLikeWire(CoordinatorDecisionV2=broken))
    assert state.outcome == 'PARTIAL' and 'ngân sách' not in state.response and 'không phải do thông tin bạn đưa' in state.response


def test_rules_are_off_outside_the_app(monkeypatch):
    provider = create_provider('groq')
    assert provider.product_rules is False
    output = decision([task('strategy')], facts=[dict(name='Giá', value='12,000 VND')]).model_dump(mode='json')
    assert prepare_output('CoordinatorDecisionV2', output, {'query': 'Giá: 12.000 đồng'}) and output['facts'][0]['value'] == '12.000 đồng'


def test_quick_second_turn_sees_the_previous_turn_tokens(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    assert app_live_setup()[0].pacer.history is app_live_setup()[0].pacer.history
    assert app_live_setup(clock=Clock())[0].pacer.history == []


def test_a_long_plan_and_review_still_leave_room_for_a_creative_repair(monkeypatch, tmp_path):
    def strategy(o):
        o['handoff'] += ' Kế hoạch hai tuần gồm ưu đãi giờ thấp điểm và bài đăng.' * 10

    def risk(o):
        o['issues'] = [{**o['issues'][0], 'id': f'R{i}', 'impact': 'Chi phí ưu đãi có thể vượt phần dự kiến nếu khách tăng nhanh',
                        'correction': 'Giới hạn 50 suất mỗi ngày và dừng khi hết khoản này'} for i in range(4)]

    def creative(o):
        o['draft']['claims'] = [dict(text='câu 99 không có trong bài', kind='HYPOTHESIS', fact_name=None,
                                     evidence_refs=[], qualification='Giả định')]
    wire = GroqLikeWire([REPAIRED], StrategyDecisionV1=strategy, RiskDecisionV1=risk, CreativeDecisionV1=creative)
    state = run(monkeypatch, tmp_path, wire)
    assert wire.names[-2:] == ['CreativeDecisionV1'] * 2  # The repair was sent, not stopped by the token limit.
    assert all(r['completion_cap'] >= 2300 for r in state.telemetry['provider_records'])
    sent = json.loads(wire.requests[-1]['messages'][1]['content'])['prior_results']
    assert [i['correction'] for i in sent['risk']['review']['issues']] == ['Giới hạn 50 suất mỗi ngày và dừng khi hết khoản này'] * 4


def test_second_review_sees_the_corrections_but_not_the_replaced_plan(monkeypatch, tmp_path):
    def risk(o):
        if wire.names.count('RiskDecisionV1') > 1:
            return
        o['issues'][0].update(blocking=True, severity='HIGH', impact='Chi 4.321.000 đ là quá cao', correction='Bỏ khoản in ấn')
        o.update(verdict='REVISION_REQUIRED', revision=dict(target='strategy', issue_ids=['R1'], required_correction='Bỏ khoản in ấn'))
    wire = GroqLikeWire(RiskDecisionV1=risk)
    monkeypatch.setattr('marketing_team.live_config.GROQ_LOW_TPM', 0)  # A paid key: nothing is trimmed for size.
    state = run(monkeypatch, tmp_path, wire)
    names = [r['response_format']['json_schema']['name'] for r in wire.requests]
    reviews = [json.loads(r['messages'][1]['content']) for r, n in zip(wire.requests, names) if n == 'RiskDecisionV1']
    revised = [json.loads(r['messages'][1]['content']) for r, n in zip(wire.requests, names) if n == 'StrategyDecisionV1'][-1]
    record, = reviews[-1]['revision_context']
    issue, = record['review'].pop('issues')
    assert issue.keys() == {'id', 'proposal_element', 'correction'} and issue['id'] == 'R1' and record['review'] == {}
    assert '4.321.000' not in json.dumps(reviews[-1], ensure_ascii=False) and 'previous_result' not in record
    # Strategy still gets the whole review, and the Engine still knows the earlier issue IDs.
    assert '4.321.000' in json.dumps(revised, ensure_ascii=False) and state.outcome == 'COMPLETE'
    assert state.revision_context[Box.STRATEGY][0]['review']['verdict'] == 'REVISION_REQUIRED'


def test_a_change_the_user_asked_for_still_reaches_the_reviewer():
    from marketing_team.review import earlier_corrections
    record = dict(requester='user', feedback='Giảm ngân sách còn 2 triệu', previous_result={'text': 'x'}, review=None)
    assert earlier_corrections([record]) == [record]


@pytest.mark.parametrize('question,known,expected', [
    ('Giá vốn mỗi ly hiện nay là bao nhiêu?', {'unit_cost'}, True), ('Giá vốn và giá bán mỗi ly là bao nhiêu?', {'unit_cost', 'price'}, True),
    ('Giá vốn mỗi ly chưa rõ', {'unit_cost'}, True), ('Giá vốn mỗi ly hiện nay là bao nhiêu?', {'price'}, False),
    ('Giá vốn và giá bán mỗi ly là bao nhiêu?', {'price'}, False), ('Giá vốn của trà đào là bao nhiêu?', {'unit_cost'}, False),
    ('Giá vốn mỗi ly khi mua sỉ là bao nhiêu?', {'unit_cost'}, False), ('Giá bán buổi tối là bao nhiêu?', {'price'}, False),
    ('Số khách buổi tối là bao nhiêu?', {'unit_cost', 'price'}, False), ('Giá thuê loa là bao nhiêu?', {'unit_cost', 'price'}, False)])
def test_only_a_question_about_nothing_but_a_known_price_is_answered(question, known, expected):
    from marketing_team.product import already_answered
    assert already_answered(question, known) is expected


def test_two_products_with_their_own_unit_cost_can_still_be_asked_about():
    from marketing_team.plan_numbers import stated_prices
    row = lambda name, value, origin='USER': dict(name=name, value=value, origin=origin)  # noqa: E731
    assert stated_prices([row('Giá vốn trà đào', '9.000 đồng'), row('Giá vốn cà phê', '12.000 đồng'), row('Giá bán', '35.000 đồng')]) == {'price'}
    assert stated_prices([row('Giá vốn', 'chưa biết'), row('Giá bán', '35.000 đồng', 'ASSUMPTION')]) == set()


@pytest.mark.parametrize('question,times,reviews,outcome', [
    ('Giá vốn mỗi ly hiện nay là bao nhiêu?', 1, 2, 'COMPLETE'),   # Repaired: the review is finished with the stated figure.
    ('Giá vốn mỗi ly hiện nay là bao nhiêu?', 9, 2, 'PARTIAL'),    # Still asked: unfinished review, never shown as accepted.
    ('Chi phí thuê mặt bằng hiện nay của quán là bao nhiêu?', 9, 1, 'WAITING')])
def test_a_reviewer_question_reaches_the_user_only_when_it_is_open(monkeypatch, tmp_path, question, times, reviews, outcome):
    def risk(o):
        if wire.names.count('RiskDecisionV1') <= times:
            o.update(verdict='INSUFFICIENT_INFORMATION', missing_information=[question], issues=[], revision=None,
                     incomplete_action=dict(kind='ASK_USER', message=question, requests=[]))
    wire = GroqLikeWire(RiskDecisionV1=risk)
    state = run(monkeypatch, tmp_path, wire)
    assert (wire.names.count('RiskDecisionV1'), state.outcome) == (reviews, outcome)
    assert ('Giá vốn mỗi ly hiện nay là bao nhiêu' in state.response) is False


def test_a_known_price_listed_as_unknown_by_strategy_is_not_asked(monkeypatch, tmp_path):
    def strategy(o):
        o['plan']['unknowns'] = ['Giá vốn mỗi ly hiện nay là bao nhiêu?']
    state = run(monkeypatch, tmp_path, GroqLikeWire(StrategyDecisionV1=strategy))
    assert state.outcome == 'COMPLETE' and not state.product.get('questions')
