"""Faults of the five-agent request in the real run of 2026-12-23 (run 9): doubled costs, internal figures in the caption,
questions about known figures. No network."""
import pytest

from marketing_team.models import Box
from marketing_team.product import already_answered, open_questions, owner_knows, is_forecast, questions_for, stated_core
from marketing_team.product_output import _for_customers
from test_answer_logic import wire_for
from test_live_recovery import LimitWire, turn
from test_supervisor_v2 import task

MILK_TEA = ('Quán trà sữa của tôi ở Cần Thơ muốn tăng đơn mang đi buổi tối từ 18h đến 21h trong 1 tháng. Ngân sách marketing tối đa 12 triệu đồng. '
            'Giá vốn mỗi ly 15.000 đồng, giá bán 45.000 đồng, hiện có khoảng 60 khách mỗi tối, phục vụ tối đa 150 khách. Không giảm giá và không '
            'chạy quảng cáo Facebook. Hãy nghiên cứu, lập kế hoạch chia ngân sách từng khoản, đánh giá rủi ro và viết caption.')
ASKS_AGAIN = 'Giá vốn mỗi ly hiện nay là bao nhiêu? Giá bán mỗi ly hiện nay là bao nhiêu?'
SHOP = {'unit_cost': 15000, 'price': 45000, 'customers': 60, 'capacity': 150}
TASKS = [task('strategy'), task('review', 'strategy_proposal'), task('content', 'strategy_proposal')]


def rename_costs(output):
    output['costs'] = [dict(item='Thiết kế hình ảnh cho bài đăng', amount_vnd=5000000, basis='ESTIMATE', necessity='RECOMMENDED')]


def one_cost(output):
    output['plan']['options'][0]['costs'] = [dict(item='Thuê freelancer thiết kế hình ảnh', necessity='RECOMMENDED', calculation=dict(
        quantity=1, unit='gói', unit_price_vnd=5000000, discount_percent=None, days=1))]


def test_plan_cost_renamed_by_creative_is_counted_once(monkeypatch, tmp_path):
    # 5 of at most 5 million: counted twice it would be reported as over the budget.
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=one_cost, CreativeDecisionV1=rename_costs))
    assert state.outcome == 'COMPLETE' and state.financial.known_total_vnd == 5000000
    assert 'vượt ngân sách' not in state.response and not state.results[Box.CONTENT].costs


def test_new_cost_named_by_creative_stays_visible(monkeypatch, tmp_path):
    def extra(output):
        rename_costs(output)
        output['costs'][0]['amount_vnd'] = 700000
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=one_cost, CreativeDecisionV1=extra))
    assert state.financial.known_total_vnd == 5000000 and 'chưa tính vào tổng: Thiết kế hình ảnh' in state.response


@pytest.mark.parametrize('text,expected', [
    ('Tối nay uống gì? Trà sữa mang đi chỉ 45.000 đồng, nguyên liệu chỉ 15.000 đồng! Ghé quán từ 18h đến 21h nhé.',
     'Tối nay uống gì? Trà sữa mang đi chỉ 45.000 đồng! Ghé quán từ 18h đến 21h nhé.'),
    ('Trà sữa thơm béo cho buổi tối. Giá vốn mỗi ly 15.000 đồng, giá bán 45.000 đồng. Ngân sách chiến dịch tối đa 12 triệu đồng. Ghé quán nhé!',
     'Trà sữa thơm béo cho buổi tối. Giá bán 45.000 đồng. Ghé quán nhé!'),
    ('Ghé quán nhé! 🧋\nDraft prepared according to constraints and user facts.', 'Ghé quán nhé! 🧋'),
    ('Tối nào quán cũng đón 60 khách. Đến sớm nhé!', 'Đến sớm nhé!'),
    ('Ngon, vừa ngân sách sinh viên. Đợi 15 phút là có!\n\n#TraSua #CanTho', None),
    ('Take away and chill! Mang về từ 18h - 21h, đặt trước nhé.', None)])
def test_customers_never_read_internal_figures(text, expected):
    assert _for_customers(text, SHOP, 12000000) == (expected or text)


def test_caption_with_internal_figures_is_cleaned_without_another_request(monkeypatch, tmp_path):
    def leak(output):
        text = output['draft']['text'] + ' Giá vốn mỗi ly 12.000 đồng. Ngân sách chiến dịch tối đa 5 triệu đồng.'
        output['draft'].update(text=text, claims=[*output['draft']['claims'], dict(
            text='Giá vốn mỗi ly 12.000 đồng', kind='USER_FACT', fact_name='Giá vốn mỗi ly', evidence_refs=[], qualification='')])
        output['action']['message'] = 'Draft prepared according to constraints and user facts.'
    wire = LimitWire(CreativeDecisionV1=leak)
    state, _ = turn(monkeypatch, tmp_path, wire)
    caption = state.results[Box.CONTENT]
    assert wire.names.count('CreativeDecisionV1') == 1 and state.outcome == 'COMPLETE'
    assert 'iá vốn' not in caption.text and 'gân sách' not in caption.text and 'Draft' not in state.response


def test_only_figures_the_message_really_holds_count_as_known():
    assert stated_core(MILK_TEA) == {'unit_cost', 'price', 'customers'}
    assert stated_core('Tôi chưa biết giá bán, ngân sách 5 triệu, phục vụ tối đa 60 khách') == set()


@pytest.mark.parametrize('question,answered', [
    ('Giá vốn mỗi ly hiện nay là bao nhiêu?', True), ('Chưa rõ giá bán và giá vốn mỗi ly', True), ('Số khách hiện tại', True),
    ('Giá vốn mỗi ổ bánh mì', False), ('Số khách mục tiêu', False), ('Chi phí thuê nhân viên', False), ('Doanh thu mỗi ngày', False)])
def test_a_question_is_dropped_only_when_it_asks_nothing_new(question, answered):
    assert already_answered(question, {'unit_cost', 'price', 'customers'}) == answered
    assert not already_answered(question, set())


def test_new_part_of_a_question_stays():
    assert open_questions('Giá vốn mỗi ly là bao nhiêu? Quán có mấy nhân viên?', {'unit_cost'}) == 'Quán có mấy nhân viên?'


def strategy_asks(output):
    output.update(intent='ASK_USER', message=ASKS_AGAIN)


def risk_asks(output):
    output.update(verdict='INSUFFICIENT_INFORMATION', revision=None, missing_information=['Giá vốn mỗi ly hiện nay'],
                  incomplete_action=dict(kind='ASK_USER', message=ASKS_AGAIN, requests=[]))


def coordinator_asks(output):
    output['missing_information'] = [dict(item=ASKS_AGAIN, reason='x', impact='BLOCKING')]


@pytest.mark.parametrize('stubborn', [False, True])
@pytest.mark.parametrize('name,edit', [('StrategyDecisionV1', strategy_asks), ('RiskDecisionV1', risk_asks)])
def test_agents_do_not_ask_for_figures_in_the_message(monkeypatch, tmp_path, name, edit, stubborn):
    calls = []

    def once(output):
        calls.append(1)
        if stubborn or len(calls) == 1:
            edit(output)
    wire = LimitWire(**{name: once})
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names.count(name) == 2 and state.outcome == ('PARTIAL' if stubborn else 'COMPLETE')
    assert 'là bao nhiêu' not in state.response and Box.CONTENT in state.results


def test_coordinator_gap_about_a_known_figure_costs_nothing(monkeypatch, tmp_path):
    wire = LimitWire(CoordinatorDecisionV2=coordinator_asks)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names.count('CoordinatorDecisionV2') == 1 and state.outcome == 'COMPLETE' and 'bao nhiêu' not in state.response


def test_questions_read_as_sentences():
    asked = questions_for([], ['Chưa xác minh Chi phí thuê thêm nhân viên: ảnh hưởng ngân sách', 'Số nhân viên buổi tối chưa xác định',
                               'Cần xác định diện tích quán'])
    assert asked == ['Bạn có thông tin về chi phí thuê thêm nhân viên không?', 'Bạn có thông tin về số nhân viên buổi tối không?',
                     'Bạn có thông tin về diện tích quán không?']


@pytest.mark.parametrize('gap', ['Chưa xác minh Mục tiêu tăng số đơn cụ thể (số lượng hoặc % tăng): để đặt chỉ tiêu',
                                 'Chi phí cụ thể cho Instagram/TikTok/Zalo OA ở Cần Thơ'])
def test_market_prices_and_targets_are_not_asked(gap):
    assert is_forecast(gap) and not is_forecast('Chi phí thuê nhân viên') and owner_knows('Chi phí thuê nhân viên')


def test_five_agent_brief_runs_through_without_a_question(monkeypatch, tmp_path):
    def coordinator(output):
        output.update(constraints=['Không giảm giá', 'Không chạy quảng cáo Facebook'], missing_information=[
            dict(item='Mục tiêu tăng số đơn cụ thể (số lượng hoặc % tăng)', reason='để đặt chỉ tiêu', impact='BLOCKING')],
            facts=[dict(name='Giá vốn mỗi ly', value='15.000 đồng'), dict(name='Giá bán', value='45.000 đồng'),
                   dict(name='Số khách hiện nay', value='khoảng 60 khách mỗi tối')])
    wire = wire_for(TASKS, 12000000, CoordinatorDecisionV2=coordinator, StrategyDecisionV1=one_cost, CreativeDecisionV1=rename_costs)
    state, _ = turn(monkeypatch, tmp_path, wire, query=MILK_TEA)
    assert state.outcome != 'WAITING' and state.financial.known_total_vnd == 5000000 and 'Chưa xác minh' not in state.product.get('measure', [''])[0]
