"""Real token limits, one retry for an unfinished JSON answer, missing research, and the owner's answer. No network."""
import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest

from marketing_team import live_config, providers
from marketing_team.engine import Engine
from marketing_team.live_config import GroqPacer, app_live_setup
from marketing_team.models import Box
from marketing_team.owner_answer import owner_notes, owner_prose
from marketing_team.providers import GroqProvider, ProviderError, TransportResponse
from test_live_product import Clock, SECRET
from test_product_output import MESSAGE, REPAIRED, GroqLikeWire

HIGH = {'x-ratelimit-limit-tokens': '250000', 'x-ratelimit-remaining-tokens': '249000', 'x-ratelimit-reset-tokens': '10ms'}
INTERNAL = ('ProviderError', 'research_limits', 'strategy', 'content', 'risk', 'unavailable', 'payload', 'schema')


def generation_error():
    return ProviderError('External API failed: schema', category='schema', status=400, rate_limit_headers={},
                         schema_details={'provider_error_code': 'json_validate_failed',
                                         'schema_failure_kind': 'constrained_generation_failure'})


class LimitWire(GroqLikeWire):
    """GroqLikeWire that reports a token limit and fails chosen calls the way Groq does."""
    def __init__(self, limit=HIGH, fail=None, **edits):
        super().__init__([REPAIRED], **edits)
        self.limit, self.fail, self.search_bodies = limit, dict(fail or {}), []

    def __call__(self, url, key, body):
        if 'tavily' in url:
            self.search_bodies.append(body)
        else:
            name = body['response_format']['json_schema']['name']
            if self.fail.get(name, 0) > 0:
                self.fail[name] -= 1
                self.names.append(name)
                self.requests.append(json.loads(json.dumps(body)))
                raise generation_error()
        return TransportResponse(super().__call__(url, key, body), self.limit, 200)


def turn(monkeypatch, tmp_path, wire, query=MESSAGE, previous=None, tpm='8000'):
    for name, value in {'LLM_PROVIDER': 'groq', 'IMAGE_PROVIDER': 'none', 'GROQ_API_KEY': SECRET, 'GROQ_TPM': tpm,
                        'TAVILY_API_KEY': 'tvly-' + SECRET}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr('marketing_team.providers.post', wire)
    clock = Clock()
    provider, _, kwargs = app_live_setup(clock=clock, sleep=clock.sleep)
    state = Engine(provider, artifact_dir=tmp_path, coordinator_prompt='supervisor-v2', **kwargs).run(query, previous)
    return state, clock


# Token limit

def test_paid_key_is_not_slowed_or_trimmed(monkeypatch, tmp_path):
    wire = LimitWire()
    state, clock = turn(monkeypatch, tmp_path, wire)
    records = state.telemetry['provider_records']
    assert state.outcome == 'COMPLETE' and clock.now == 0
    assert records[0]['completion_cap'] < 8000 and all(r['completion_cap'] == 8000 for r in records[1:])
    assert len(state.evidence) == 9  # Every one of the three searches contributes its sources.
    risk = json.loads(wire.requests[wire.names.index('RiskDecisionV1')]['messages'][1]['content'])
    assert risk['prior_results']['strategy']['text'] == state.results[Box.STRATEGY].text
    assert max(len(e['snippet']) for e in risk['evidence'].values()) == 1000


def test_low_limit_still_trims_and_waits(monkeypatch, tmp_path):
    wire = LimitWire({'x-ratelimit-limit-tokens': '8000'})
    state, clock = turn(monkeypatch, tmp_path, wire)
    assert state.outcome == 'COMPLETE' and clock.now > 0 and len(state.evidence) == 4
    assert all(r['pacing_tokens_counted'] <= 8000 for r in state.telemetry['provider_records'])


def test_reported_limit_wins_over_the_fallback_and_is_remembered():
    pacer = GroqPacer(8000)
    assert pacer.limit() == 8000 and pacer.limit({'x-ratelimit-limit-tokens': 250000}) == 250000
    assert pacer.limit({}) == 250000 and pacer.limit({'x-ratelimit-limit-tokens': 6000}) == 6000


# One bounded retry

def test_unfinished_json_is_retried_once_in_best_effort_mode(monkeypatch, tmp_path):
    wire = LimitWire(fail={'ResearchReport': 1})
    state, _ = turn(monkeypatch, tmp_path, wire)
    rows = [r for r in state.telemetry['provider_records'] if r['schema'] == 'ResearchReport']
    assert [(r['outcome'], r['schema_mode'], r['phase']) for r in rows] == [
        ('provider_error', 'best-effort', 'initial'), ('valid', 'best-effort', 'repair')]
    assert state.outcome == 'COMPLETE' and wire.names[-1] == 'CreativeDecisionV1'


def test_two_failures_leave_research_missing_and_the_plan_goes_on(monkeypatch, tmp_path):
    wire = LimitWire(fail={'ResearchReport': 9})
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert wire.names.count('ResearchReport') == 2  # Bounded: never a third request.
    assert wire.names[-3:] == ['StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1']
    assert state.outcome == 'PARTIAL' and 'kế hoạch chưa dựa trên kết quả nghiên cứu thị trường' in state.response
    assert 'Chưa làm được: nghiên cứu thị trường' in state.response and 'gửi lại' in state.response
    assert not any(word in state.response for word in INTERNAL), state.response
    assert 'ProviderError' in state.product['technical_response']


def test_plan_continues_without_any_evidence_but_never_completes(monkeypatch, tmp_path):
    class NoSearch(LimitWire):
        def __call__(self, url, key, body):
            if 'tavily' in url:
                raise ProviderError('External API failed: network', category='network')
            return super().__call__(url, key, body)
    wire = NoSearch(fail={'ResearchReport': 9})
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert not state.evidence and wire.names[-1] == 'CreativeDecisionV1' and state.outcome == 'PARTIAL'
    assert 'tìm kiếm trên mạng không thành công' in state.response


def test_failure_of_one_agent_does_not_stop_the_key_but_429_does(monkeypatch, tmp_path):
    wire = LimitWire(fail={'CreativeDecisionV1': 9})
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert state.results[Box.STRATEGY].costs and 'Chưa làm được: bài viết' in state.response and state.outcome == 'PARTIAL'

    class Limited(LimitWire):
        def __call__(self, url, key, body):
            if 'tavily' not in url and body['response_format']['json_schema']['name'] == 'ResearchReport':
                self.names.append('ResearchReport')
                raise ProviderError('External API failed: rate_limit', category='rate_limit', status=429)
            return super().__call__(url, key, body)
    limited = Limited()
    state, _ = turn(monkeypatch, tmp_path, limited)
    assert limited.names[-1] == 'ResearchReport' and limited.names.count('ResearchReport') == 1 and state.outcome == 'PARTIAL'


def test_outside_the_app_a_failed_generation_still_stops_the_provider(monkeypatch):
    calls = []

    def post(url, key, body):
        calls.append(body)
        raise generation_error()
    monkeypatch.setattr('marketing_team.providers.post', post)
    provider = GroqProvider(max_api_calls=10, max_completion_tokens=1000)
    Engine(provider, coordinator_prompt='supervisor-v2').run('Lập kế hoạch marketing ngân sách 5 triệu')
    assert len(calls) == 1 and provider.stopped.category == 'schema'


def test_long_failed_generation_is_classified_without_keeping_its_text(monkeypatch):
    body = json.dumps({'error': {'message': "Failed to generate JSON: max completion tokens reached before generating a valid document",
                                 'code': 'json_validate_failed', 'failed_generation': 'bí mật ' * 5000}}).encode()
    assert len(body) > 16384

    def fail(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 400, 'bad', {}, io.BytesIO(body))
    monkeypatch.setattr(providers.urllib.request, 'urlopen', fail)
    with pytest.raises(ProviderError) as error:
        providers.post('https://api.groq.com/openai/v1/chat/completions', SECRET, {})
    assert error.value.category == 'schema'
    assert error.value.schema_details['schema_failure_kind'] == 'constrained_generation_failure'
    assert error.value.generation_failure == {'output_limit_mentioned': True, 'failed_chars': 35000}
    assert 'bí mật' not in json.dumps(error.value.diagnostic(), ensure_ascii=False)


# Sources, facts and the owner's answer

def test_app_search_prefers_vietnam_and_drops_weak_sites(monkeypatch, tmp_path):
    class Weak(LimitWire):
        def __call__(self, url, key, body):
            data = super().__call__(url, key, body)
            if 'tavily' in url:
                data['results'][0]['url'] = 'https://www.studocu.com/vn/document/' + str(self.searches)
                data['results'][1]['url'] = 'https://vn.linkedin.com/in/' + str(self.searches)
            return data
    wire = Weak()
    state, _ = turn(monkeypatch, tmp_path, wire)
    assert all(b['country'] == 'vietnam' and 'studocu.com' in b['exclude_domains'] and b['search_depth'] == 'basic'
               for b in wire.search_bodies)
    assert state.evidence and not any('studocu' in e['url'] or 'linkedin' in e['url'] for e in state.evidence.values())


def test_search_request_is_unchanged_outside_the_app(monkeypatch):
    seen = []
    monkeypatch.setattr('marketing_team.providers.post', lambda url, key, body: seen.append(body) or {'results': []})
    provider = GroqProvider()
    provider.search_key = 'LOCAL_FIXTURE_ONLY'
    provider.search_limited('quán cà phê', 3)
    assert seen == [{'query': 'quán cà phê', 'max_results': 3, 'search_depth': 'basic'}]


def test_plan_is_tied_to_the_requested_research_and_facts_are_tidy(monkeypatch, tmp_path):
    def coordinator(o):
        next(t for t in o['tasks'] if t['task'] == 'strategy')['needs_evidence'] = False
        o['facts'] = [dict(name='Ngân sách', value='5 triệu đồng.'), dict(name='Ngân sách marketing', value='Ngân sách marketing tối đa 5 triệu đồng')]
    state, _ = turn(monkeypatch, tmp_path, LimitWire(CoordinatorDecisionV2=coordinator))
    row = next(r for r in state.analysis.boxes if r.box == Box.STRATEGY)
    assert Box.RESEARCH in row.dependencies
    budget = [i.value for i in state.analysis.information if i.name.startswith('Ngân sách')]
    assert budget == ['5 triệu đồng']


def test_owner_text_drops_internal_notes_and_keeps_vietnamese():
    assert owner_notes(['Chỉ dùng số lượt tìm trong research_limits. Chưa có số liệu cho Thủ Đức.',
                        'Suggested additional queries were not all executed within this task budget',
                        'Research synthesis unavailable: ProviderError',
                        'Publication date unavailable; freshness unknown']) == [
        'Chưa có số liệu cho Thủ Đức.', 'AI đã tìm nguồn nhưng chưa tổng hợp được kết quả.',
        'Một số nguồn không ghi ngày đăng nên có thể đã cũ.']
    assert owner_prose('Giảm 10.000 đồng mỗi ly.\nXem missing_information. Dừng sau 5 ngày.') == 'Giảm 10.000 đồng mỗi ly.\nDừng sau 5 ngày.'


def test_answer_cites_only_used_sources_and_the_caption_is_untouched(monkeypatch, tmp_path):
    state, _ = turn(monkeypatch, tmp_path, LimitWire())
    used = {ref for r in state.results.values() for ref in r.evidence_refs}
    listed = state.response.split('Nguồn:\n')[1]
    assert used and all(f'[{ref}]' in listed for ref in used) and len(listed.splitlines()) == len(used)
    assert state.results[Box.CONTENT].text in state.response
    assert 'Tổng: 4.000.000 đ' in state.response and 'Dự phòng chưa phân bổ: 1.000.000 đ' in state.response


# scripts/live_agent_check.py

def load_script():
    path = Path(__file__).resolve().parents[1] / 'scripts' / 'live_agent_check.py'
    spec = importlib.util.spec_from_file_location('live_agent_check', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def script(monkeypatch):
    for name, value in {'LLM_PROVIDER': 'groq', 'GROQ_MODEL': 'openai/gpt-oss-120b', 'IMAGE_PROVIDER': 'none',
                        'GROQ_API_KEY': SECRET, 'TAVILY_API_KEY': 'tvly-' + SECRET}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(live_config, '_KNOWN_LIMIT', {})
    monkeypatch.setattr(live_config, '_RECENT_REQUESTS', [])
    return load_script()


def real_api(script, bad=(), calls=None):
    """Stands in for Groq and Tavily; `bad` schemas always fail."""
    calls = [] if calls is None else calls

    def post(url, key, body):
        if 'tavily' in url:
            calls.append('search')
            return script.fixture_search(len(calls))
        name = body['response_format']['json_schema']['name']
        calls.append(name)
        if name in bad:
            raise generation_error()
        output = script.FIXTURES[name](json.loads(body['messages'][1]['content']))
        return TransportResponse({'model': body['model'], 'choices': [{'finish_reason': 'stop', 'message': {
            'content': json.dumps(output, ensure_ascii=False)}}], 'usage': {
                'prompt_tokens': 5000, 'completion_tokens': 2000, 'total_tokens': 7000}}, HIGH, 200)
    return post, calls


def test_dry_run_needs_no_api(script, tmp_path):
    def forbidden(*args):
        raise AssertionError('No request may leave in dry mode')
    assert script.main(['dry', '--output', str(tmp_path / 'dry')], real_post=forbidden) == 0


def test_each_agent_is_checked_alone_and_one_failure_does_not_hide_the_rest(script, tmp_path):
    post, calls = real_api(script, bad=('ResearchReport',))
    assert script.main(['agents', '--output', str(tmp_path / 'out'), '--confirm-paid'], real_post=post) == 1
    assert calls == ['CoordinatorDecisionV2', 'ResearchPlan', 'search', 'search', 'search', 'ResearchReport', 'ResearchReport',
                     'StrategyDecisionV1', 'RiskDecisionV1', 'CreativeDecisionV1']
    result = json.loads((tmp_path / 'out' / 'results.json').read_text(encoding='utf-8'))
    assert [c['ok'] for c in result['checks']] == [True, True, False, True, True, True]
    assert result['requests'] == 7 and result['searches'] == 3
    assert all(c['requests'][0]['completion_cap'] == 8000 for c in result['checks'][1:])
    assert not any(SECRET in p.read_text(encoding='utf-8') for p in (tmp_path / 'out').iterdir())


def test_caps_and_hard_stops_end_the_check(script, tmp_path, monkeypatch):
    post, calls = real_api(script)
    monkeypatch.setitem(script.CAPS, 'agents', dict(requests=2, tokens=130000, searches=3, vnd=2500))
    assert script.main(['agents', '--output', str(tmp_path / 'cap'), '--confirm-paid'], real_post=post) == 1
    assert [c for c in calls if c != 'search'] == ['CoordinatorDecisionV2', 'ResearchPlan']

    def limited(url, key, body):
        limited.count += 1
        raise ProviderError('External API failed: rate_limit', category='rate_limit', status=429)
    limited.count = 0
    monkeypatch.setitem(script.CAPS, 'agents', dict(requests=12, tokens=130000, searches=3, vnd=2500))
    assert script.main(['agents', '--output', str(tmp_path / '429'), '--confirm-paid'], real_post=limited) == 1
    assert limited.count == 1


def test_paid_modes_need_confirmation_and_full_mode_reports_the_answer(script, tmp_path):
    post, calls = real_api(script)
    with pytest.raises(SystemExit):
        script.main(['full', '--output', str(tmp_path / 'no')], real_post=post)
    assert not calls
    assert script.main(['full', '--output', str(tmp_path / 'full'), '--confirm-paid'], real_post=post) == 0
    text = (tmp_path / 'full' / 'REPORT_DATA.md').read_text(encoding='utf-8')
    assert 'Lượt 1: COMPLETE' in text and 'Bài viết đề xuất' in text and len(calls) == 9


def test_chat_shows_the_owner_version_and_the_panel_keeps_the_technical_one(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest
    state, _ = turn(monkeypatch, tmp_path, LimitWire(fail={'ResearchReport': 9}))

    def page():
        import streamlit as st
        from ui.response import render_response, render_technical
        with st.container(key='chat'):
            render_response(st.session_state['state'], 'k')
        with st.container(key='panel'):
            render_technical(st.session_state['state'])
    app = AppTest.from_function(page, default_timeout=30)
    app.session_state['state'] = state
    app.run()
    assert not app.exception
    chat = '\n'.join(m.value for m in app.markdown)
    assert 'Chưa làm được: nghiên cứu thị trường' in chat and 'ProviderError' not in chat
    assert any('ProviderError' in c.value for c in app.code)
