"""Stage 3 infrastructure tests: HTTP stubs/fake clocks only, no real API authorization."""
import json
from pathlib import Path
import time
import pytest
from marketing_team.agents import mock_analysis
from marketing_team.models import Analysis,AgentResult
from marketing_team.providers import ProviderError
from evaluation.live.models import ExperimentBudget,RunSettings
from evaluation.live.quota import UsageLedger,QuotaController,QuotaStop
from evaluation.live.provider import ExperimentProvider
from evaluation.live.security import digest,authorize,content_only
from evaluation.live.runner import run,plan
from evaluation.live.cases import load
from evaluation.live.schemas import inventory
from evaluation.live.__main__ import main

ROOT=Path(__file__).resolve().parents[1]


def budget(**changes):
    base=json.loads((ROOT/'evaluation/live/proposed-smoke-budget.json').read_text())
    base.update(max_requests=20,max_logical_calls=20,max_repairs=10,max_input_tokens_per_request=100000,
        max_total_tokens=3000000,requests_per_minute=1000,tokens_per_minute=None,requests_per_day=1000,
        min_interval_seconds=0,max_case_seconds=500,max_experiment_seconds=10000,max_consecutive_failures=3,
        max_transport_retries=0,max_backoff_seconds=100)
    base.update(changes);return ExperimentBudget(**base)


class Clock:
    def __init__(self):self.now=1000000.;self.waits=[]
    def read(self):return self.now
    def sleep(self,s):self.waits.append(s);self.now+=s


@pytest.fixture(autouse=True)
def transport_guard(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','gsk_stage3FakeCredentialOnly123456789')
    monkeypatch.setenv('OPENAI_API_KEY','sk-stage3FakeCredentialOnly123456789')
    def forbidden(*args,**kwargs):pytest.fail('Unexpected real transport')
    monkeypatch.setattr('marketing_team.providers.post',forbidden)


def controller(tmp_path,b=None,clock=None,exp='test'):
    clock=clock or Clock();ledger=UsageLedger(tmp_path/'usage.sqlite3')
    ledger.register(exp,'identity',clock.read())
    c=QuotaController(ledger,exp,b or budget(),'groq','openai/gpt-oss-120b',clock=clock.read,sleep=clock.sleep)
    c.case_context('case-1','unit-1');return c,clock


def response(content=None,usage=True,model='observed-model',finish='stop'):
    return {'choices':[{'finish_reason':finish,'message':{'content':content or mock_analysis('Viết caption',[]).model_dump_json(),
                           'reasoning_content':'PRIVATE THOUGHT MUST NOT BE STORED'}}],
            'model':model,'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15} if usage else None}


def settings(suite='coordinator',**kwargs):return RunSettings(suite=suite,provider='groq',model='openai/gpt-oss-120b',**kwargs)


def install(monkeypatch,replies):
    sent=[];answers=iter(replies)
    def post(url,key,payload):
        sent.append((url,payload));item=next(answers)
        if isinstance(item,BaseException):raise item
        return item
    monkeypatch.setattr('marketing_team.providers.post',post);return sent


@pytest.mark.parametrize('missing',['max_requests','max_repairs','requests_per_minute','max_total_tokens','max_search_requests','max_image_requests'])
def test_live_budget_is_complete_and_explicit(missing):
    data=budget().model_dump();data.pop(missing)
    with pytest.raises(ValueError):ExperimentBudget(**data)


@pytest.mark.parametrize('opt,approval,auth',[(False,True,'user'),(True,False,'user'),(True,True,'')])
def test_explicit_authorization_gate(opt,approval,auth):
    b=budget()
    with pytest.raises(ValueError):authorize(settings(),b,opt_in=opt,approval_sha=digest(b.model_dump()) if approval else '',authorization_id=auth)


def test_missing_credentials_not_substituted(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY')
    with pytest.raises(ValueError):authorize(settings(),budget(),opt_in=True,approval_sha=digest(budget().model_dump()),authorization_id='test')


def test_dry_run_no_provider_or_ledger(tmp_path,monkeypatch,capsys):
    def forbidden(*a,**k):pytest.fail('Dry run constructed live provider')
    monkeypatch.setattr('evaluation.live.runner.ExperimentProvider',forbidden)
    out=tmp_path/'dry'
    assert main(['--provider','groq','--model','openai/gpt-oss-120b','--dry-run','--case','dev-01',
        '--budget',str(ROOT/'evaluation/live/proposed-smoke-budget.json'),'--output',str(out)])==0
    data=json.loads((out/'dry-run.json').read_text())
    assert data['external_requests']==0 and data['conservative_maximum_physical_attempts']==2
    assert not list(tmp_path.rglob('*.sqlite3'))


def test_missing_budget_rejected_before_output(tmp_path):
    with pytest.raises(SystemExit) as e:main(['--provider','groq','--model','model','--authorize-live','--output',str(tmp_path/'bad')])
    assert e.value.code==2 and not (tmp_path/'bad').exists()


@pytest.mark.parametrize('schema_name',['Analysis','ResearchPlan','ResearchReport','StrategyReport','ReviewReport','CreativeReport','AgentResult','SingleDecision','SystemAnswer'])
def test_wire_schema_inventory_is_closed_and_unverified(schema_name):
    report=inventory()[schema_name]
    assert report['objects_visited']>0 and report['live_compatibility']=='UNVERIFIED'


def test_actual_repair_and_raw_response_redaction(tmp_path,monkeypatch):
    c,clock=controller(tmp_path,budget(max_consecutive_failures=1))
    p=ExperimentProvider(settings(),c)
    sent=install(monkeypatch,[response('{bad gsk_stage3FakeCredentialOnly123456789'),response()])
    p.structured('Coordinator',{'query':'Viết caption'},Analysis)
    rows=c.ledger.rows(c.exp)
    assert len(sent)==len(rows)==2 and [r['repair'] for r in rows]==[0,1]
    assert [r['status'] for r in rows]==['invalid_output','valid']
    assert rows[0]['raw_content']=='{bad [REDACTED]'
    assert 'PRIVATE THOUGHT' not in json.dumps(rows)
    assert sum(r['total_tokens'] for r in rows)==30
    assert c.ledger.experiment(c.exp)['stop_reason'] is None


@pytest.mark.parametrize('cap',[0,1,2])
def test_physical_and_repair_caps_are_shared(tmp_path,monkeypatch,cap):
    c,_=controller(tmp_path,budget(max_requests=cap,max_repairs=0))
    p=ExperimentProvider(settings(),c);sent=install(monkeypatch,[response('{bad')])
    with pytest.raises(ProviderError):p.structured('Coordinator',{},Analysis)
    assert len(sent)==min(cap,1)==len(c.ledger.rows(c.exp))


@pytest.mark.parametrize('category',['authentication','quota','schema','unsupported_model'])
def test_terminal_failures_never_retry(tmp_path,monkeypatch,category):
    c,_=controller(tmp_path,budget(max_transport_retries=3))
    sent=install(monkeypatch,[ProviderError('Sanitized error',category=category,status=429 if category=='quota' else 401)])
    with pytest.raises(ProviderError):ExperimentProvider(settings(),c).structured('Coordinator',{},Analysis)
    assert len(sent)==1 and c.ledger.experiment(c.exp)['stop_reason']==category


def test_429_retry_after_bounded_and_every_attempt_recorded(tmp_path,monkeypatch):
    c,clock=controller(tmp_path,budget(max_transport_retries=1))
    sent=install(monkeypatch,[ProviderError('Rate limit',category='rate_limit',status=429,retry_after=9),response()])
    p=ExperimentProvider(settings(),c);p.structured('Coordinator',{},Analysis)
    assert len(sent)==2 and sum(clock.waits)>=9
    rows=c.ledger.rows(c.exp)
    assert rows[0]['category']=='rate_limit' and rows[1]['retry_reason']=='bounded_transport_retry'


def test_retry_after_not_shortened_to_fit_budget(tmp_path,monkeypatch):
    c,clock=controller(tmp_path,budget(max_transport_retries=1,max_backoff_seconds=3))
    sent=install(monkeypatch,[ProviderError('Rate',category='rate_limit',status=429,retry_after=20)])
    with pytest.raises(ProviderError):ExperimentProvider(settings(),c).structured('C',{},Analysis)
    assert len(sent)==1 and not clock.waits


@pytest.mark.parametrize('limit', ['requests_per_minute','tokens_per_minute','requests_per_day','max_total_tokens'])
def test_local_quota_enforcement(tmp_path,limit):
    change={limit:1 if limit!='tokens_per_minute' else 104000}
    c,clock=controller(tmp_path,budget(**change))
    if limit=='max_total_tokens':
        with pytest.raises(QuotaStop):c.reserve()
        return
    c.reserve()
    if limit=='requests_per_day':
        with pytest.raises(QuotaStop):c.reserve()
    else:
        c.reserve();assert sum(clock.waits)>=60


def test_crashed_attempt_retains_reservation(tmp_path):
    c,_=controller(tmp_path,budget(max_requests=1))
    request=c.reserve()
    same=UsageLedger(tmp_path/'usage.sqlite3')
    assert same.rows(c.exp)[0]['status']=='started' and same.rows(c.exp)[0]['charge_tokens']==104000
    with pytest.raises(QuotaStop):c.reserve()


def test_missing_usage_keeps_conservative_token_charge(tmp_path,monkeypatch):
    c,_=controller(tmp_path);install(monkeypatch,[response(usage=False)])
    ExperimentProvider(settings(),c).structured('C',{},Analysis)
    row=c.ledger.rows(c.exp)[0]
    assert row['total_tokens'] is None and row['charge_tokens']==104000


def test_provider_model_change_stops_experiment(tmp_path,monkeypatch):
    c,_=controller(tmp_path);install(monkeypatch,[response(model='v1'),response(model='v2')])
    p=ExperimentProvider(settings(),c)
    p.structured('C',{},Analysis);p.structured('C',{},Analysis)
    assert c.ledger.experiment(c.exp)['stop_reason']=='response_model_changed'


def test_input_bound_and_deadline_prevent_transport(tmp_path,monkeypatch):
    c,clock=controller(tmp_path,budget(max_input_tokens_per_request=1))
    with pytest.raises(QuotaStop):ExperimentProvider(settings(),c).structured('C',{},Analysis)
    assert not c.ledger.rows(c.exp)
    clock.now+=10001
    with pytest.raises(QuotaStop):c.reserve()


def test_content_capture_never_keeps_private_provider_fields():
    raw=response(json.dumps({'text':'Safe','chain_of_thought':'private','reasoning_content':'private'}))
    value=content_only(raw)
    assert 'private' not in value and 'OMITTED_PRIVATE_FIELD' in value


def test_schema_owned_hashes_survive_content_redaction():
    from evaluation.live.security import sanitize
    value='a'+'12345678901234567890'+'b'*43
    assert len(value)==64
    data={'identity_sha256':value,'source_sha256':{'file.py':value},'text':'Phone: 0912345678'}
    clean=sanitize(data)
    assert clean['identity_sha256']==value and clean['source_sha256']['file.py']==value
    assert '0912345678' not in clean['text']


def test_per_unit_caps_count_repairs_and_persisted_logical_calls(tmp_path,monkeypatch):
    c,_=controller(tmp_path);c.per_case_requests=1;c.per_case_logical_calls=1
    p=ExperimentProvider(settings(),c);sent=install(monkeypatch,[response('{bad')])
    with pytest.raises(QuotaStop):p.structured('C',{},Analysis)
    assert len(sent)==1
    with pytest.raises(QuotaStop):c.logical('coordinator')
    c.case_context('case-2','unit-2');c.logical('coordinator')


def test_daily_and_minute_windows_cross_utc_midnight(tmp_path):
    clock=Clock();clock.now=86399
    c,_=controller(tmp_path,budget(requests_per_minute=1,requests_per_day=1),clock=clock)
    c.reserve();clock.now+=2;c.reserve()
    assert sum(clock.waits)>=58


@pytest.mark.parametrize('kind',['search','image'])
def test_external_tools_cannot_bypass_shared_attempt_budget(tmp_path,monkeypatch,kind):
    b=budget(max_requests=0,max_search_requests=1,max_image_requests=1)
    c,_=controller(tmp_path,b)
    s=settings(allow_external_search=True,allow_external_images=True)
    p=ExperimentProvider(s,c)
    with pytest.raises(ProviderError):
        p.search('public query') if kind=='search' else p.image('draft',tmp_path/'image')
    assert not c.ledger.rows(c.exp)
