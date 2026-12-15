"""External tool contract/security tests. Transport stubs only, never API authorization."""
import io
import json
import urllib.error
from datetime import datetime

import pytest

from marketing_team.engine import Engine
from marketing_team.models import State
from marketing_team.providers import LiveProvider, ProviderError


def row(**changes):
    value=dict(title='Public fixture',url='https://example.test/guide?id=42',content='Public café guidance.')
    value.update(changes)
    return value


def search_stub(monkeypatch,data):
    sent=[]
    def post(url,key,payload):
        sent.append((url,payload))
        if isinstance(data,Exception):raise data
        return data
    monkeypatch.setattr('marketing_team.providers.post',post)
    provider=LiveProvider(provider='groq');provider.search_key='synthetic-tavily-test'
    return provider,sent


@pytest.mark.parametrize('data',[None,[],{}, {'results':None},{'results':'wrong'}])
def test_tavily_malformed_envelopes_fail_with_sanitized_provider_error(monkeypatch,data):
    provider,sent=search_stub(monkeypatch,data)
    with pytest.raises(ProviderError) as error:provider.search_limited('public coffee shop guidance',2)
    assert error.value.category=='response' and len(sent)==1


def test_tavily_actual_response_is_bounded_even_when_server_ignores_limit(monkeypatch):
    provider,sent=search_stub(monkeypatch,{'results':[row(url='https://example.test/'+str(n)) for n in range(8)]})
    result=provider.search_limited('public café guidance',2)
    assert len(result)==2 and sent[0][1]['max_results']==2


@pytest.mark.parametrize('url',['https://user:password@example.test/guide','https://example.test/?token=private-test-value','http://127.0.0.1/private','https://localhost/private'])
def test_tavily_rejects_sensitive_or_private_source_locators(monkeypatch,url):
    provider,_=search_stub(monkeypatch,{'results':[row(url=url)]})
    assert provider.search_limited('public café guidance',2)==[]


@pytest.mark.parametrize('bad',[None,'wrong',42,{'title':None,'url':None,'content':None},row(title=42),row(content=[]),row(content='')])
def test_tavily_invalid_rows_never_become_invented_evidence(monkeypatch,bad):
    provider,_=search_stub(monkeypatch,{'results':[bad,row()]})
    result=provider.search_limited('public café guidance',2)
    assert len(result)==1 and result[0]['title']=='Public fixture'


@pytest.mark.parametrize('query',['','  ','contact person@example.test','TAVILY_API_KEY=private-test-value'])
def test_tavily_unsafe_or_empty_query_fails_before_transport(monkeypatch,query):
    provider,sent=search_stub(monkeypatch,{'results':[]})
    with pytest.raises((ValueError,ProviderError)):provider.search_limited(query,2)
    assert not sent


@pytest.mark.parametrize('limit',[0,-1,True,5])
def test_tavily_invalid_request_limits_fail_before_transport(monkeypatch,limit):
    provider,sent=search_stub(monkeypatch,{'results':[]})
    with pytest.raises((ValueError,ProviderError)):provider.search_limited('public café guidance',limit)
    assert not sent


@pytest.mark.parametrize('published',[None,'bad source date','2024-02-29'])
def test_tavily_retrieval_is_not_publication_and_invalid_dates_remain_unknown(monkeypatch,published):
    provider,_=search_stub(monkeypatch,{'results':[row(published_date=published,updated_date='2024-03-01')]})
    item=provider.search_limited('public café guidance',2)[0]
    assert item['published_at']==('2024-02-29' if published=='2024-02-29' else None)
    assert item['updated_at']=='2024-03-01'
    assert datetime.fromisoformat(item['retrieved_at']).tzinfo is not None
    assert item['published_at']!=item['retrieved_at']


@pytest.mark.parametrize('category',['authentication','quota','unsupported_capability','response'])
def test_engine_does_not_retry_terminal_external_tool_failures(monkeypatch,category):
    provider,sent=search_stub(monkeypatch,ProviderError('Controlled failure',category=category))
    state=State(session_id='terminal-tool',query='public café guidance')
    with pytest.raises(ProviderError):Engine(provider).call_tool(state,'research','search',state.query)
    assert len(sent)==state.counters['search']==1
    assert not any(e.kind=='TOOL_RETRY' for e in state.events)


def test_tavily_empty_success_is_not_fabricated_evidence(monkeypatch):
    provider,_=search_stub(monkeypatch,{'results':[]})
    assert provider.search_limited('public café guidance',2)==[]


@pytest.mark.parametrize('field',['url','title','content'])
def test_source_echo_of_actual_search_key_never_reaches_agent_context(monkeypatch,field):
    secret='synthetic-tavily-test'
    value='https://example.test/source?x='+secret if field=='url' else 'Public snippet '+secret
    provider,_=search_stub(monkeypatch,{'results':[row(**{field:value})]})
    result=provider.search_limited('public café guidance',2)
    assert secret not in json.dumps(result)
