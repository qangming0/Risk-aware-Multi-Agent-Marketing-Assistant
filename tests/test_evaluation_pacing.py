"""Fake clocks and urllib stubs only; never perform real requests or waits."""
import io
import json
import urllib.error
from email.message import Message

import pytest

from evaluation.coordinator import main, prompt_text, run_evaluation, write_results
from evaluation.dataset import load_dataset
from marketing_team.models import Analysis, Box, Need, Requirement
from marketing_team.providers import GroqProvider


class Clock:
    now = 0.0
    def __init__(self):
        self.sleeps = []
    def read(self):
        return self.now
    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setenv('GROQ_API_KEY', 'gsk_testOnlyCredential')
    monkeypatch.delenv('GROQ_MODEL', raising=False)
    monkeypatch.setattr('marketing_team.providers.time.monotonic', clock.read)
    monkeypatch.setattr('marketing_team.providers.time.perf_counter', clock.read)
    monkeypatch.setattr('marketing_team.providers.time.sleep', clock.sleep)
    def forbidden(*args, **kwargs):
        pytest.fail('Unexpected HTTP request')
    monkeypatch.setattr('marketing_team.providers.urllib.request.urlopen', forbidden)
    return clock


def valid():
    return Analysis(goal='Viết caption cà phê muối', boxes=[
        Requirement(box=box, necessity=Need.REQUIRED if box == Box.CONTENT else Need.NOT_NEEDED,
                    objective='Viết caption' if box == Box.CONTENT else '',
                    reason='Đáp ứng yêu cầu' if box == Box.CONTENT else '') for box in Box]).model_dump(mode='json')


def envelope(content=None, finish='stop'):
    return {'choices':[{'finish_reason':finish, 'message':{'content':json.dumps(valid()) if content is None else content}}],
            'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15}}


def install_http(monkeypatch, clock, replies, headers=None, processing_seconds=2):
    replies = iter(replies)
    starts = []
    def urlopen(request, timeout):
        assert request.full_url == 'https://api.groq.com/openai/v1/chat/completions'
        assert request.get_header('Authorization') == 'Bearer gsk_testOnlyCredential'
        starts.append(clock.now)
        clock.now += processing_seconds
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        stream = io.BytesIO(json.dumps(reply).encode())
        stream.headers = headers
        return stream
    monkeypatch.setattr('marketing_team.providers.urllib.request.urlopen', urlopen)
    return starts


def quota_error(headers):
    return urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions',429,
        'gsk_secretReason', headers, io.BytesIO(b'{"error":{"code":"rate_limit_exceeded","message":"gsk_secretBody"}}'))


def test_pacing_initial_requests_and_separate_timing(clock,monkeypatch):
    starts = install_http(monkeypatch,clock,[envelope(),envelope()])
    result = run_evaluation(load_dataset()[1][:2],GroqProvider(min_request_interval_seconds=65),prompt_text('current'))
    assert starts == [0,65] and clock.sleeps == [63]
    assert result['metadata']['min_request_interval_seconds'] == 65
    assert result['metadata']['pacing_wait_ms'] == 63000
    assert result['metadata']['request_processing_latency_ms'] == 4000
    assert result['metadata']['end_to_end_duration_ms'] == 67000
    assert [row['latency_ms'] for row in result['cases']] == [2000,65000]
    assert result['metrics']['mean_latency_ms'] == 33500  # Existing definition is unchanged.


def test_repair_pacing_original_failure_and_429_exports(clock,monkeypatch,tmp_path):
    bad = valid()
    bad['boxes'][2]['reason'] = ''
    headers = Message()
    for name,value in {'retry-after':'9', 'x-ratelimit-limit-tokens':'8000',
        'x-ratelimit-remaining-tokens':'0','x-ratelimit-reset-tokens':'9.2s',
        'x-ratelimit-limit-requests':'1000','x-ratelimit-remaining-requests':'999',
        'x-ratelimit-reset-requests':'2h3m', 'Authorization':'gsk_secretHeader'}.items():
        headers[name] = value
    starts = install_http(monkeypatch,clock,[envelope(json.dumps(bad)),quota_error(headers)])
    result = run_evaluation(load_dataset()[1][:3],GroqProvider(min_request_interval_seconds=65),prompt_text('current'))
    assert starts == [0,65] and clock.sleeps == [63]
    first = result['cases'][0]
    assert first['initial_validation']['category'] == 'semantic_validation'
    assert first['initial_validation']['errors'][0]['code'] == 'value_error'
    assert first['initial_validation']['errors'][0]['path'] == ['boxes',2]
    assert first['api_records'][0]['response_received'] is True
    assert first['api_records'][0]['finish_reason'] == 'stop'
    assert first['api_records'][1]['phase'] == 'repair'
    assert first['api_records'][1]['response_received'] is False
    assert first['repair_attempted'] and first['repair_rate_limited']
    assert first['final_validation_outcome'] == 'invalid'
    assert first['diagnostic']['category'] == 'rate_limit'
    assert first['diagnostic']['rate_limit_headers']['retry-after'] == 9
    assert result['cases'][1]['status'] == result['cases'][2]['status'] == 'skipped_provider'
    assert result['metrics']['api_calls'] == 2 and result['metrics']['repair_rate'] == 1
    assert result['metadata']['incomplete_experiment'] is True
    assert result['metadata']['run_status'] == 'partial_provider_failure'
    assert result['metadata']['rate_limit_observations'][0]['headers']['x-ratelimit-reset-tokens'] == '9.2s'
    write_results(result,tmp_path)
    for name in ('report.md','results.json','cases.csv'):
        text = (tmp_path/name).read_text()
        assert 'semantic_validation' in text and 'rate_limit' in text
        assert 'gsk_secret' not in text
    assert 'do not compare' in (tmp_path/'report.md').read_text()


@pytest.mark.parametrize('kind,category', [
    ('json','json_parsing'),('enum','schema_validation'),('semantic','semantic_validation'),
    ('wire','schema_validation'),('empty','empty_response'),('truncated','completion_truncated'),
    ('envelope','response_envelope'),('extra','schema_validation'),('finish','completion_incomplete'),
])
def test_distinct_sanitized_validation_failures(clock,monkeypatch,kind,category):
    data = valid()
    bad = envelope()
    if kind == 'json': bad = envelope('{ gsk_secretInvalidOutput')
    elif kind == 'empty': bad = envelope('')
    elif kind == 'truncated': bad = envelope('gsk_secretInvalidOutput',finish='length')
    elif kind == 'envelope': bad = {}
    elif kind == 'finish': bad = envelope(finish='gsk_secretFinish')
    else:
        if kind == 'enum': data['boxes'][2]['necessity'] = 'gsk_secretLabel'
        elif kind == 'semantic': data['boxes'][2]['reason'] = ''
        elif kind == 'wire': del data['budget_vnd']
        elif kind == 'extra': data['gsk_secretField'] = 'gsk_secretValue'
        bad = envelope(json.dumps(data))
    install_http(monkeypatch,clock,[bad,envelope()])
    result = run_evaluation(load_dataset()[1][:1],GroqProvider(),prompt_text('current'))
    row = result['cases'][0]
    assert row['initial_validation']['category'] == category
    assert row['final_validation_outcome'] == 'valid'
    assert row['repair_attempted'] and not row['repair_rate_limited']
    assert result['metadata']['incomplete_experiment'] is False
    assert 'gsk_secret' not in json.dumps(result)


def test_call_budget_and_terminal_stop_do_not_wait_or_count_extra_calls(clock,monkeypatch):
    starts = install_http(monkeypatch,clock,[envelope('{bad')])
    result = run_evaluation(load_dataset()[1][:2],GroqProvider(max_api_calls=1,min_request_interval_seconds=65),prompt_text('current'))
    assert starts == [0] and clock.sleeps == []
    assert result['metrics']['api_calls'] == 1
    assert [row['status'] for row in result['cases']] == ['incomplete_budget','skipped_budget']
    assert result['cases'][0]['initial_validation']['category'] == 'json_parsing'
    assert result['cases'][0]['repair_attempted'] is False
    assert result['metadata']['run_status'] == 'partial_api_budget'


def test_zero_default_and_elapsed_interval_need_no_wait(clock,monkeypatch):
    starts = install_http(monkeypatch,clock,[envelope(),envelope()],processing_seconds=70)
    provider = GroqProvider(min_request_interval_seconds=65)
    result = run_evaluation(load_dataset()[1][:2],provider,prompt_text('current'))
    assert starts == [0,70] and clock.sleeps == []
    assert result['metadata']['pacing_wait_ms'] == 0
    assert GroqProvider().min_request_interval_seconds == 0


def test_final_invalid_repair_preserves_both_failures_without_extra_requests(clock,monkeypatch):
    starts = install_http(monkeypatch,clock,[envelope('{bad'),envelope('',finish='length')])
    result = run_evaluation(load_dataset()[1][:1],GroqProvider(),prompt_text('current'))
    row = result['cases'][0]
    assert starts == [0,2] and clock.sleeps == []
    assert row['initial_validation']['category'] == 'json_parsing'
    assert row['api_records'][1]['validation']['category'] == 'completion_truncated'
    assert row['final_validation_outcome'] == 'invalid'
    assert result['metadata']['incomplete_experiment']


def test_mock_cli_never_waits_even_with_pacing_argument(clock,tmp_path):
    assert main(['--provider','mock','--limit','2','--min-request-interval-seconds','65','--output',str(tmp_path)]) == 0
    assert clock.sleeps == []
    result = json.loads((tmp_path/'results.json').read_text())
    assert result['metrics']['api_calls'] == 0 and result['metadata']['pacing_wait_ms'] == 0
    assert result['metadata']['min_request_interval_seconds'] == 65


def test_success_headers_are_sanitized_and_recorded(clock,monkeypatch):
    headers = Message()
    headers['x-ratelimit-limit-tokens'] = '8000'
    headers['x-ratelimit-remaining-tokens'] = 'gsk_secretHeader'
    headers['x-ratelimit-reset-tokens'] = '1m2.5s'
    headers['x-ratelimit-reset-requests'] = 'gsk_secretHeader'
    headers['Authorization'] = 'gsk_secretHeader'
    install_http(monkeypatch,clock,[envelope()],headers)
    result = run_evaluation(load_dataset()[1][:1],GroqProvider(),prompt_text('current'))
    assert result['cases'][0]['api_records'][0]['rate_limit_headers'] == {
        'x-ratelimit-limit-tokens':8000,'x-ratelimit-reset-tokens':'1m2.5s'}
    assert 'gsk_secret' not in json.dumps(result)


@pytest.mark.parametrize('seconds',[-1,float('nan'),float('inf'),True,'65'])
def test_invalid_provider_intervals_rejected(seconds):
    with pytest.raises(ValueError):
        GroqProvider(min_request_interval_seconds=seconds)


@pytest.mark.parametrize('seconds',['-1','nan','inf'])
def test_invalid_cli_intervals_rejected(seconds,tmp_path):
    with pytest.raises(SystemExit):
        main(['--provider','mock','--min-request-interval-seconds',seconds,'--output',str(tmp_path)])
