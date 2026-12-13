import pytest
from marketing_team.models import AgentResult
from marketing_team.providers import create_provider, ProviderError
from test_groq_provider import http_stub, response


def test_gemini_local_validation_and_repair(monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY', 'google-test-key')
    sent = http_stub(monkeypatch, [response('invalid'), response(AgentResult(text='Sample marketing caption').model_dump_json())])
    provider = create_provider('gemini', max_completion_tokens=800)
    assert provider.structured('Test', {}, AgentResult).text == 'Sample marketing caption'
    assert len(sent) == 2
    for request, body in sent:
        assert request.full_url == 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'
        assert request.get_header('Authorization') == 'Bearer google-test-key'
        assert body['response_format'] == {'type':'json_object'}
        assert 'properties' in body['messages'][0]['content']
        assert body['max_tokens'] == 800
    assert all(r['schema_mode'] == 'json-object-local-validation' for r in provider.call_records)


def test_gemini_requires_own_key(monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    with pytest.raises(ProviderError) as error:
        create_provider('gemini').structured('Test', {}, AgentResult)
    assert error.value.category == 'authentication'
