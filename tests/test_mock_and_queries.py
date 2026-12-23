"""Mock figures follow the request, recordings are labelled, and the query check judges by facts. No network."""
import importlib.util
import json
from pathlib import Path

import pytest

from marketing_team.engine import Engine
from marketing_team.mock_demo import typed_numbers
from marketing_team.models import Box
from marketing_team.providers import MockProvider
from test_live_recovery import LimitWire, real_api, script, turn  # noqa: F401
from ui.recordings import list_recordings, load_recording, recording_banner

ROOT = Path(__file__).resolve().parents[1]
ASK = 'Lập kế hoạch marketing ngân sách 5 triệu và viết caption'
ANSWER = '1. Giá vốn mỗi ly khoảng 25 nghìn\n2. Giá bán mỗi ly khoảng 40 nghìn\n3. Mỗi buổi chiều khoảng 50 khách'


def mock(tmp_path, query, previous=None):
    return Engine(MockProvider(), artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', product_rules=True).run(query, previous)


def risk_of(state):
    return state.results[Box.RISK]


def test_reviewer_uses_the_figures_the_user_typed(tmp_path):
    first = mock(tmp_path, ASK)
    assert first.outcome == 'WAITING'
    state = mock(tmp_path, ANSWER, first)
    text = risk_of(state).text
    assert '40.000 đ - 25.000 đ = 15.000 đ' in text and '267 ly' in text and '20 ly mỗi ngày' in text and '70 khách mỗi ngày' in text
    assert 'thiếu giá vốn' not in text and 'không phải AI phân tích' in text
    later = mock(tmp_path, 'Đổi ngân sách còn 2 triệu và lập kế hoạch', state)
    assert '1.600.000 đ' in risk_of(later).text and '107 ly' in risk_of(later).text


@pytest.mark.parametrize('text,expected', [
    ('Giá vốn mỗi ly khoảng 25 nghìn, giá bán 40 nghìn, mỗi buổi chiều khoảng 50 khách', (25000, 40000, 50)),
    ('Giá vốn 12.000 đồng. Giá bán 35k. Hiện có 40 khách mỗi ngày và sức phục vụ tối đa 90 khách', (12000, 35000, 40))])
def test_figures_are_read_from_one_sentence(tmp_path, text, expected):
    state = mock(tmp_path, 'Viết caption')
    found = typed_numbers(state, text)
    assert (found['unit_cost'], found['price'], found['customers']) == expected


def test_zero_budget_has_only_free_work(tmp_path):
    state = mock(tmp_path, 'Lập kế hoạch marketing ngân sách 0 đồng. ' + ANSWER)
    costs = state.results[Box.STRATEGY].costs
    assert costs and all(c.amount_vnd == 0 and 'không tốn tiền mặt' in c.item for c in costs)
    assert '20%' not in state.results[Box.STRATEGY].text and 'không chi tiền mặt' in risk_of(state).text


def test_plan_beyond_capacity_is_a_high_risk(tmp_path):
    state = mock(tmp_path, ASK + '. Giá vốn 25 nghìn, giá bán 40 nghìn, hiện có 50 khách mỗi ngày, sức phục vụ tối đa 60 khách')
    assert any(r.level == 'HIGH' and 'vượt sức phục vụ 60' in r.issue for r in risk_of(state).risks)


def test_rejected_claim_list_no_longer_costs_the_caption(monkeypatch, tmp_path):
    def creative(output):
        output['draft'].update(text='Chiều nay ghé quán thử cà phê muối nhé!', placeholders=[], claims=[
            dict(text='câu không có trong bài', kind='HYPOTHESIS', fact_name=None, evidence_refs=[], qualification='x'),
            dict(text='Chiều nay ghé quán thử', kind='USER_FACT', fact_name='Giá bán', evidence_refs=[], qualification='x')])
    wire = LimitWire(CreativeDecisionV1=creative)
    state, _ = turn(monkeypatch, tmp_path, wire)
    rows = [r['outcome'] for r in state.telemetry['provider_records'] if r['schema'] == 'CreativeDecisionV1']
    assert rows == ['invalid_output', 'valid']  # The repair is still asked for first.
    assert 'Chiều nay ghé quán' in state.results[Box.CONTENT].text and state.outcome == 'PARTIAL'


def test_invented_price_in_the_caption_is_still_screened(monkeypatch, tmp_path):
    def creative(output):
        output['draft'].update(text='Cà phê muối giá 19.000 đồng chiều nay!', placeholders=[], claims=[
            dict(text='giá 19.000 đồng', kind='USER_FACT', fact_name='Giá bán', evidence_refs=[], qualification='x')])
    state, _ = turn(monkeypatch, tmp_path, LimitWire(CreativeDecisionV1=creative))
    content = state.results.get(Box.CONTENT)
    assert state.outcome == 'PARTIAL' and not (content and '19.000' in content.text)


def test_saved_real_turn_loads_and_is_labelled(tmp_path):
    rows = list_recordings()
    assert rows and all(load_recording(p).mode == 'live' for _, p in rows)
    assert 'không phải đang chạy trực tiếp' in recording_banner(rows[0][1])
    (tmp_path / 'trace.json').write_text('{}')
    assert load_recording(tmp_path / 'trace.json') is None


def test_app_scrolls_once_and_a_new_request_leaves_the_recording():
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    def scripts(app):
        return [e.proto.body for e in app.get('html') if 'data-turn' in e.proto.body]
    app = AppTest.from_file(str(ROOT / 'app_supervisor.py'), default_timeout=30).run()
    app.button(key='recording_0').click().run()
    assert not app.exception and 'data-turn="1"' in scripts(app)[0]
    assert any('Bản ghi một lượt chạy AI thật' in e.proto.body for e in app.get('html'))
    app.chat_input[0].set_value('Viết caption giới thiệu cà phê muối').run()
    assert not app.exception and len(app.session_state['messages']) == 2 and 'recording' not in app.session_state
    assert app.session_state['state'].mode == 'mock'
    app.toggle(key='show_inspector').set_value(True).run()
    assert not scripts(app)


def test_query_check_runs_all_five_requests_and_reports_facts(script, monkeypatch, tmp_path):
    monkeypatch.setattr(script.live_config.GroqPacer, 'window', 0.0)
    post, calls = real_api(script)
    out, ledger = tmp_path / 'q', tmp_path / 'ledger.json'
    assert script.main(['queries', '--output', str(out), '--confirm-paid', '--ledger', str(ledger)], real_post=post) == 1
    result = json.loads((out / 'results.json').read_text())
    # The stub answers every request with the same plan, which is exactly what this check must expose.
    failed = {q['name']: [t for t, ok in q['checks'] if not ok] for q in result['queries']}
    assert len(result['queries']) == 5 and any('không chỉ nhân lại' in t for t in failed['trà sữa mang đi, đổi ngân sách'])
    assert any('hiểu đúng ngân sách' in t for t in failed['ngân sách 0 đồng'])
    assert result['vnd'] <= 9000 and json.loads(ledger.read_text())[0]['mode'] == 'queries'
    assert 'Người dùng: ' in (out / 'REPORT_DATA.md').read_text()


def test_same_shares_only_flags_a_rescaled_plan(script):
    assert script.same_shares([('a', 400), ('b', 600)], [('x', 200), ('y', 300)])
    assert not script.same_shares([('a', 400), ('b', 600)], [('x', 300), ('y', 200)])
    assert not script.same_shares([('a', 400), ('b', 600)], [('x', 300)])


QWEN = 'qwen/qwen3.8-27b'


def test_query_check_can_use_the_stronger_groq_model(script, monkeypatch, tmp_path):
    monkeypatch.setattr(script.live_config.GroqPacer, 'window', 0.0)  # No real waiting for the token limit.
    post, _ = real_api(script)
    bodies = []

    def recording_post(url, key, body):
        if 'tavily' not in url:
            bodies.append(body)
        return post(url, key, body)
    out, ledger = tmp_path / 'q', tmp_path / 'ledger.json'
    args = ['queries', '--model', QWEN, '--only', '1', '3', '--output', str(out), '--confirm-paid', '--ledger', str(ledger), '--ledger-max', '45000']
    script.main(args, real_post=recording_post)
    result = json.loads((out / 'results.json').read_text())
    assert [q['name'] for q in result['queries']] == ['chỉ viết caption', 'trà sữa mang đi, đổi ngân sách'] and result['model'] == QWEN
    assert all((b['model'], b['reasoning_effort'], b['reasoning_format']) == (QWEN, 'medium', 'hidden') for b in bodies)
    assert max(b['max_completion_tokens'] for b in bodies) == 12000
    # 5,000 tokens in and 2,000 out per stub request, at the listed Qwen price.
    expected = len(bodies) * 0.012 * 26000 + result['searches'] * 208
    assert abs(result['vnd'] - expected) < 1 and json.loads(ledger.read_text())[0]['model'] == QWEN
    assert 'Mô hình: ' + QWEN in (out / 'REPORT_DATA.md').read_text()


def test_default_model_sends_the_same_request_as_before(script, tmp_path):
    post, _ = real_api(script)
    bodies = []

    def recording_post(url, key, body):
        if 'tavily' not in url:
            bodies.append(body)
        return post(url, key, body)
    script.main(['queries', '--only', '1', '--output', str(tmp_path / 'q'), '--confirm-paid'], real_post=recording_post)
    assert bodies and all(set(b) == {'model', 'response_format', 'messages', 'max_completion_tokens'} for b in bodies)
    assert all(b['model'] == 'openai/gpt-oss-120b' and b['max_completion_tokens'] <= 8000 for b in bodies)


def test_app_shows_the_higher_cost_of_the_stronger_model(monkeypatch):
    from ui.live import live_estimate, live_settings_html
    for name, value in {'LLM_PROVIDER': 'groq', 'GROQ_API_KEY': 'x', 'TAVILY_API_KEY': 'x', 'IMAGE_PROVIDER': 'none'}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    default = live_estimate()[1]
    monkeypatch.setenv('GROQ_MODEL', QWEN)
    stronger = live_estimate()[1]
    print(default, stronger)
    assert default['expected_vnd'] < stronger['expected_vnd'] and default['maximum_vnd'] < stronger['maximum_vnd']
    assert 'qwen3.8-27b' in live_settings_html(0)
