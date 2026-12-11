"""Deterministic HTTP boundaries only: no real Groq or OpenAI requests."""
import io
import json
import urllib.error
import urllib.request
from email.message import Message

import pytest

from evaluation.coordinator import main, prompt_text, run_evaluation
from evaluation.dataset import load_dataset
from marketing_team.engine import Engine
from marketing_team.models import Analysis, AgentResult, Box, Need, Requirement
from marketing_team.policy import clean
from marketing_team.providers import (
    GroqProvider, LiveProvider, MockProvider, OpenAIProvider, ProviderError,
    ProviderStopped, create_provider, post, retry_after_seconds, strict_schema,
)


@pytest.fixture(autouse=True)
def isolated_configuration(monkeypatch):
    for name in ('LLM_PROVIDER', 'OPENAI_API_KEY', 'GROQ_API_KEY', 'GROQ_MODEL',
                 'OPENAI_MODEL', 'OPENAI_SCHEMA_ENFORCEMENT'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('GROQ_API_KEY', 'gsk_groqTestCredential')
    monkeypatch.setenv('OPENAI_API_KEY', 'sk-openaiTestCredential')
    # Every test must explicitly install its HTTP stub before issuing a request.
    def forbidden(*args, **kwargs):
        pytest.fail('Unexpected network access')
    monkeypatch.setattr(urllib.request, 'urlopen', forbidden)


def response(value, usage=None):
    return {'choices':[{'finish_reason':'stop', 'message':{'content':value}}],
            'usage':usage, 'model':'server-reported-model'}


def http_stub(monkeypatch, replies):
    sent = []
    replies = iter(replies)
    def urlopen(request, timeout):
        sent.append((request, json.loads(request.data)))
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())
    monkeypatch.setattr(urllib.request, 'urlopen', urlopen)
    return sent


def http_error(status, code='', message='private body gsk_doNotExpose12345', retry=None):
    headers = Message()
    if retry is not None:
        headers['Retry-After'] = retry
    return urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions', status,
        'private reason', headers, io.BytesIO(json.dumps({'error':{'code':code,'message':message}}).encode()))


def valid_analysis():
    return Analysis(goal='Viết caption cà phê muối', boxes=[
        Requirement(box=box, necessity=Need.REQUIRED if box == Box.CONTENT else Need.NOT_NEEDED,
                    objective='Viết caption' if box == Box.CONTENT else '',
                    reason='Người dùng yêu cầu' if box == Box.CONTENT else '') for box in Box])


def test_configuration_and_explicit_selection(monkeypatch):
    assert isinstance(create_provider(), OpenAIProvider)
    monkeypatch.setenv('LLM_PROVIDER', 'groq')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-20b')
    monkeypatch.setenv('OPENAI_SCHEMA_ENFORCEMENT', 'false')
    provider = create_provider()
    assert isinstance(provider, GroqProvider)
    assert provider.model == 'openai/gpt-oss-20b' and provider.schema_enforcement
    assert LiveProvider().name == 'groq'
    assert isinstance(create_provider('openai'), OpenAIProvider)
    assert isinstance(create_provider('mock'), MockProvider)
    monkeypatch.setenv('LLM_PROVIDER', 'unknown')
    with pytest.raises(ValueError):
        create_provider()


@pytest.mark.parametrize('provider_cls,host,key', [
    (GroqProvider,'https://api.groq.com/openai/v1','gsk_groqTestCredential'),
    (OpenAIProvider,'https://api.openai.com/v1','sk-openaiTestCredential'),
])
def test_credential_routing_and_actual_request(provider_cls,host,key,monkeypatch):
    sent = http_stub(monkeypatch, [response(AgentResult(text='Bản nháp').model_dump_json())])
    provider = provider_cls(max_api_calls=1, max_completion_tokens=800)
    provider.structured('Tư vấn', {'query':'Viết caption'}, AgentResult)
    request,payload = sent[0]
    assert request.full_url == host + '/chat/completions'
    assert request.get_header('Authorization') == 'Bearer ' + key
    assert payload['response_format']['json_schema']['strict'] is True
    assert payload['max_completion_tokens'] == 800
    assert provider.call_records[0]['provider'] == provider.name
    assert provider.call_records[0]['model'] == provider.model
    assert provider.call_records[0]['response_model'] == 'server-reported-model'
    # Authorization is deliberately not copied into redirect requests by urllib.
    assert 'Authorization' not in request.headers


def test_groq_missing_key_never_uses_openai_key(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    with pytest.raises(ProviderError) as error:
        GroqProvider().structured('Tư vấn', {}, AgentResult)
    assert error.value.category == 'authentication'


def test_confirmed_transport_headers_and_redirect_protection(monkeypatch):
    sent = http_stub(monkeypatch, [response(AgentResult(text='Bản nháp hợp lệ').model_dump_json())])
    GroqProvider().structured('Tư vấn', {}, AgentResult)
    request = sent[0][0]
    assert request.get_header('Content-type') == 'application/json'
    assert request.get_header('Accept') == 'application/json'
    assert request.get_header('User-agent') == 'CS311-Marketing-Assistant/0.4.1'
    redirected = urllib.request.HTTPRedirectHandler().redirect_request(
        request, None, 303, 'See Other', {}, 'https://api.openai.com/redirect')
    assert request.get_header('Authorization') == 'Bearer gsk_groqTestCredential'
    assert redirected.get_header('Authorization') is None


@pytest.mark.parametrize('content_type,body', [
    ('text/plain', b'error code: 1010\nprivate-body gsk_doNotExpose12345'),
    ('text/html', b'<title>Cloudflare Error 1010</title>private-body gsk_doNotExpose12345'),
])
def test_cloudflare_1010_sanitized_and_stops_evaluation(content_type,body,monkeypatch):
    headers = Message()
    headers['Content-Type'] = content_type
    failure = urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions',
        403, 'private-reason', headers, io.BytesIO(body))
    sent = http_stub(monkeypatch, [failure])
    result = run_evaluation(load_dataset()[1][:2], GroqProvider(), prompt_text('current'))
    first, second = result['cases']
    assert first['diagnostic'] == {
        'category':'cloudflare_1010', 'http_status':403, 'retry_after_seconds':None}
    assert first['api_records'][0]['diagnostic'] == first['diagnostic']
    assert first['status'] == 'provider_failure'
    assert second['status'] == 'skipped_provider' and second['score'] is None
    assert result['metrics']['api_calls'] == len(sent) == 1
    assert result['metrics']['repair_rate'] == 0
    serialized = json.dumps(result)
    assert all(secret not in serialized for secret in ('private-body', 'private-reason', 'gsk_doNotExpose12345'))


def test_plain_403_without_1010_remains_authentication(monkeypatch):
    failure = urllib.error.HTTPError('https://api.groq.com/openai/v1/chat/completions',
        403, 'Forbidden', Message(), io.BytesIO(b'Forbidden private-body; request ID 1010'))
    http_stub(monkeypatch, [failure])
    with pytest.raises(ProviderError) as error:
        GroqProvider().structured('Tư vấn', {}, AgentResult)
    assert error.value.category == 'authentication'
    assert 'private-body' not in str(error.value)


@pytest.mark.parametrize('schema', [Analysis, AgentResult])
def test_actual_application_schemas_preserve_groq_strict_contract(schema):
    wire = strict_schema(schema)
    def walk(node):
        if isinstance(node, dict):
            assert 'default' not in node
            if node.get('type') == 'object':
                assert node['additionalProperties'] is False
                assert set(node['required']) == set(node['properties'])
            if '$ref' in node:
                assert node['$ref'].startswith('#/$defs/')
                assert node['$ref'].split('/')[-1] in wire['$defs']
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
    walk(wire)
    assert 'minLength' in json.dumps(wire) and 'minimum' in json.dumps(wire)


def test_semantic_repair_and_observed_usage(monkeypatch):
    invalid = valid_analysis().model_dump(mode='json')
    invalid['boxes'][2]['reason'] = ''  # JSON/schema shape is valid; semantic contract fails.
    sent = http_stub(monkeypatch, [
        response(json.dumps(invalid), {'prompt_tokens':10,'completion_tokens':2,'total_tokens':12}),
        response(valid_analysis().model_dump_json(), {'prompt_tokens':20,'completion_tokens':4,'total_tokens':24}),
    ])
    provider = GroqProvider(max_api_calls=2)
    result = run_evaluation(load_dataset()[1][:1],provider,prompt_text('current'))
    assert result['metrics']['api_calls'] == 2
    assert result['metrics']['repair_rate'] == 1
    assert result['metrics']['reported_tokens']['total_tokens'] == 36
    assert [r['outcome'] for r in provider.call_records] == ['invalid_output','valid']
    assert len(sent[1][1]['messages']) == 3
    assert result['metadata']['provider'] == 'groq'
    assert result['cases'][0]['model'] == 'openai/gpt-oss-120b'


def test_repair_is_bounded_and_invalid_text_is_not_echoed(monkeypatch):
    sent = http_stub(monkeypatch,[response('private-invalid-output')]*2)
    provider = GroqProvider()
    with pytest.raises(ProviderError) as error:
        provider.structured('Tư vấn',{},AgentResult)
    assert len(sent) == len(provider.call_records) == 2
    assert error.value.category == 'structured_output'
    assert 'private-invalid-output' not in json.dumps(sent[-1][1])


@pytest.mark.parametrize('status,code,message,category', [
    (401,'','','authentication'), (403,'','','authentication'),
    (429,'insufficient_quota','','quota'), (429,'','Daily limit exhausted','quota'),
    (429,'rate_limit_exceeded','','rate_limit'),
    (404,'model_not_found','','unsupported_model'),
    (400,'','Model does not support response_format schema','schema'),
    (422,'json_validate_failed','','schema'),
    (500,'','','server'), (400,'','','request'),
])
def test_sanitized_http_errors_no_retry_and_attempt_accounting(status,code,message,category,monkeypatch):
    sent = http_stub(monkeypatch,[http_error(status,code,message + ' private-secret',retry='12')])
    provider = GroqProvider()
    with pytest.raises(ProviderError) as error:
        provider.structured('Tư vấn',{},AgentResult)
    assert error.value.category == category and error.value.retry_after == 12
    assert len(sent) == len(provider.call_records) == 1
    assert provider.call_records[0]['diagnostic']['http_status'] == status
    assert 'private-secret' not in str(error.value) + json.dumps(provider.call_records)
    if category in ('authentication','quota','rate_limit','unsupported_model','schema'):
        with pytest.raises(ProviderStopped):
            provider.structured('Tư vấn',{},AgentResult)
        assert len(sent) == len(provider.call_records) == 1


def test_network_failure_is_sanitized(monkeypatch):
    sent = http_stub(monkeypatch,[urllib.error.URLError('private-secret')])
    provider = GroqProvider()
    with pytest.raises(ProviderError) as error:
        provider.structured('Tư vấn',{},AgentResult)
    assert error.value.category == 'network' and len(sent) == 1
    assert 'private-secret' not in str(error.value)


@pytest.mark.parametrize('value,expected', [('2.5',2.5),('-1',0),('NaN',None),('bad',None),(None,None)])
def test_retry_after_numeric_and_invalid_values(value,expected):
    assert retry_after_seconds(value) == expected


def test_retry_after_http_date():
    assert retry_after_seconds('Fri, 01 Jan 2100 00:00:00 GMT') > 0


def test_groq_cannot_fall_back_to_paid_images(tmp_path):
    with pytest.raises(ProviderError) as error:
        GroqProvider().image('Coffee cup',tmp_path)
    assert error.value.category == 'unsupported_capability'
    assert not list(tmp_path.iterdir())


def test_cli_rate_limit_stops_remaining_cases_and_exports_diagnostics(tmp_path,monkeypatch):
    sent = http_stub(monkeypatch,[http_error(429,'rate_limit_exceeded',retry='15')])
    assert main(['--provider','groq','--limit','3','--output',str(tmp_path)]) == 1
    result = json.loads((tmp_path/'results.json').read_text())
    assert result['metadata']['provider'] == 'groq'
    assert result['metadata']['model'] == 'openai/gpt-oss-120b'
    assert result['metadata']['run_status'] == 'partial_provider_failure'
    assert result['metrics']['api_calls'] == len(sent) == 1
    assert result['metrics']['attempted_cases'] == 1
    assert [row['status'] for row in result['cases']] == ['provider_failure','skipped_provider','skipped_provider']
    assert result['cases'][1]['score'] is None
    for name in ('report.md','cases.csv','results.json'):
        text = (tmp_path/name).read_text()
        assert 'rate_limit' in text and '15' in text
        assert 'gsk_' not in text and 'private' not in text


def test_groq_missing_credentials_report_and_no_overwrite(tmp_path,monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    monkeypatch.setenv('LLM_PROVIDER','groq')
    args = ['--provider','live','--output',str(tmp_path)]
    assert main(args) == 2
    original = (tmp_path/'results.json').read_bytes()
    result = json.loads(original)
    assert result['metadata']['provider'] == 'groq'
    assert result['metrics']['api_calls'] == 0
    with pytest.raises(SystemExit):
        main(args)
    assert original == (tmp_path/'results.json').read_bytes()


def test_groq_repair_respects_shared_call_cap(monkeypatch):
    sent = http_stub(monkeypatch,[response('{bad')])
    result = run_evaluation(load_dataset()[1][:2],GroqProvider(max_api_calls=1),prompt_text('current'))
    assert result['metrics']['api_calls'] == len(sent) == 1
    assert [r['status'] for r in result['cases']] == ['incomplete_budget','skipped_budget']
    assert result['metrics']['repair_rate'] == 0


def test_groq_key_redacted_from_application_inputs():
    assert 'gsk_' not in clean({'query':'gsk_sensitiveExample12345'})['query']


def test_groq_runs_through_existing_sequential_engine(tmp_path,monkeypatch):
    direct = valid_analysis().model_dump(mode='json')
    for row in direct['boxes']:
        row.update(necessity='REQUIRED' if row['box']=='direct_response' else 'NOT_NEEDED',
                   objective='Giải thích marketing truyền miệng',reason='Trả lời khái niệm')
    sent = http_stub(monkeypatch,[response(json.dumps(direct)),response(AgentResult(text='Một lời giới thiệu từ khách quen.').model_dump_json())])
    state = Engine(GroqProvider(max_api_calls=2),artifact_dir=tmp_path).run('Marketing truyền miệng là gì?')
    assert state.outcome == 'COMPLETE' and state.mode == 'live'
    assert len(sent) == 2
