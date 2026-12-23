"""Content faults seen in the real runs of 2026-12-23 (commit 19d5275). No network."""
import json

import pytest

from marketing_team import plan_numbers
from marketing_team.models import Box
from marketing_team.owner_answer import FILL_BLANKS, plain_words
from test_live_recovery import LimitWire, script, turn  # noqa: F401

SHOP = {'unit_cost': 12000, 'price': 35000, 'customers': 40, 'capacity': 90, 'days': 14, 'window': (14, 17)}


def outcomes(state, name):
    return [r['outcome'] for r in state.telemetry['provider_records'] if r['schema'] == name]


def line(item, quantity=20, unit='ly', price=0, percent=None, days=14):
    return dict(item=item, necessity='RECOMMENDED', calculation=dict(
        quantity=quantity, unit=unit, unit_price_vnd=price, discount_percent=percent, days=days))


# 1. Never ask for what the user gave

@pytest.mark.parametrize('gap,known', [
    ('Số khách buổi chiều hiện nay', True), ('Hiện nay mỗi buổi chiều quán có khoảng bao nhiêu khách?', True),
    ('Chưa rõ số lượng khách mỗi ngày trong khung 14h-17h', True), ('Giá vốn mỗi ly (nguyên liệu, ly, ống hút)?', True),
    ('Sức phục vụ tối đa buổi chiều', True), ('Số khách mới mỗi ngày', False), ('Tỷ lệ khách quay lại', False),
    ('Số khách buổi tối', False), ('Giá vốn topping', False), ('Số khách hiện nay và số nhân viên ca chiều', False),
    ('Chi phí giấy phép phát tờ rơi', False), ('Giá bán của món khác', False)])
def test_only_figures_the_user_stated_count_as_supplied(gap, known):
    assert plan_numbers.already_supplied(gap, SHOP) is known
    assert not plan_numbers.already_supplied(gap, {})


def ask_customers(output):
    output.update(verdict='INSUFFICIENT_INFORMATION', revision=None, missing_information=['Số khách buổi chiều hiện nay là bao nhiêu?'],
                  incomplete_action=dict(kind='ASK_USER', message='Hiện nay mỗi buổi chiều quán có bao nhiêu khách?', requests=[]))


def test_reviewer_asking_for_a_supplied_figure_is_corrected_once_and_the_turn_finishes(monkeypatch, tmp_path):
    def risk(output):
        if wire.names.count('RiskDecisionV1') == 1:
            ask_customers(output)
    wire = LimitWire(RiskDecisionV1=risk)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert outcomes(state, 'RiskDecisionV1') == ['invalid_output', 'valid'] and state.outcome == 'COMPLETE'
    assert 'already stated' in wire.requests[wire.names.index('RiskDecisionV1') + 1]['messages'][-1]['content']
    assert 'số khách hiện nay 40 khách mỗi ngày' in wire.requests[wire.names.index('RiskDecisionV1')]['messages'][0]['content']


def test_reviewer_that_keeps_asking_does_not_stop_the_turn_or_get_a_better_verdict(monkeypatch, tmp_path):
    wire = LimitWire(RiskDecisionV1=ask_customers)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names.count('RiskDecisionV1') == 2 and wire.names[-1] == 'CreativeDecisionV1'
    assert state.outcome == 'PARTIAL' and state.results[Box.RISK].assessment == 'INSUFFICIENT_INFORMATION'
    assert 'bao nhiêu khách' not in state.response


def test_plan_gap_accepted_by_the_reviewer_is_listed_not_asked(monkeypatch, tmp_path):
    def strategy(output):
        output['plan']['unknowns'] = ['Số khách buổi chiều hiện nay', 'Doanh thu buổi tối (N4)']
    wire = LimitWire(StrategyDecisionV1=strategy)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names[-1] == 'CreativeDecisionV1' and state.outcome == 'PARTIAL'
    assert state.product['unconfirmed'] == ['Doanh thu buổi tối'] and 'N4' not in state.response


def test_a_real_gap_raised_by_the_reviewer_still_stops_and_asks(monkeypatch, tmp_path):
    wire = LimitWire(RiskDecisionV1=lambda o: o.update(missing_information=['Số khách buổi chiều hiện nay', 'Chi phí giấy phép phát tờ rơi (N2)']))
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert state.outcome == 'WAITING'
    assert state.product['questions'] == ['Bạn có thông tin về chi phí giấy phép phát tờ rơi không?']


# 2. No internal text, nothing twice

def test_internal_words_are_removed_but_sources_stay():
    assert plain_words('Theo nhu cầu (N4), điền placeholder [E3]') == 'Theo nhu cầu, điền chỗ trống [E3]'
    assert plain_words('Mua ở quán N1, N2') != '' and plain_words('Giảm 20% (tối đa 15 ly)') == 'Giảm 20% (tối đa 15 ly)'


def test_answer_has_no_internal_words_no_finished_claim_and_each_condition_once(monkeypatch, tmp_path):
    def risk(output):
        output['handoff'] = 'Kế hoạch ổn nếu bổ sung placeholder theo (N4).'
        output['risks'] = [dict(level='MEDIUM', issue='Khách ít', mitigation='Chạy thử 3 ngày rồi mới tăng chi phí'),
                           dict(level='LOW', issue='Quá tải', mitigation='Chia khách theo khung giờ')]

    def creative(output):
        text = 'Chiều nay ghé [Tên quán] thử cà phê muối nhé!'
        output['draft'].update(text=text, placeholders=['[Tên quán]'], claims=[])
        output['action'] = dict(kind='PARTIAL', message='Caption hoàn thành.', requests=[])
    state, _ = turn(monkeypatch, tmp_path, LimitWire(RiskDecisionV1=risk, CreativeDecisionV1=creative))
    answer = state.response
    assert 'placeholder' not in answer and 'N4' not in answer and 'Caption hoàn thành' not in answer
    assert FILL_BLANKS in answer and 'Chiều nay ghé [Tên quán]' in answer
    assert answer.count('Chạy thử 3 ngày') == 1 and answer.count('Chia khách theo khung giờ') == 1


# 3. A discount is never free

def option_with(*costs, approach='Ưu đãi giờ chiều'):
    return dict(id='O1', approach=approach, costs=list(costs), feasibility='FEASIBLE')


def test_zero_cost_discount_is_priced_or_sent_back():
    option = option_with(line('Voucher giảm 20% cà phê muối - mục đích: mời thử'))
    assert plan_numbers.compute_costs(option, SHOP)[1] == [] and option['costs'][0]['amount_vnd'] == 20 * 7000 * 14
    option = option_with(line('Voucher giảm 20% cà phê muối - mục đích: mời thử', quantity=1, unit='đợt'))
    assert plan_numbers.compute_costs(option, SHOP)[1] and option['costs'][0]['amount_vnd'] is None


@pytest.mark.parametrize('item', ['Đăng bài giới thiệu voucher giảm 20% - mục đích: nhắc khách', 'Nhân viên trực trang - mục đích: tặng kèm nụ cười',
                                  'In voucher giảm 20% - mục đích: phát tay'])
def test_free_work_about_an_offer_stays_free(item):
    option = option_with(line(item, 1, 'ngày'))
    assert plan_numbers.compute_costs(option, SHOP)[1] == [] and option['costs'][0]['amount_vnd'] == 0


def free_discount(output):
    output['plan']['options'][0]['costs'][0] = line('Voucher giảm 20% cho mọi ly', 1, 'đợt')


def test_uncounted_discount_uses_the_repair_and_then_stays_visible(monkeypatch, tmp_path):
    def first_only(output):
        if wire.names.count('StrategyDecisionV1') == 1:
            free_discount(output)
    wire = LimitWire(StrategyDecisionV1=first_only)
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert outcomes(state, 'StrategyDecisionV1') == ['invalid_output', 'valid'] and state.outcome == 'COMPLETE'
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=free_discount))
    assert state.outcome == 'PARTIAL' and 'Voucher giảm 20% cho mọi ly: chưa rõ' in state.response and 'CreativeDecisionV1' in [
        r['schema'] for r in state.telemetry['provider_records']]


def test_discount_promised_only_in_the_text_is_reported():
    option = option_with(line('Tờ rơi - mục đích: nhắc', 300, 'tờ', 2000, None, 1))
    plan_numbers.compute_costs(option, SHOP)
    text = 'Giảm 20% cho mọi ly cà phê muối từ 14h đến 17h.'
    assert any('20% discount' in p for p in plan_numbers.problems(option, SHOP, None, 5000000, text))
    assert plan_numbers.uncosted_discount(option, 'Giảm 10% thời gian chờ') is None
    for cost in (line('Giảm 20% cà phê muối', 15, 'ly', None, 20), line('Ưu đãi giờ chiều', 210, 'ly', 7000, None, 1)):
        paid = option_with(cost)
        plan_numbers.compute_costs(paid, SHOP)
        assert plan_numbers.uncosted_discount(paid, text) is None


# 4. Forecasts the shop cannot meet are marked

def test_impossible_forecasts_are_marked_and_plausible_ones_are_not():
    assert '250 khách' in plan_numbers.unrealistic('Tỷ lệ chuyển đổi 5% trên 5.000 lượt hiển thị mỗi ngày', SHOP)
    assert '50 khách' in plan_numbers.unrealistic('Dừng nếu dưới 0.5 khách/click', SHOP)
    for text in ('Tỷ lệ chuyển đổi 1% trên 1.000 lượt hiển thị mỗi ngày', 'Mỗi khách mới mua một ly', 'Tiếp cận 5.000 người mỗi ngày',
                 'Giảm 20% cho 15 ly mỗi ngày', '0,02 khách mỗi lượt click', ''):
        assert plan_numbers.unrealistic(text, SHOP) == ''


def test_marked_forecast_keeps_the_original_words_in_the_answer(monkeypatch, tmp_path):
    claim = 'Tỷ lệ chuyển đổi 5% trên 5.000 lượt hiển thị mỗi ngày'
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=lambda o: o.update(assumptions=[claim])))
    assert claim in state.response and 'vượt sức phục vụ 90 khách' in state.response
    assert len(outcomes(state, 'StrategyDecisionV1')) == 1 and json.dumps(state.product, ensure_ascii=False)


def test_ad_forecast_is_checked_against_the_plans_own_ad_line(monkeypatch, tmp_path):
    def views(output):
        output['plan']['options'][0]['costs'][0] = line('Quảng cáo Facebook', 5000, 'lần hiển thị', 10)
        output['assumptions'] = ['Tỷ lệ chuyển đổi 5% từ hiển thị sang khách mua']
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=views))
    assert 'khoảng 250 khách mỗi ngày, vượt sức phục vụ 90 khách' in state.response

    def clicks(output):
        output['plan']['options'][0]['costs'][0] = line('Quảng cáo Facebook', 100, 'click', 700)
        output['assumptions'] = ['Tỷ lệ chuyển đổi click thành khách mua 5%']
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=clicks))
    assert 'quảng cáo chỉ mang về khoảng 5 khách mỗi ngày' in state.response


def test_discount_for_every_cup_is_sent_back_and_a_wide_one_is_marked():
    option = option_with(line('Giảm 10% cà phê muối', 40, 'ly', None, 10))
    plan_numbers.compute_costs(option, SHOP)
    assert any('every cup' in p for p in plan_numbers.problems(option, SHOP, None, 5000000, 'Giảm 10% cho tất cả các ly từ 14h đến 17h.'))
    assert not any('every cup' in p for p in plan_numbers.problems(option, SHOP, None, 5000000, 'Giảm 10% cho mỗi ly, tối đa 40 ly.'))
    assert any('khách cũ' in x for x in plan_numbers.figure_lines(option, SHOP, 60))


# 5. What the owner reads first

FORECASTS = ['Mức độ hấp dẫn của mã giảm giá 10% với sinh viên', 'Số lượng khách thực tế sẽ dùng mã giảm giá',
             'Chi phí mỗi click thực tế cho đối tượng sinh viên Thủ Đức']


def test_forecasts_asked_in_the_real_runs_are_measured_not_asked(monkeypatch, tmp_path):
    wire = LimitWire(RiskDecisionV1=lambda o: o.update(missing_information=list(FORECASTS)))
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert state.outcome != 'WAITING' and wire.names[-1] == 'CreativeDecisionV1'
    assert state.results[Box.RISK].assessment == 'ACCEPTABLE_WITH_CONDITIONS'  # The reviewer's own verdict.
    assert all(f in state.response.split('Cần đo trong lúc chạy thử')[1] for f in FORECASTS)


def test_plan_comes_first_and_the_opening_agrees_with_the_verdict(monkeypatch, tmp_path):
    def research(output):
        output.update(completion='PARTIAL', unknowns=['Ưu đãi của các quán lân cận'], limitations=['Số lượng truy vấn chỉ còn 3'])
    state, _ = turn(monkeypatch, tmp_path, LimitWire(ResearchReport=research))
    answer = state.response
    assert state.outcome == 'PARTIAL' and answer.startswith('Kế hoạch chấp nhận được nếu giữ đúng các điều kiện.')
    assert 'hoàn thành một phần' in answer and 'Mới xong một phần: nghiên cứu thị trường' in answer
    places = [answer.index(t) for t in ('Kế hoạch đề xuất:', 'Đánh giá rủi ro và chi phí:', 'Điều kiện để chấp nhận phương án:',
                                        'Bài viết đề xuất:', 'Nghiên cứu thị trường:', 'Nguồn:')]
    assert places == sorted(places) and 'truy vấn' not in answer


def test_opening_never_calls_an_unfinished_review_acceptable(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(RiskDecisionV1=ask_customers))
    assert 'Không xem phương án này là đã được duyệt' in state.response and 'chấp nhận được' not in state.response
