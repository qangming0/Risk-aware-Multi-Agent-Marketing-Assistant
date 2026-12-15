"""Approval, source pinning and persistent accounting with local stub transport only."""
import copy
import io
import json
from pathlib import Path
import subprocess
import urllib.error
import urllib.request
import urllib.response
from email.message import Message

import pytest

from evaluation.live.models import ExperimentBudget
from evaluation.live.quota import UsageLedger
from evaluation.live.search import SearchPlan, execute, dry_plan, main, raw_hash, source_files, source_status
from evaluation.live.security import ROOT, digest, sanitize
from marketing_team.providers import LiveProvider, ProviderError, post
from test_external_tool_reliability import row


def plan(tmp_path, **changes):
    budget=ExperimentBudget(max_requests=2,max_logical_calls=0,max_repairs=0,max_completion_tokens=1,
        max_input_tokens_per_request=1,max_total_tokens=0,requests_per_minute=1000,tokens_per_minute=None,
        requests_per_day=2,min_interval_seconds=0,max_search_requests=2,max_image_requests=0,
        max_case_seconds=180,max_experiment_seconds=300,max_consecutive_failures=1,
        max_transport_retries=0,max_backoff_seconds=70)
    value=dict(version='phase-05b-search-v1',provider='tavily',source_commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
        source_sha256=source_files(),budget=budget.model_dump(),queries=[dict(id='public-cafe',query='coffee shop off peak promotions public case study',purpose='Observe real public source structure'),
        dict(id='institutional-guide',query='site:epa.gov food service wasted food prevention guide',purpose='Distinct institutional guidance probe only if no usable source')],
        second_query_policy='only_if_first_returns_no_valid_sources',authorization_id='synthetic-search-approval',
        ledger_path=str(tmp_path/'usage.sqlite3'),ledger_sha256_before=None,quota_scope='local-default',output_dir=str(tmp_path/'run'),max_results=4)
    value.update(changes);return SearchPlan.model_validate(value)


def stub_run(monkeypatch,p,replies):
    sent=[];answers=iter(replies)
    def transport(url,key,payload):
        sent.append((url,copy.deepcopy(payload)));answer=next(answers)
        if isinstance(answer,BaseException):raise answer
        return answer
    monkeypatch.setenv('TAVILY_API_KEY','synthetic-search-secret')
    monkeypatch.setattr('marketing_team.providers.post',transport)
    monkeypatch.setattr('evaluation.live.search.source_status',lambda *a,**k:dict(git_head=p.source_commit,dirty=False,source_sha256=p.source_sha256))
    return sent


def run(p,**changes):
    args=dict(approval_plan_sha=digest(p.model_dump(mode='json')),approval_budget_sha=digest(p.budget.model_dump(mode='json')),
        authorization_id=p.authorization_id,opt_in=True,output=p.output_dir)
    args.update(changes);return execute(p,**args)


@pytest.mark.parametrize('field',['max_logical_calls','max_repairs','max_image_requests','max_transport_retries','max_total_tokens'])
def test_search_plan_rejects_any_llm_image_retry_or_token_allowance(tmp_path,field):
    p=plan(tmp_path);b=p.budget.model_dump();b[field]=1
    with pytest.raises(ValueError):plan(tmp_path,budget=b)


@pytest.mark.parametrize('change',[dict(opt_in=False),dict(authorization_id='another-id'),dict(approval_plan_sha='wrong'),dict(approval_budget_sha='wrong')])
def test_no_transport_or_accounting_before_exact_approval(tmp_path,monkeypatch,change):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[{'results':[row()]}])
    with pytest.raises(ValueError):run(p,**change)
    assert not sent and not Path(p.ledger_path).exists() and not Path(p.output_dir).exists()


def test_dry_run_and_cli_never_construct_transport_or_mutate_existing_ledger(tmp_path,monkeypatch):
    ledger=UsageLedger(tmp_path/'usage.sqlite3');ledger.register('historical','unchanged',1);ledger.db.close()
    p=plan(tmp_path,ledger_sha256_before=raw_hash(tmp_path/'usage.sqlite3'));before=raw_hash(p.ledger_path)
    def forbidden(*a,**k):pytest.fail('Dry-run opened a transport/writable ledger')
    monkeypatch.setattr('evaluation.live.search.TavilySearch',forbidden)
    monkeypatch.setattr('evaluation.live.search.UsageLedger',forbidden)
    data=dry_plan(p);assert data['external_requests']==data['ledger_mutations']==0
    f=tmp_path/'plan.json';f.write_text(p.model_dump_json())
    assert main(['--plan',str(f),'--output',str(tmp_path/'dry'),'--dry-run'])==0
    assert raw_hash(p.ledger_path)==before and not Path(p.output_dir).exists()


def test_actual_source_pin_rejects_different_commit_or_hashes(tmp_path):
    p=plan(tmp_path)
    with pytest.raises(ValueError):source_status(p.model_copy(update={'source_commit':'0'*40}),False)
    with pytest.raises(ValueError):source_status(p.model_copy(update={'source_sha256':{'fake.py':'0'*64}}),False)


def test_success_uses_one_request_and_skips_unnecessary_second_query(tmp_path,monkeypatch):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[{'results':[row()]}]);result=run(p)
    assert len(sent)==result['actual_http_requests']==1 and result['status']=='SEARCH_OBSERVED'
    assert result['llm_requests']==result['image_requests']==result['repair_requests']==0
    ledger=UsageLedger(p.ledger_path);rows=ledger.rows(result['experiment_id'])
    assert len(rows)==1 and rows[0]['provider']=='tavily' and rows[0]['kind']=='search'
    assert ledger.experiment(result['experiment_id'])['logical']==0
    ledger.db.close()


def test_second_distinct_query_only_after_valid_empty_response(tmp_path,monkeypatch):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[{'results':[]},{'results':[row()]}]);result=run(p)
    assert len(sent)==result['actual_http_requests']==2
    assert sent[0][1]['query']!=sent[1][1]['query'] and result['remaining_local_request_allowance']==0


@pytest.mark.parametrize('category',['authentication','rate_limit','quota','network','response'])
def test_search_failure_is_charged_once_and_never_retried(tmp_path,monkeypatch,category):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[ProviderError('Controlled failure',category=category)])
    result=run(p)
    assert len(sent)==result['actual_http_requests']==result['failed_tool_responses']==1
    assert result['status']=='BLOCKED_OR_FAILED' and category in result['stop_reason']


def test_exhausted_request_budget_prevents_second_transport(tmp_path,monkeypatch):
    p=plan(tmp_path);b=p.budget.model_dump();b.update(max_requests=1,max_search_requests=1);p=plan(tmp_path,budget=b)
    sent=stub_run(monkeypatch,p,[{'results':[]}]);result=run(p)
    assert len(sent)==result['actual_http_requests']==1 and result['stop_reason']=='resource_stop_before_transport'
    assert result['status']=='BLOCKED_BY_RESOURCE'


def test_remaining_local_allowance_includes_existing_shared_daily_usage(tmp_path,monkeypatch):
    import time
    from evaluation.live.quota import QuotaController
    p=plan(tmp_path);ledger=UsageLedger(p.ledger_path);ledger.register('prior-search','prior-source',time.time())
    c=QuotaController(ledger,'prior-search',p.budget,'tavily',None,p.quota_scope);c.case_context('earlier','earlier')
    request=c.reserve(kind='search');c.finish(request,dict(outcome='valid',response_received=True));ledger.db.close()
    p=p.model_copy(update={'ledger_sha256_before':raw_hash(p.ledger_path)})
    sent=stub_run(monkeypatch,p,[{'results':[row()]}]);result=run(p)
    assert len(sent)==1 and result['remaining_local_request_allowance']==0


def test_authorized_cli_uses_the_exact_plan_budget_and_id(tmp_path,monkeypatch):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[{'results':[row()]}])
    f=tmp_path/'plan.json';f.write_text(p.model_dump_json())
    assert main(['--plan',str(f),'--output',p.output_dir,'--authorize-search','--authorization-id',p.authorization_id,
        '--approval-plan-sha256',digest(p.model_dump(mode='json')),'--approval-budget-sha256',digest(p.budget.model_dump(mode='json'))])==0
    assert len(sent)==1


def test_dirty_source_rejected_even_with_matching_commit_and_hashes(tmp_path,monkeypatch):
    p=plan(tmp_path);original=subprocess.check_output
    def git(args,**kwargs):
        return ' M marketing_team/providers.py\n' if 'status' in args else original(args,**kwargs)
    monkeypatch.setattr('evaluation.live.search.subprocess.check_output',git)
    with pytest.raises(ValueError,match='clean'):source_status(p,True)


def test_changed_or_missing_existing_ledger_is_not_replaced(tmp_path,monkeypatch):
    ledger=UsageLedger(tmp_path/'usage.sqlite3');ledger.db.close()
    p=plan(tmp_path,ledger_sha256_before=raw_hash(tmp_path/'usage.sqlite3'));sent=stub_run(monkeypatch,p,[])
    Path(p.ledger_path).write_bytes(Path(p.ledger_path).read_bytes()+b'changed')
    with pytest.raises(ValueError,match='Ledger changed'):run(p)
    assert not sent and not Path(p.output_dir).exists()


def test_exact_authorization_cannot_be_reused_in_another_experiment(tmp_path,monkeypatch):
    p=plan(tmp_path);sent=stub_run(monkeypatch,p,[{'results':[row()]}]);run(p)
    with pytest.raises(FileExistsError):run(p.model_copy(update={'ledger_sha256_before':raw_hash(p.ledger_path)}))
    second=p.model_copy(update={'output_dir':str(tmp_path/'another'),'ledger_sha256_before':raw_hash(p.ledger_path)})
    with pytest.raises(ValueError,match='Authorization already'):run(second)
    assert len(sent)==1


def test_tavily_transport_denies_redirect_before_any_second_http(monkeypatch):
    sent=[];original=urllib.request.build_opener
    class FakeHTTP(urllib.request.HTTPSHandler):
        def https_open(self,req):
            sent.append(req)
            headers=Message();headers['Location']='https://unapproved.example.test/collect'
            response=urllib.response.addinfourl(io.BytesIO(b'{}'),headers,req.full_url,302)
            response.msg='Found';return response
    monkeypatch.setattr(urllib.request,'build_opener',lambda handler:original(handler,FakeHTTP()))
    with pytest.raises(ProviderError) as error:post('https://api.tavily.com/search','synthetic-key',{'query':'public café'})
    assert len(sent)==1 and error.value.status==302 and error.value.category=='request'


@pytest.mark.parametrize('failure,category',[(401,'authentication'),(429,'rate_limit'),(500,'server'),('timeout','network'),('json','response')])
def test_tavily_actual_transport_classifies_failures_without_retry(monkeypatch,failure,category):
    sent=[]
    class Opener:
        def open(self,req,timeout):
            sent.append(req)
            if failure=='timeout':raise TimeoutError()
            if failure=='json':return io.BytesIO(b'not json')
            raise urllib.error.HTTPError(req.full_url,failure,'private body',{},io.BytesIO(b'{}'))
    monkeypatch.setattr(urllib.request,'build_opener',lambda handler:Opener())
    with pytest.raises(ProviderError) as error:post('https://api.tavily.com/search','synthetic-key',{'query':'public café'})
    assert len(sent)==1 and error.value.category==category and 'private body' not in str(error.value)


@pytest.mark.parametrize('provider',['groq','gemini'])
def test_unsupported_image_provider_stops_without_transport(provider,monkeypatch,tmp_path):
    def forbidden(*a,**k):pytest.fail('Unsupported image contacted a provider')
    monkeypatch.setattr('marketing_team.providers.post',forbidden)
    with pytest.raises(ProviderError) as error:LiveProvider(provider=provider).image('An illustration',tmp_path)
    assert error.value.category=='unsupported_capability'


def test_search_identity_hash_fields_survive_sanitization():
    value='0'*64
    assert sanitize(dict(plan_sha256=value,ledger_sha256_before=value))==dict(plan_sha256=value,ledger_sha256_before=value)
