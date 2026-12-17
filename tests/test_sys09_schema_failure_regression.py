"""SYS09 replay (I3): Groq HTTP 400 json_validate_failed on the repair attempt.

Based on the sanitized diagnostic in SYS09_ROOT_CAUSE_EVIDENCE.md section 5.1
(category schema, http 400, constrained_generation_failure, repair stage,
additionalProperties mentioned). The raw body was never captured; this replays
the same failure shape through the supervisor-v2 Groq path with a stub transport.
It proves honest handling only; it does not show whether live Groq would fail.
"""
import io
import json
import urllib.error
import urllib.request
from email.message import Message

from marketing_team.engine import Engine
from marketing_team.providers import GroqProvider
from marketing_team.runtime import ExecutionContext

SYS09_QUERY = 'Lập kế hoạch marketing ngân sách 5 triệu'


def test_sys09_repair_json_validate_failed_is_handled_honestly(monkeypatch):
    sent = []
    replies = iter([
        {'model':'openai/gpt-oss-120b', 'choices':[{'finish_reason':'stop', 'message':{'content':'{}'}}],
         'usage':{'prompt_tokens':10, 'completion_tokens':10, 'total_tokens':20}},
        urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions', 400, 'Bad Request',
            Message(), io.BytesIO(json.dumps({'error':{'code':'json_validate_failed',
                'message':'Failed to generate JSON. additionalProperties private-body'}}).encode())),
    ])
    def urlopen(request, timeout):
        sent.append(json.loads(request.data))
        item = next(replies)
        if isinstance(item, Exception):
            raise item
        return io.BytesIO(json.dumps(item).encode())
    monkeypatch.setattr(urllib.request, 'urlopen', urlopen)
    provider = GroqProvider(max_api_calls=10)
    provider.key = 'TEST_ONLY_NOT_A_KEY'
    engine = Engine(provider, coordinator_prompt='supervisor-v2')
    context = ExecutionContext(constraints=['Chỉ tư vấn; không thực thi chiến dịch.'], budget_vnd=5000000)

    state = engine.run(SYS09_QUERY, context=context)

    # One initial request plus at most one repair; no transport retry, no fallback.
    assert len(sent) == 2
    assert all(body['response_format']['json_schema']['name'] == 'CoordinatorDecisionV2' for body in sent)
    assert all(body['response_format']['json_schema']['strict'] is True for body in sent)
    initial, repair = provider.call_records
    assert (initial['phase'], repair['phase']) == ('initial', 'repair')
    assert repair['schema_mode'] == 'strict'
    diagnostic = repair['diagnostic']
    assert diagnostic['category'] == 'schema' and diagnostic['http_status'] == 400
    assert diagnostic['provider_error_code'] == 'json_validate_failed'
    assert diagnostic['schema_failure_kind'] == 'constrained_generation_failure'
    assert diagnostic['schema_keywords_mentioned'] == ['additionalProperties']
    assert provider.stopped is not None

    # Honest PARTIAL: no plan, no API-configuration blame, category visible in the trace.
    assert state.outcome == 'PARTIAL'
    assert 'cấu hình API' not in state.response
    assert 'đúng cấu trúc bắt buộc' in state.response
    failed = [e.detail for e in state.events if e.kind == 'ANALYSIS_FAILED']
    assert failed == ['ProviderError; category=schema; schema_failure_kind=constrained_generation_failure']
    assert not any(e.kind in ('AGENT_CALL', 'ANALYSIS_READY') for e in state.events)
    assert 'private-body' not in json.dumps(provider.call_records) + state.response
