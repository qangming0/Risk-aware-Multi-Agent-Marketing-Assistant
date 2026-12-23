"""Faults seen in real answers on 2026-12-23: free discounts, wrong loss figures, repeated questions. No network."""
import io
import json
import urllib.error

import pytest

from marketing_team import plan_numbers
from marketing_team.engine import Engine
from marketing_team.models import Box
from marketing_team.product import is_forecast, owner_knows
from marketing_team.providers import ProviderError
from test_live_product import LongWire
from test_live_recovery import LimitWire, real_api, script, turn  # noqa: F401
from test_product_output import MESSAGE
from test_supervisor_v2 import decision, task

ZERO = ('Quán cà phê của tôi ở Đà Lạt muốn tăng khách buổi sáng từ 7h đến 9h trong 3 tuần. Ngân sách marketing 0 đồng, chỉ có tôi và một '
        'nhân viên. Giá vốn mỗi ly 10.000 đồng, giá bán 28.000 đồng, hiện có khoảng 25 khách mỗi buổi sáng, phục vụ tối đa 60 khách. '
        'Hãy lập kế hoạch và đánh giá rủi ro.')
KOL = ('Ngân sách marketing của tôi tối đa 5 triệu đồng. Tôi định thuê một KOL giá 8 triệu đồng để quảng bá cà phê trứng trong 1 tuần. Giá vốn '
       'mỗi ly 18.000 đồng, giá bán 50.000 đồng, hiện có khoảng 30 khách mỗi ngày. Chỉ đánh giá rủi ro và chi phí của phương án này.')
FREE = dict(quantity=1, unit='bài', unit_price_vnd=0, discount_percent=None, days=21)


def wire_for(tasks, budget, **edits):
    wire = LimitWire(**edits)
    base = decision(tasks, budget_vnd=budget).model_dump(mode='json')

    def coordinator(output):
        output.clear()
        output.update(json.loads(json.dumps(base)))
        edits.get('CoordinatorDecisionV2', lambda o: None)(output)
    wire.edits['CoordinatorDecisionV2'] = coordinator
    return wire


def zero_plan(offers):
    def edit(output):
        rows = ['Bài đăng mạng xã hội - mục đích: nhắc khách quen'] + (['Giảm 10 % 7-8h - mục đích: kích thích', 'Ưu đãi mua 3 ly tặng 1 ly'] if offers else [])
        option = output['plan']['options'][0]
        option.update(approach='Kết hợp đăng bài mỗi ngày' + (' và ưu đãi giảm 10 % lúc 7-8h.' if offers else '.'),
                      costs=[dict(item=r, necessity='RECOMMENDED', calculation=dict(FREE)) for r in rows])
        output['plan'].update(unknowns=['Số khách sẽ đáp ứng ưu đãi'] if offers else [])
        output.update(target_customers_per_day=40, handoff='Mỗi ngày đăng một bài trước 7h.' + (
            ' Áp dụng chương trình “Mua 3 ly, tặng 1 ly”. Gửi mã QR giảm 15 % cho khách sạn gần quán.' if offers else ''))
    return edit


@pytest.mark.parametrize('stubborn', [False, True])
def test_zero_budget_plan_never_keeps_a_free_discount(monkeypatch, tmp_path, stubborn):
    calls = []

    def strategy(output):
        calls.append(1)
        zero_plan(stubborn or len(calls) == 1)(output)
    wire = wire_for([task('strategy')], 0, StrategyDecisionV1=strategy)
    state, _ = turn(monkeypatch, tmp_path, wire, query=ZERO)
    plan = state.results[Box.STRATEGY]
    assert wire.names.count('StrategyDecisionV1') == 2 and state.outcome != 'WAITING'
    assert [c.item for c in plan.costs] == ['Bài đăng mạng xã hội - mục đích: nhắc khách quen (0 đ x 21 ngày)']
    kept = plan.text.split('Phép tính')[0]
    assert not any(word in kept for word in ('iảm', 'tặng')) and 'Mỗi ngày đăng một bài' in kept
    assert ('Đã bỏ phần giảm giá' in plan.text) == stubborn and 'Ưu đãi giảm 0 đ' not in state.response


def test_offer_words_are_read_with_accents():
    offers = lambda text: bool(plan_numbers.unfunded_offers({'costs': []}, text))
    assert all(offers(t) for t in ('Giảm 10% buổi sáng', 'Tặng 1 ly', 'Phát voucher', 'miễn phí 1 ly'))
    assert not any(offers(t) for t in ('Tăng khách buổi sáng', 'Không giảm giá', 'Cách giảm rủi ro', 'Không có khuyến mãi'))


@pytest.mark.parametrize('text,rows', [
    (KOL, [('Thuê một KOL', 8000000)]),
    ('Tôi muốn in 500 tờ rơi hết 1,5 triệu và thuê loa 300k', [('In 500 tờ rơi', 1500000), ('Thuê loa', 300000)]),
    ('Chạy quảng cáo 100 nghìn mỗi ngày trong 10 ngày', []), ('Giảm giá cho sinh viên', [])])
def test_expenses_are_read_from_the_users_own_proposal(text, rows):
    assert plan_numbers.proposal_costs(text) == rows


def kol_review(output):
    output.update(verdict='INSUFFICIENT_INFORMATION', revision=None, missing_information=['Không có dữ liệu về mức tăng doanh thu dự kiến'],
                  incomplete_action=dict(kind='ASK_USER', message='Chi phí phương án là bao nhiêu?', requests=[]),
                  handoff='Kế hoạch thuê KOL 8 triệu vượt ngân sách 5 triệu.', unsupported_claims=['Dự đoán tăng doanh thu nhờ KOL'],
                  new_cost_items=[dict(item='Chi phí KOL', amount_vnd=8000000, basis='ESTIMATE', necessity='REQUIRED')],
                  risks=[dict(level='HIGH', issue='Nếu doanh thu không tăng đủ thì sẽ lỗ khoảng 1,3 triệu đồng',
                              mitigation='Ngừng nếu không tăng ít nhất 160 khách/ngày để bù chi phí')])


def test_users_own_proposal_gets_a_clear_verdict_with_correct_figures(monkeypatch, tmp_path):
    wire = wire_for([task('review', 'user_proposal')], 5000000, RiskDecisionV1=kol_review)
    state, _ = turn(monkeypatch, tmp_path, wire, query=KOL)
    assert wire.names == ['CoordinatorDecisionV2', 'RiskDecisionV1'] and state.outcome == 'COMPLETE'
    assert state.results[Box.RISK].assessment == 'NOT_RECOMMENDED' and state.financial.known_total_vnd == 8000000
    text = state.response
    assert 'vượt ngân sách 5.000.000 đ là 3.000.000 đ' in text and '250 ly trong 7 ngày' in text and '66 khách mỗi ngày' in text
    assert '1,3 triệu' not in text and '160' not in text and 'thì sẽ lỗ.' in text and 'không nên làm' in text
    assert 'dữ liệu cấu trúc' not in text and '250 ly' in wire.requests[1]['messages'][0]['content']


def test_a_correct_figure_stays():
    check = plan_numbers.without_unproven_figures
    assert check('Cần bán 317 ly để hòa vốn.', {316.67}) == ('Cần bán 317 ly để hòa vốn.', 0)
    assert check('Đăng 5 bài, chi 2 triệu.', set()) == ('Đăng 5 bài, chi 2 triệu.', 0)  # Not a profit or loss statement.
    assert check('Lãi gộp còn là 18.200 đồng.', {15200.0})[0] == 'Lãi gộp còn là một khoản chưa tính được.'


@pytest.mark.parametrize('mode', ['DIRECT', 'CLARIFY'])
def test_selected_tasks_decide_the_mode(monkeypatch, tmp_path, mode):
    def broken(output):
        output.update(mode=mode, question='Giá thuê mặt bằng là bao nhiêu?',
                      missing_information=[dict(item='Giá thuê mặt bằng', reason='x', impact='BLOCKING')])
    wire = LimitWire(CoordinatorDecisionV2=broken)
    turn(monkeypatch, tmp_path, wire)
    assert wire.names.count('CoordinatorDecisionV2') == 1 and 'CreativeDecisionV1' in wire.names


def test_answer_turn_keeps_the_waiting_work_when_tasks_are_empty(monkeypatch, tmp_path):
    ask = lambda o: o['plan'].update(unknowns=['Chưa rõ giá thuê thêm nhân viên'])
    first, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=ask))
    assert first.outcome == 'WAITING'
    wire = LimitWire(CoordinatorDecisionV2=lambda o: o.update(tasks=[]))
    state, _ = turn(monkeypatch, tmp_path, wire, query='Tôi chưa có số liệu này, hãy làm bản sơ bộ.', previous=first)
    assert wire.names.count('CoordinatorDecisionV2') == 1 and Box.CONTENT in state.results
    # Without waiting work nothing is chosen in the Coordinator's place.
    lost, _ = turn(monkeypatch, tmp_path, LimitWire(CoordinatorDecisionV2=lambda o: o.update(tasks=[])))
    assert not lost.results


def test_only_open_points_the_owner_can_answer_are_asked():
    assert is_forecast('Số khách sẽ đáp ứng ưu đãi giảm giá') and not owner_knows('Mức độ lan tỏa của bài đăng')
    assert owner_knows('Số nhân viên buổi chiều') and owner_knows('Chi phí giấy phép phát tờ rơi')


def test_one_caption_is_shown_once(monkeypatch, tmp_path):
    wire = wire_for([task('content')], None)
    state, _ = turn(monkeypatch, tmp_path, wire, query='Viết một caption vui vẻ giới thiệu trà đào cam sả.')
    assert wire.names == ['CoordinatorDecisionV2', 'CreativeDecisionV1'] and state.outcome == 'COMPLETE'
    assert state.response.count(state.results[Box.CONTENT].text) == 1


def test_no_poster_is_promised_when_none_was_requested(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire(StrategyDecisionV1=lambda o: o['plan'].update(unknowns=['Chưa rõ giá thuê thêm nhân viên'])))
    assert state.outcome == 'WAITING' and 'Poster' not in state.response


# Transport and check script

def test_a_model_switched_off_for_the_project_is_named(monkeypatch):
    from marketing_team import providers
    body = json.dumps({'error': {'code': 'model_permission_blocked_project', 'message': 'SECRET detail'}}).encode()

    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 403, 'x', {}, io.BytesIO(body))
    monkeypatch.setattr('urllib.request.urlopen', refuse)
    with pytest.raises(ProviderError) as caught:
        providers.post('https://api.groq.com/openai/v1/chat/completions', 'key-value', {})
    assert (caught.value.category, caught.value.model_blocked) == ('unsupported_model', 'model_permission_blocked_project')
    assert 'SECRET' not in json.dumps(caught.value.diagnostic())


def test_short_network_loss_waits_before_the_single_resend(monkeypatch, tmp_path):
    wire, lost = LimitWire(), []

    def flaky(url, key, body):
        if 'tavily' not in url and not lost:
            lost.append(1)
            raise ProviderError('External API failed: network', category='network')
        return wire(url, key, body)
    state, clock = turn(monkeypatch, tmp_path, flaky, tpm='250000')
    assert state.outcome == 'COMPLETE' and clock.now == 5 and len(state.telemetry['provider_records']) == 7


@pytest.mark.parametrize('blocked', [False, True])
def test_access_check_is_one_small_request(script, tmp_path, blocked):
    bodies = []

    def post(url, key, body):
        bodies.append(body)
        if blocked:
            problem = ProviderError('External API failed: unsupported_model', category='unsupported_model', status=403)
            problem.model_blocked = 'model_permission_blocked_project'
            raise problem
        return {'choices': [{'message': {'content': 'có'}}], 'usage': {'prompt_tokens': 20, 'completion_tokens': 30, 'total_tokens': 50}}
    out = tmp_path / 'a'
    code = script.main(['access', '--model', 'qwen/qwen3.8-27b', '--output', str(out), '--confirm-paid', '--ledger', str(tmp_path / 'l.json')], real_post=post)
    result = json.loads((out / 'results.json').read_text())
    assert len(bodies) == 1 and code == (1 if blocked else 0) and result['access']['ok'] is not blocked and result['vnd'] < 10
    assert ('model_permission_blocked_project' in (out / 'REPORT_DATA.md').read_text()) == blocked


def test_lost_connection_reruns_only_that_conversation_once(script, monkeypatch, tmp_path):
    monkeypatch.setattr(script.live_config.GroqPacer, 'window', 0.0)
    monkeypatch.setattr(script, 'NETWORK_PAUSE', 0)
    monkeypatch.setattr('marketing_team.providers.NETWORK_WAIT_SECONDS', 0)
    post, _ = real_api(script)
    lost = []

    def flaky(url, key, body):
        if len(lost) < 2:
            lost.append(1)
            raise ProviderError('External API failed: network', category='network')
        return post(url, key, body)
    out = tmp_path / 'q'
    script.main(['queries', '--only', '1', '--output', str(out), '--confirm-paid'], real_post=flaky)
    result = json.loads((out / 'results.json').read_text())
    assert len(result['network_retries']) == 1 and len(result['queries']) == 1 and (out / 'query-1-retry' / 'trace-turn-1.json').exists()
    assert 'đã chạy lại một lần' in (out / 'REPORT_DATA.md').read_text()
