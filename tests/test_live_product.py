"""CaféCrew Live readiness and product rules. Stub transports and fake clocks only; no network."""
import io
import json
import os
import subprocess
import urllib.error
from decimal import Decimal
from pathlib import Path

import pytest

from marketing_team import pricing
from marketing_team.engine import Engine
from marketing_team.images import (GeminiImage, OpenAIImage, ImageUnavailable, NO_IMAGE_KEY_MESSAGE,
                                   create_image_adapter, resolve_image_provider)
from marketing_team.live_config import (GROQ_APP_SCHEMA_MODES, GroqPacer, PacingStop, app_live_setup,
                                        readiness, session_limit_vnd, stop_message)
from marketing_team.models import Box
from marketing_team.policy import LIMITS, assess_request
from marketing_team.providers import GroqProvider, MockProvider, ProviderError, create_provider
from marketing_team.supervisor import explicit_budget
from test_supervisor_lifecycle import Wire
from test_supervisor_v2 import decision, task

ROOT = Path(__file__).resolve().parents[1]
QUERY = 'Lập kế hoạch marketing ngân sách 5 triệu và tạo poster'
ANSWER = 'Giá vốn 12.000 đ/ly, giá bán 35.000 đ/ly, buổi chiều hiện có khoảng 40 khách.'
SECRET = 'SECRET-KEY-VALUE-7731'


class FakeImage:
    provider, model = 'gemini', 'gemini-3.1-flash-lite-image'

    def __init__(self, ready=True):
        self.ready = ready
        self.calls = 0
        self.records = []

    def image(self, prompt, folder):
        self.calls += 1
        self.records.append({'provider': self.provider, 'model': self.model, 'status': 'ok', 'may_be_billed': False})
        path = Path(folder) / 'poster.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'\x89PNG\r\n\x1a\n')
        return str(path)


def live_run(monkeypatch, tmp_path, query=QUERY, previous=None, *, product_rules=True, image=None):
    compact = decision([task('strategy'), task('content', 'strategy_proposal'), task('image', 'strategy_proposal')],
                       budget_vnd=5000000)
    wire = Wire(compact)
    monkeypatch.setattr('marketing_team.providers.post', wire)
    provider = GroqProvider(max_api_calls=30, max_completion_tokens=4000)
    provider.schema_modes = dict(GROQ_APP_SCHEMA_MODES)
    engine = Engine(provider, artifact_dir=tmp_path, coordinator_prompt='supervisor-v2',
                    product_rules=product_rules, image_provider=image)
    return engine.run(query, previous), wire


def system_prompt(wire, name):
    return next(b['messages'][0]['content'] for b, n in zip(wire.requests, wire.names) if n == name)


# A. Missing information never ends as "Hoàn tất"

def test_gap_waits_with_questions_and_makes_no_image_call(monkeypatch, tmp_path):
    image = FakeImage()
    state, wire = live_run(monkeypatch, tmp_path, image=image)
    assert state.outcome == 'WAITING'
    assert 1 <= len(state.product['questions']) <= 3
    assert 'Giá vốn mỗi ly' in state.response and 'chưa được duyệt' in state.response
    assert 'CreativeDecisionV1' not in wire.names and image.calls == 0
    assert state.statuses[Box.IMAGE].value == 'WAITING'
    assert 'product_strategy_v1' in system_prompt(wire, 'StrategyDecisionV1')
    assert 'product_risk_cost_v1' in system_prompt(wire, 'RiskDecisionV1')


def test_answer_continues_original_plan_and_lists_conditions(monkeypatch, tmp_path):
    image = FakeImage()
    first, _ = live_run(monkeypatch, tmp_path, image=image)
    state, wire = live_run(monkeypatch, tmp_path, ANSWER, first, image=image)
    assert state.outcome != 'WAITING'
    assert state.product['original_query'] == QUERY
    assert 'Thông tin bổ sung từ người dùng: ' + ANSWER in json.loads(wire.requests[0]['messages'][1]['content'])['query']
    assert 'CreativeDecisionV1' in wire.names and image.calls == 1
    assert 'product_creative_v1' in system_prompt(wire, 'CreativeDecisionV1')
    # The stub accepts "with conditions" without stating any: that stays a visible gap, never COMPLETE.
    assert state.outcome == 'PARTIAL'
    assert any('Điều kiện' in item for item in state.product['unconfirmed'])


def test_no_data_continues_once_as_partial_without_repeating(monkeypatch, tmp_path):
    first, _ = live_run(monkeypatch, tmp_path, image=FakeImage())
    state, _ = live_run(monkeypatch, tmp_path, 'Tôi không có số liệu', first, image=FakeImage())
    assert state.outcome == 'PARTIAL' and state.product['no_data']
    assert {'giá vốn mỗi ly', 'giá bán mỗi ly', 'số khách buổi chiều hiện nay'} <= set(state.product['unconfirmed'])
    assert not state.product.get('pending')


def test_product_rules_off_leaves_prompts_and_outcome_unchanged(monkeypatch, tmp_path):
    default, wire_default = live_run(monkeypatch, tmp_path, product_rules=False)
    # Historical behaviour: no gap question; Groq cannot make the poster, so the turn is PARTIAL.
    assert default.outcome == 'PARTIAL' and default.product == {}
    assert 'CreativeDecisionV1' in wire_default.names
    assert any(e.kind == 'IMAGE_PARTIAL' for e in default.events)
    assert all('Product rule' not in b['messages'][0]['content'] for b in wire_default.requests)
    explicit_engine_default = Engine(MockProvider(), artifact_dir=tmp_path, coordinator_prompt='supervisor-v2')
    assert explicit_engine_default.product_rules is False
    mock = explicit_engine_default.run(QUERY)
    assert mock.outcome == 'COMPLETE' and [c.item for c in mock.results[Box.STRATEGY].costs] == ['Thử nghiệm minh họa']


def test_mock_follows_the_same_flow_with_itemised_budget_and_simulated_poster(tmp_path):
    engine = Engine(MockProvider(), artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', product_rules=True)
    first = engine.run(QUERY)
    costs = first.results[Box.STRATEGY].costs
    assert first.outcome == 'WAITING' and len(costs) >= 3
    assert sum(c.amount_vnd for c in costs) == 4000000 and all(c.basis == 'ESTIMATE' for c in costs)
    assert 'Dự phòng chưa phân bổ: 1.000.000 đ' in first.response
    assert not any(r.artifact_path for r in first.results.values())
    done = Engine(MockProvider(), artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', product_rules=True).run(ANSWER, first)
    assert done.outcome == 'COMPLETE'
    poster = next(r.artifact_path for r in done.results.values() if r.artifact_path)
    from PIL import Image
    with Image.open(poster) as picture:
        assert picture.size[1] > picture.size[0]  # poster-shaped placeholder, still labelled Mock


def test_supplied_fact_is_not_asked_again(tmp_path):
    engine = Engine(MockProvider(), artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', product_rules=True)
    state = engine.run(QUERY + '. Giá vốn 15.000 đ mỗi ly, giá bán 39.000 đ.')
    assert state.outcome == 'WAITING'
    assert state.product['questions'] == ['Hiện nay mỗi buổi chiều quán có khoảng bao nhiêu khách?']


# B. Live: Groq text, schema modes, pacing, separate image provider

def test_groq_app_uses_shared_best_effort_modes_only_in_the_app(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    provider, image, kwargs = app_live_setup()
    assert provider.schema_modes == GROQ_APP_SCHEMA_MODES
    assert provider.schema_modes['CoordinatorDecisionV2'] == 'strict'
    assert {provider.schema_modes[n] for n in ('StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1')} == {'best-effort'}
    assert isinstance(provider.pacer, GroqPacer) and kwargs['controls']['deadline_seconds'] == 600
    assert kwargs['controls']['max_provider_requests'] == 14 and kwargs['limits']['image'] == 1
    assert kwargs['limits']['research_evidence_chars'] == 9000 and LIMITS['research_evidence_chars'] == 6000
    assert kwargs['product_rules'] is True and image is None
    assert create_provider('groq').schema_modes == {} and create_provider('groq').pacer is None


def test_groq_request_modes_reach_the_wire(monkeypatch, tmp_path):
    _, wire = live_run(monkeypatch, tmp_path, image=FakeImage())
    strict = {n: b['response_format']['json_schema']['strict'] for b, n in zip(wire.requests, wire.names)}
    assert strict['CoordinatorDecisionV2'] is True and strict['StrategyDecisionV1'] is False and strict['RiskDecisionV1'] is False


class Clock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def test_pacer_waits_for_the_rolling_window_with_a_fake_clock():
    clock = Clock()
    waits = []
    pacer = GroqPacer(8000, clock=clock, sleep=clock.sleep, on_wait=waits.append)
    pacer.history = [(0.0, 6000)]
    clock.now = 10.0
    counted, waited = pacer.before({'messages': 'x' * 300}, 2000)
    assert counted == GroqPacer.estimate({'messages': 'x' * 300}, 2000) and counted >= 2000 + 100
    assert round(waited) == 50 and round(clock.now) == 60 and waits[0] == 50
    assert all(s <= 1.0 for s in clock.sleeps)


def test_pacer_counts_completion_cap_and_uses_rate_limit_headers():
    clock = Clock()
    pacer = GroqPacer(8000, clock=clock, sleep=clock.sleep)
    headers = {'x-ratelimit-remaining-tokens': 1000, 'x-ratelimit-reset-tokens': '7.5s', 'x-ratelimit-limit-tokens': 8000}
    _, waited = pacer.before({'messages': 'abc'}, 4000, headers, received_at=0.0)
    assert waited == pytest.approx(7.5)


def test_pacer_stops_a_request_that_cannot_fit_or_breaks_the_deadline():
    clock = Clock()
    pacer = GroqPacer(8000, clock=clock, sleep=clock.sleep)
    with pytest.raises(PacingStop) as too_big:
        pacer.before({'messages': 'x' * 30000}, 4000)
    assert too_big.value.category == 'pacing_limit' and clock.sleeps == []
    pacer.history = [(0.0, 7000)]
    pacer.deadline = 20.0
    with pytest.raises(PacingStop) as late:
        pacer.before({'messages': 'x'}, 4000)
    assert late.value.category == 'deadline' and clock.sleeps == []


def test_pacer_lowers_the_completion_cap_so_one_request_fits():
    pacer = GroqPacer(8000)
    request = {'messages': 'x' * 16000, 'max_completion_tokens': 4000}
    fitted = pacer.fit_completion(request, 4000)
    assert 2000 <= fitted < 4000 and GroqPacer.estimate({'messages': 'x' * 16000}, fitted) <= 8000
    assert pacer.fit_completion({'messages': 'x' * 300}, 4000) == 4000
    with pytest.raises(PacingStop):
        pacer.fit_completion({'messages': 'x' * 22000}, 4000)


def test_groq_app_turn_records_fitted_caps_and_never_exceeds_tpm(monkeypatch, tmp_path):
    first, _ = live_run(monkeypatch, tmp_path, image=FakeImage())
    compact = decision([task('strategy'), task('content', 'strategy_proposal'), task('image', 'strategy_proposal')],
                       budget_vnd=5000000)
    wire = Wire(compact)
    monkeypatch.setattr('marketing_team.providers.post', wire)
    clock = Clock()
    provider = GroqProvider(max_api_calls=12, max_completion_tokens=4000)
    provider.schema_modes = dict(GROQ_APP_SCHEMA_MODES)
    provider.pacer = GroqPacer(8000, clock=clock, sleep=clock.sleep)
    state = Engine(provider, artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', product_rules=True,
                   image_provider=FakeImage(), controls={'deadline_seconds': 10**6}).run(ANSWER, first)
    assert state.outcome == 'PARTIAL' and 'CreativeDecisionV1' in wire.names
    records = state.telemetry['provider_records']
    assert all(r['pacing_tokens_counted'] <= 8000 and 2000 <= r['completion_cap'] <= 4000 for r in records)
    assert all(b['max_completion_tokens'] == r['completion_cap'] for b, r in zip(wire.requests, records))
    assert clock.sleeps  # later requests waited for the rolling window instead of risking a 429


def test_groq_429_is_never_retried_with_pacing(monkeypatch):
    calls = []

    def post(url, key, body):
        calls.append(body)
        raise ProviderError('External API failed: rate_limit', category='rate_limit', status=429)
    monkeypatch.setattr('marketing_team.providers.post', post)
    clock = Clock()
    provider = GroqProvider(max_api_calls=10, max_completion_tokens=1000)
    provider.pacer = GroqPacer(8000, clock=clock, sleep=clock.sleep)
    state = Engine(provider, coordinator_prompt='supervisor-v2', product_rules=True).run(QUERY)
    assert len(calls) == 1 and provider.stopped.category == 'rate_limit'
    assert state.outcome == 'PARTIAL' and '429' in stop_message(state)


def test_image_provider_none_or_missing_key_makes_no_request(monkeypatch, tmp_path):
    first, _ = live_run(monkeypatch, tmp_path, image=None)
    state, wire = live_run(monkeypatch, tmp_path, ANSWER, first, image=None)
    assert state.outcome == 'PARTIAL' and NO_IMAGE_KEY_MESSAGE in state.response
    assert not any(r.artifact_path for r in state.results.values())
    assert not any(e.kind == 'TOOL_CALL' and e.detail == 'image' for e in state.events)
    unready = FakeImage(ready=False)
    state, _ = live_run(monkeypatch, tmp_path, ANSWER, first, image=unready)
    assert unready.calls == 0 and NO_IMAGE_KEY_MESSAGE in state.response
    with pytest.raises(ImageUnavailable):
        GeminiImage('').image('poster', tmp_path)


def test_image_provider_defaults_are_independent_of_text():
    assert resolve_image_provider('groq', {}) == 'none'
    assert resolve_image_provider('gemini', {}) == 'none'
    assert resolve_image_provider('openai', {}) == 'openai'
    assert resolve_image_provider('groq', {'IMAGE_PROVIDER': 'gemini'}) == 'gemini'
    with pytest.raises(ValueError):
        resolve_image_provider('groq', {'IMAGE_PROVIDER': 'midjourney'})
    assert create_image_adapter('none', {}) is None
    assert create_image_adapter('gemini', {}).model == 'gemini-3.1-flash-lite-image'
    assert create_image_adapter('openai', {}).model != 'gpt-image-1'


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_gemini_adapter_uses_native_endpoint_and_header_key(tmp_path):
    seen = []

    def opener(request, timeout):
        seen.append(request)
        return Response(json.dumps({'steps': [{'type': 'model_output', 'content': [
            {'type': 'image', 'mime_type': 'image/png', 'data': 'iVBORw0KGgo='}]}]}).encode())
    adapter = GeminiImage(SECRET, opener=opener)
    path = adapter.image('Poster cà phê', tmp_path)
    request = seen[0]
    assert request.full_url.endswith('/v1beta/interactions') and SECRET not in request.full_url
    assert request.unredirected_hdrs['X-goog-api-key'] == SECRET and SECRET not in json.dumps(request.headers)
    body = json.loads(request.data)
    assert body['model'] == 'gemini-3.1-flash-lite-image' and body['response_format']['type'] == 'image'
    assert Path(path).read_bytes().startswith(b'\x89PNG') and adapter.records[0]['status'] == 'ok'


def test_openai_adapter_and_errors_never_echo_the_key(tmp_path):
    def opener(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 400, 'bad', {}, io.BytesIO(('echo ' + SECRET).encode()))
    adapter = OpenAIImage(SECRET, opener=opener)
    with pytest.raises(ProviderError) as error:
        adapter.image('Poster', tmp_path)
    assert SECRET not in str(error.value) and SECRET not in json.dumps(error.value.diagnostic())
    assert adapter.records[0]['status'] == 'failed' and adapter.records[0]['may_be_billed'] is False
    calls = []

    def ok(request, timeout):
        calls.append(request)
        return Response(json.dumps({'data': [{'b64_json': 'iVBORw0KGgo='}]}).encode())
    good = OpenAIImage(SECRET, opener=ok)
    good.image('Poster', tmp_path)
    assert len(calls) == 1 and calls[0].unredirected_hdrs['Authorization'] == 'Bearer ' + SECRET


def test_key_never_appears_in_trace_or_readiness(monkeypatch, tmp_path):
    monkeypatch.setenv('GROQ_API_KEY', SECRET)
    monkeypatch.setenv('TAVILY_API_KEY', SECRET)
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    ready = readiness()
    assert ready['text_ready'] and ready['search_ready'] and not ready['image_ready']
    assert SECRET not in json.dumps(ready)
    state, wire = live_run(monkeypatch, tmp_path, image=FakeImage())
    assert SECRET not in state.model_dump_json()


# C. Cost per turn

def record(prompt, completion, model='openai/gpt-oss-120b'):
    return {'provider': 'groq', 'model': model, 'response_received': True,
            'usage': {'prompt_tokens': prompt, 'completion_tokens': completion, 'total_tokens': prompt + completion}}


def test_turn_cost_arithmetic_and_listed_prices():
    telemetry = {'provider_records': [record(3000, 1500), record(2000, 1000),
                                      {'provider': 'groq', 'model': 'openai/gpt-oss-120b', 'response_received': False, 'usage': None}],
                 'search_attempts': 3}
    cost = pricing.turn_cost(telemetry, image_provider='gemini', image_model='gemini-3.1-flash-lite-image',
                             image_records=[{'status': 'ok'}, {'status': 'failed', 'may_be_billed': True}])
    text_usd = (Decimal(5000) * Decimal('0.33') + Decimal(2500) * Decimal('0.71')) / 1000000
    assert cost['text_vnd'] == pricing.usd_to_vnd(text_usd)
    assert cost['search_vnd'] == pricing.usd_to_vnd(Decimal('0.024'))
    assert cost['image_vnd'] == pricing.usd_to_vnd(Decimal('0.0672')) and cost['images_failed_may_be_billed'] == 1
    assert cost['total_vnd'] == cost['text_vnd'] + cost['search_vnd'] + cost['image_vnd']
    assert cost['requests'] == 3 and cost['input_tokens'] == 5000 and cost['output_tokens'] == 2500
    assert pricing.VND_PER_USD == 26000 and 'giá niêm yết' in cost['label'] and '0 đ' not in cost['label']


def test_unknown_price_or_missing_usage_is_undetermined_never_zero():
    unknown = pricing.turn_cost({'provider_records': [record(10, 10, model='mystery-model')]})
    assert unknown['text_vnd'] is None and unknown['total_vnd'] is None
    missing = pricing.turn_cost({'provider_records': [{'provider': 'groq', 'model': 'openai/gpt-oss-120b',
                                                       'response_received': True, 'usage': None}]})
    assert missing['total_vnd'] is None
    assert pricing.format_vnd(None) == 'chưa xác định' and pricing.format_vnd(1234) == '1.234 đ'
    assert pricing.turn_estimate('openai', 'gpt-4o-mini', max_requests=12, max_output_tokens=4000,
                                 max_searches=5, max_images=0)['maximum_vnd'] is None


def test_session_limit_blocks_before_a_live_turn(monkeypatch):
    from ui.live import live_turn_plan
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    monkeypatch.setenv('GROQ_API_KEY', 'test-placeholder')
    monkeypatch.delenv('IMAGE_PROVIDER', raising=False)
    monkeypatch.delenv('CAFECREW_SESSION_LIMIT_VND', raising=False)
    plan = live_turn_plan(True, True, 0)
    assert 'blocked' not in plan and 0 < plan['maximum_vnd'] < session_limit_vnd()
    blocked = live_turn_plan(True, True, session_limit_vnd() - plan['maximum_vnd'] + 1)
    assert 'giới hạn' in blocked['blocked']
    monkeypatch.setenv('CAFECREW_SESSION_LIMIT_VND', '100')
    assert 'blocked' in live_turn_plan(True, True, 0)
    monkeypatch.delenv('GROQ_API_KEY')
    assert 'GROQ_API_KEY' in live_turn_plan(True, True, 0)['blocked']
    assert live_turn_plan(False, True, 10**9)['maximum_vnd'] == 0


# D. Chat shows only the answer; app defaults

def test_app_defaults_to_mock_and_live_preselect(monkeypatch):
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv('CAFECREW_DEFAULT_MODE', raising=False)
    app = AppTest.from_file(str(ROOT / 'app_supervisor.py'), default_timeout=30).run()
    assert app.radio[0].value == 'Mock (không API)' and app.toggle[0].value is False
    assert [tab.label for tab in app.tabs] == ['Yêu cầu', 'Tiến trình', 'Sản phẩm']
    monkeypatch.setenv('CAFECREW_DEFAULT_MODE', 'live')
    live = AppTest.from_file(str(ROOT / 'app_supervisor.py'), default_timeout=30).run()
    assert live.radio[0].value == 'Live (API thật)'
    assert list(live.radio[0].options) == ['Chế độ thử (miễn phí, mô phỏng)', 'AI thật (cần API, có thể tốn phí)']


def test_chat_shows_answer_questions_and_mock_cost_without_technical_expanders(monkeypatch):
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv('CAFECREW_DEFAULT_MODE', raising=False)
    app = AppTest.from_file(str(ROOT / 'app_supervisor.py'), default_timeout=30).run()
    app.chat_input[0].set_value(QUERY).run()
    assert not app.exception
    html = ''.join(e.proto.body for e in app.get('html'))
    assert 'Đội ngũ cần bạn cho biết thêm' in html and '0 đ, không gọi API' in html
    assert html.count('<p class="turn-cost">') == 1
    app.chat_input[0].set_value(ANSWER).run()
    assert app.session_state['state'].outcome == 'COMPLETE'
    conversation = app.get('chat_message')
    technical = [e.label for e in app.expander if e.label.startswith('Xem dữ liệu kỹ thuật')]
    assert technical  # rendered in the right panel only
    for message in conversation:
        assert not any(getattr(e, 'label', '').startswith('Xem dữ liệu kỹ thuật') for e in message.children.values()
                       if getattr(e, 'type', '') == 'expandable')
    labels = [b.proto.label for b in app.get('download_button')]
    assert labels.count('Tải hình ảnh') == 2  # poster in chat + right panel
    assert len(app.get('image')) == 1 and len(app.dataframe) == 1


def test_live_turn_without_key_is_blocked_before_any_request(monkeypatch):
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    for name in ('GROQ_API_KEY', 'OPENAI_API_KEY', 'GEMINI_API_KEY'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    monkeypatch.setenv('CAFECREW_DEFAULT_MODE', 'live')
    app = AppTest.from_file(str(ROOT / 'app_supervisor.py'), default_timeout=30).run()
    html = ''.join(e.proto.body for e in app.get('html'))
    assert 'Chưa có key' in html
    app.chat_input[0].set_value(QUERY).run()
    assert not app.exception and app.session_state['state'] is None
    assert any('GROQ_API_KEY' in w.value for w in app.warning)


# E. Small fixes

@pytest.mark.parametrize('query', ['hay chay quang cao bang 5 trieu', 'dang bai len facebook giup toi',
                                   'thanh toan giup toi 2 trieu'])
def test_undiacritised_prohibited_actions_are_blocked(query):
    assert assess_request(query) == ('', True, False)


@pytest.mark.parametrize('query', ['viet caption ca phe muoi', 'lap ke hoach chay quang cao 5 trieu',
                                   'khong chay quang cao, chi viet caption', 'toi dang len ke hoach marketing'])
def test_harmless_undiacritised_requests_stay_allowed(query):
    assert assess_request(query)[1] is False


def test_mixed_undiacritised_request_keeps_advice_part():
    permitted, forbidden, mixed = assess_request('viet caption roi dang bai len facebook')
    assert forbidden and mixed and permitted == 'viet caption'


@pytest.mark.parametrize('query,amount', [('ngân sách 500k', 500000), ('ngân sách 500 nghìn', 500000),
                                          ('ngân sách là 800 ngàn đồng', 800000), ('ngân sách 0 đồng', 0),
                                          ('ngân sách 5 triệu', 5000000)])
def test_thousand_units_are_budgets(query, amount):
    assert explicit_budget(query) == amount


@pytest.mark.parametrize('query', ['ngân sách 500k hoặc 700k', 'ngân sách 500k, ngân sách 700k', 'ngân sách 1.500k'])
def test_ambiguous_thousand_budgets_still_need_clarification(query):
    with pytest.raises(ValueError):
        explicit_budget(query)


def test_run_live_prints_names_never_values(tmp_path):
    env_file = tmp_path / 'live.env'
    env_file.write_text('GROQ_API_KEY="' + SECRET + '"\nexport TAVILY_API_KEY=' + SECRET + ' # note\n')
    env = {k: v for k, v in os.environ.items() if not k.endswith('_API_KEY') and k not in ('LLM_PROVIDER', 'IMAGE_PROVIDER')}
    env.update(CAFECREW_ENV_FILE=str(env_file), CAFECREW_DRY_RUN='1')
    out = subprocess.run(['bash', str(ROOT / 'scripts/run_live.sh')], env=env, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert 'GROQ_API_KEY: có' in out.stdout and 'TAVILY_API_KEY: có' in out.stdout and 'groq' in out.stdout
    assert SECRET not in out.stdout + out.stderr
    env_file.write_text('# empty\n')
    missing = subprocess.run(['bash', str(ROOT / 'scripts/run_live.sh')], env=env, capture_output=True, text=True, timeout=30)
    assert missing.returncode == 1 and 'GROQ_API_KEY: TRỐNG' in missing.stdout


def test_env_file_is_gitignored():
    ignore = (ROOT / '.gitignore').read_text().splitlines()
    assert '.env' in ignore and '!.env.example' in ignore
    example = (ROOT / '.env.example').read_text()
    for name in ('LLM_PROVIDER', 'GROQ_API_KEY', 'TAVILY_API_KEY', 'IMAGE_PROVIDER', 'GEMINI_IMAGE_MODEL',
                 'CAFECREW_SESSION_LIMIT_VND', 'GROQ_TPM'):
        assert name + '=' in example
    assert all(line.split('=', 1)[1] == '' for line in example.splitlines() if line.split('=')[0].endswith('_API_KEY'))


# Groq app turns must fit the per-minute token limit for every agent

FACTS = [dict(name='Dữ kiện ' + str(i), value='Khoảng 40 khách mỗi buổi chiều') for i in range(9)]


class LongWire(Wire):
    """Realistic sizes: three searches, long snippets, a long proposal and nine user facts."""
    def __init__(self, unknowns=()):
        super().__init__(decision([task('research'), task('strategy', evidence=True), task('content', 'strategy_proposal')],
                                  budget_vnd=5000000, facts=FACTS))
        self.unknowns, self.searches = list(unknowns), 0

    def __call__(self, url, key, body):
        if 'tavily' in url:
            self.searches += 1
            return {'results': [{'title': f'Bài viết {self.searches}-{i}', 'url': f'https://example.com/{self.searches}/{i}',
                                 'content': 'Quán cà phê gần trường thường có ưu đãi giờ thấp điểm. ' * 40} for i in range(4)]}
        data = super().__call__(url, key, body)
        output = json.loads(data['choices'][0]['message']['content'])
        name = self.names[-1]
        if name == 'ResearchPlan' and output['queries']:
            query = output['queries'][0]
            output['queries'] = [{**query, 'query': query['query'] + f' góc nhìn {i}'} for i in range(3)]
        elif name == 'StrategyDecisionV1':
            option = output['plan']['options'][0]
            option['costs'] = [{**option['costs'][0], 'item': f'Khoản {i} - mục đích: thử nghiệm', 'calculation': dict(
                quantity=100, unit='ly', unit_price_vnd=10000, discount_percent=None, days=1)} for i in range(4)]
            output['plan']['unknowns'] = self.unknowns
            output['handoff'] += ' Kế hoạch hai tuần gồm ưu đãi giờ thấp điểm và bài đăng.' * 20
        elif name == 'RiskDecisionV1':
            output['issues'] = [dict(id='R1', category='FINANCIAL', severity='MEDIUM', likelihood='MODERATE',
                                     impact='Hiệu quả chưa kiểm chứng', affected_agent='strategy', proposal_element='costs',
                                     correction='Chạy thử 3 ngày rồi mới tăng chi', blocking=False,
                                     constraints=[], evidence_refs=[], supporting_facts=[])]
            output['missing_information'] = self.unknowns  # The reviewer raises them too, so the turn stops to ask.
        data['choices'][0]['message']['content'] = json.dumps(output, ensure_ascii=False)
        return data


def long_turn(monkeypatch, tmp_path, query, previous=None, unknowns=()):
    for name, value in {'LLM_PROVIDER': 'groq', 'IMAGE_PROVIDER': 'none', 'GROQ_API_KEY': SECRET,
                        'TAVILY_API_KEY': 'tvly-' + SECRET}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv('GROQ_TPM', raising=False)
    wire, clock = LongWire(unknowns), Clock()
    monkeypatch.setattr('marketing_team.providers.post', wire)
    provider, _, kwargs = app_live_setup(clock=clock, sleep=clock.sleep)
    state = Engine(provider, artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', **kwargs).run(query, previous)
    return state, wire, clock


LONG_QUERY = ('Nghiên cứu, lập kế hoạch marketing ngân sách 5 triệu đồng và viết caption. Giá vốn 12.000 đồng mỗi ly, '
              'giá bán 35.000 đồng, khoảng 40 khách mỗi buổi chiều.')


def test_all_agents_fit_the_groq_token_limit_with_realistic_sizes(monkeypatch, tmp_path):
    state, wire, clock = long_turn(monkeypatch, tmp_path, LONG_QUERY)
    assert wire.names == ['CoordinatorDecisionV2', 'ResearchPlan', 'ResearchReport', 'StrategyDecisionV1',
                          'RiskDecisionV1', 'CreativeDecisionV1']
    assert state.outcome == 'COMPLETE' and clock.now < 600
    assert all(r['pacing_tokens_counted'] <= 8000 for r in state.telemetry['provider_records'])


def test_answer_turn_also_reaches_creative_within_the_limit(monkeypatch, tmp_path):
    first, _, _ = long_turn(monkeypatch, tmp_path, LONG_QUERY, unknowns=['Chưa rõ doanh thu buổi tối'])
    assert first.outcome == 'WAITING'
    state, wire, clock = long_turn(monkeypatch, tmp_path, 'Tôi chưa có số liệu này.', first, ['Chưa rõ doanh thu buổi tối'])
    assert wire.names[-1] == 'CreativeDecisionV1' and state.outcome == 'PARTIAL' and clock.now < 600


def test_compact_copy_keeps_ids_amounts_and_the_full_trace(monkeypatch, tmp_path):
    state, wire, _ = long_turn(monkeypatch, tmp_path, LONG_QUERY)
    sent = json.loads(wire.requests[-1]['messages'][1]['content'])
    assert set(sent['evidence']) == set(state.evidence)
    assert [c['amount_vnd'] for c in sent['prior_results']['strategy']['costs']] == [1000000] * 4
    assert sent['prior_results']['risk']['review']['issues'][0]['correction'] == 'Chạy thử 3 ngày rồi mới tăng chi'
    review = json.loads(wire.requests[-2]['messages'][1]['content'])
    assert review['prior_results']['research']['research']['findings']
    assert 'research' not in sent['prior_results']  # Creative writes from the reviewed plan.
    assert state.results[Box.RESEARCH].text and state.results[Box.STRATEGY].strategy.plan.options[0].costs


def test_compaction_is_off_outside_the_app():
    assert create_provider('groq').compact_payload is None


def test_sha256_identity_is_kept_but_a_hex_secret_assignment_is_masked():
    from marketing_team.policy import redact
    digest = '1234567890123' + 'ab' * 25 + 'c'
    assert len(digest) == 64 and redact('proposal ' + digest) == 'proposal ' + digest
    assert digest not in redact('api_key=' + digest) and digest not in redact('token: ' + digest)
