"""Coordinator-analysis failures give category-specific, honest messages (I2).

Offline only: urllib is stubbed; no request leaves the process.
"""
import io
import json
import urllib.error
import urllib.request
from email.message import Message

import pytest
from pydantic import BaseModel, ValidationError

from marketing_team.engine import Engine, analysis_failure
from marketing_team.providers import (CallBudgetExceeded, GroqProvider, ProviderError,
                                      safe_schema_error_details)

QUERY = 'Viết caption cho cà phê muối'
API_CONFIG = 'cấu hình API'


def http_error(status, code='', message='private body gsk_doNotExpose12345'):
    return urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions', status,
        'private reason', Message(), io.BytesIO(json.dumps({'error':{'code':code,'message':message}}).encode()))


def reply(content):
    return {'model':'openai/gpt-oss-120b',
            'choices':[{'finish_reason':'stop','message':{'content':content}}],
            'usage':{'prompt_tokens':10,'completion_tokens':10,'total_tokens':20}}


def http_stub(monkeypatch, replies):
    sent = []
    replies = iter(replies)
    def urlopen(request, timeout):
        sent.append(json.loads(request.data))
        item = next(replies)
        if isinstance(item, Exception):
            raise item
        return io.BytesIO(json.dumps(item).encode())
    monkeypatch.setattr(urllib.request, 'urlopen', urlopen)
    return sent


def run(monkeypatch, replies):
    sent = http_stub(monkeypatch, replies)
    provider = GroqProvider(max_api_calls=10)
    provider.key = 'TEST_ONLY_NOT_A_KEY'
    state = Engine(provider, coordinator_prompt='supervisor-v2').run(QUERY)
    return state, sent, provider


def failure_event(state):
    events = [e for e in state.events if e.kind == 'ANALYSIS_FAILED']
    assert len(events) == 1
    return events[0].detail


@pytest.mark.parametrize('status,code,message,category,expected,mentions_config', [
    (400, 'json_validate_failed', 'failed to generate json; additionalproperties', 'schema',
     'không tạo được kết quả theo đúng cấu trúc bắt buộc', False),
    (401, 'invalid_api_key', 'invalid key', 'authentication', 'xác thực hoặc cấu hình mô hình', True),
    (404, 'model_not_found', 'model does not exist', 'unsupported_model', 'xác thực hoặc cấu hình mô hình', True),
    (429, 'rate_limit_exceeded', 'slow down', 'rate_limit', 'giới hạn hạn mức hoặc tốc độ', False),
    (429, 'rate_limit_exceeded', 'tokens per day limit', 'quota', 'giới hạn hạn mức hoặc tốc độ', False),
    (500, 'server_error', 'oops', 'server', 'Không thể phân tích yêu cầu lúc này', False),
    (400, 'invalid_json_schema', 'invalid schema', 'schema', 'Không thể phân tích yêu cầu lúc này', False),
])
def test_provider_failure_categories(monkeypatch, status, code, message, category, expected, mentions_config):
    state, sent, provider = run(monkeypatch, [http_error(status, code, message)])
    assert state.outcome == 'PARTIAL'
    assert expected in state.response
    assert (API_CONFIG in state.response) is mentions_config
    detail = failure_event(state)
    assert detail.startswith('ProviderError; category=' + category)
    # Transport/auth/schema failures are neither retried nor repaired.
    assert len(sent) == len(provider.call_records) == 1
    serialized = json.dumps([e.model_dump(mode='json') for e in state.events], ensure_ascii=False) + state.response
    assert all(secret not in serialized for secret in ('private body', 'private reason', 'gsk_doNotExpose12345'))


def test_invalid_output_after_one_repair_is_a_validation_message(monkeypatch):
    state, sent, provider = run(monkeypatch, [reply('{}'), reply('{}')])
    assert state.outcome == 'PARTIAL'
    assert len(sent) == 2 and [r['phase'] for r in provider.call_records] == ['initial', 'repair']
    assert API_CONFIG not in state.response
    assert 'kế hoạch hợp lệ' in state.response
    assert failure_event(state) == 'ProviderError; category=structured_output'


class _Shape(BaseModel):
    amount: int


def _validation_error():
    with pytest.raises(ValidationError) as caught:
        _Shape.model_validate({'amount':'many'})
    return caught.value


@pytest.mark.parametrize('exc,detail,key_phrase,mentions_config', [
    (ValueError('Budget review dependency cycle'), 'ValueError; category=local_validation', 'kế hoạch hợp lệ', False),
    (None, 'ValidationError; category=local_validation', 'kế hoạch hợp lệ', False),
    (ProviderError('x', category='schema', status=400,
                   schema_details=safe_schema_error_details('json_validate_failed', 'additionalproperties')),
     'ProviderError; category=schema; schema_failure_kind=constrained_generation_failure',
     'đúng cấu trúc bắt buộc', False),
    (ProviderError('x', category='authentication', status=401),
     'ProviderError; category=authentication', 'xác thực', True),
    (ProviderError('x', category='quota', status=429), 'ProviderError; category=quota', 'hạn mức', False),
    (CallBudgetExceeded('Configured API call limit reached'), 'CallBudgetExceeded; category=provider',
     'lúc này', False),
    (RuntimeError('unexpected private text'), 'RuntimeError; category=other', 'lúc này', False),
])
def test_analysis_failure_mapping(exc, detail, key_phrase, mentions_config):
    exc = exc or _validation_error()
    got_detail, message = analysis_failure(exc)
    assert got_detail == detail
    assert key_phrase in message
    assert (API_CONFIG in message) is mentions_config
    assert 'private' not in got_detail + message
