"""Additional Stage 3 safety gates; all transport is synthetic."""
import json
from pathlib import Path
import pytest
from marketing_team.models import Analysis
from marketing_team.providers import ProviderError
from evaluation.live.cases import load
from evaluation.live.models import RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import QuotaStop,UsageLedger,QuotaController
from evaluation.live.runner import run
from evaluation.live.security import digest,sanitize
from scripts.offline_validate import matches_integrity_hash
from test_live_infrastructure import budget,settings,Clock,response,install,controller,transport_guard
from test_live_resume_review import execute

ROOT=Path(__file__).resolve().parents[1]


def test_all_426_original_tests_and_historical_assets_preserved():
    data=json.loads((ROOT/'tests/fixtures/integrity/live-baseline.json').read_text())
    assert data['original_tests']==14
    for path,digest_value in data['protected_sha256'].items():
        assert matches_integrity_hash(ROOT/path,digest_value),path


@pytest.mark.parametrize('category',['network','server'])
def test_temporary_failure_retries_are_bounded(tmp_path,monkeypatch,category):
    c,clock=controller(tmp_path,budget(max_transport_retries=1))
    sent=install(monkeypatch,[ProviderError('safe',category=category),ProviderError('safe',category=category)])
    with pytest.raises(ProviderError):ExperimentProvider(settings(),c).structured('C',{},Analysis)
    assert len(sent)==len(c.ledger.rows(c.exp))==2
    assert sum(clock.waits)==1


@pytest.mark.parametrize('repairs',[0,1])
def test_truncated_output_repair_is_visible_and_bounded(tmp_path,monkeypatch,repairs):
    c,_=controller(tmp_path,budget(max_repairs=repairs))
    sent=install(monkeypatch,[response(finish='length'),response()])
    p=ExperimentProvider(settings(),c)
    if repairs:p.structured('C',{},Analysis)
    else:
        with pytest.raises(QuotaStop):p.structured('C',{},Analysis)
    rows=c.ledger.rows(c.exp)
    assert len(sent)==1+repairs and rows[0]['category']=='completion_truncated'


def test_local_daily_usage_shared_between_experiments(tmp_path):
    c,clock=controller(tmp_path,budget(requests_per_day=1));c.reserve()
    c.ledger.register('second','id',clock.read())
    second=QuotaController(c.ledger,'second',c.budget,'groq',c.model,clock=clock.read,sleep=clock.sleep)
    with pytest.raises(QuotaStop):second.reserve()


def test_two_controller_connections_cannot_reset_same_budget(tmp_path):
    c,clock=controller(tmp_path,budget(max_requests=1));c.reserve()
    another=UsageLedger(tmp_path/'usage.sqlite3')
    second=QuotaController(another,c.exp,c.budget,'groq',c.model,clock=clock.read,sleep=clock.sleep)
    with pytest.raises(QuotaStop):second.reserve()


def test_reported_usage_overshoot_stops_further_requests(tmp_path,monkeypatch):
    c,_=controller(tmp_path,budget(max_total_tokens=104000))
    reply=response();reply['usage']={'prompt_tokens':200000,'completion_tokens':100,'total_tokens':200100}
    sent=install(monkeypatch,[reply])
    p=ExperimentProvider(settings(),c);p.structured('C',{},Analysis)
    assert c.ledger.experiment(c.exp)['stop_reason']=='reported_usage_exceeded_reservation_budget'
    with pytest.raises(QuotaStop):p.structured('C',{},Analysis)
    assert len(sent)==1


def test_late_response_is_not_counted_as_completed_case(tmp_path,monkeypatch):
    import evaluation.live.runner as runner
    path,cases=load('coordinator');cases=cases[:1];b=budget(max_case_seconds=1);clock=Clock()
    def post(*a,**k):clock.now+=2;return response()
    monkeypatch.setattr('marketing_team.providers.post',post)
    r=run(cases,settings(),b,path,tmp_path/'run',tmp_path/'db',opt_in=True,approval_sha=digest(b.model_dump()),
          authorization_id='STUB',clock=clock.read,sleep=clock.sleep)
    assert r['completed_units']==0 and r['not_completed_units']==1 and r['local_usage_rows']==1


def test_runtime_input_identity_cannot_change_on_resume(tmp_path,monkeypatch):
    result,sent,path,cases,s,b,clock=execute(tmp_path,monkeypatch)
    cases[0]=cases[0].model_copy(update={'query':'A different runtime query with the same case ID'})
    with pytest.raises(ValueError):run(cases,s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,
        approval_sha=digest(b.model_dump()),authorization_id='STUB',resume=True,clock=clock.read,sleep=clock.sleep)


@pytest.mark.parametrize('field',['configurations','ablations'])
def test_duplicate_conditions_rejected(field):
    value=['single','single'] if field=='configurations' else ['dynamic_support','dynamic_support']
    with pytest.raises(ValueError):settings('system',**{field:value})


def test_generated_paths_keep_ids_but_redact_credential_patterns():
    path='units/a12345678901234567890123.attempt-0001.json'
    assert sanitize({'artifact':path})['artifact']==path
    assert 'gsk_' not in sanitize({'ledger_path':'/tmp/gsk_SecretExample123456789.sqlite3'})['ledger_path']


def test_default_mock_system_still_uses_existing_offline_semantics(tmp_path):
    path,cases=load('system');case=next(c for c in cases if c.fixture=='caption')
    b=budget();s=RunSettings(suite='system',configurations=['single','static','agentic'])
    r=run([case],s,b,path,tmp_path/'mock',tmp_path/'ledger')
    assert r['completed_units']==3 and r['local_usage_rows']==0
    assert r['semantic_quality'] is None


@pytest.mark.parametrize('provider,endpoint',[('groq','https://api.groq.com/openai/v1'),('openai','https://api.openai.com/v1')])
def test_experiment_provider_routes_only_to_selected_adapter(tmp_path,monkeypatch,provider,endpoint):
    c,_=controller(tmp_path);c.provider=provider
    s=RunSettings(suite='coordinator',provider=provider,model='explicit-test-model')
    sent=install(monkeypatch,[response()])
    ExperimentProvider(s,c).structured('C',{},Analysis)
    assert len(sent)==1 and sent[0][0]==endpoint+'/chat/completions'
    assert c.ledger.rows(c.exp)[0]['provider']==provider


def test_concurrent_reservations_cannot_exceed_shared_physical_budget(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    c,clock=controller(tmp_path,budget(max_requests=1))
    gate=Barrier(2)
    def reserve_one(index):
        ledger=UsageLedger(tmp_path/'usage.sqlite3')
        local=QuotaController(ledger,c.exp,c.budget,'groq',c.model,clock=clock.read,sleep=clock.sleep)
        local.case_context('case-'+str(index),'unit-'+str(index))
        gate.wait(timeout=5)
        try:local.reserve();return True
        except QuotaStop:return False
        finally:ledger.db.close()
    with ThreadPoolExecutor(max_workers=2) as workers:
        outcomes=list(workers.map(reserve_one,[1,2]))
    assert sum(outcomes)==1 and len(c.ledger.rows(c.exp))==1


def test_resume_does_not_reset_per_case_time_or_logical_budget(tmp_path):
    c,clock=controller(tmp_path,budget(max_case_seconds=5))
    c.per_case_logical_calls=1;c.logical('coordinator')
    clock.now+=6
    ledger=UsageLedger(tmp_path/'usage.sqlite3')
    resumed=QuotaController(ledger,c.exp,c.budget,'groq',c.model,clock=clock.read,sleep=clock.sleep)
    resumed.case_context('case-1','unit-1')
    assert resumed.case_started==c.case_started
    with pytest.raises(QuotaStop):resumed.reserve()
    clock.now-=6;resumed.per_case_logical_calls=1
    with pytest.raises(QuotaStop):resumed.logical('coordinator')


def test_images_with_unmeasurable_usage_cannot_claim_hard_total_token_cap():
    from evaluation.live.security import authorize
    s=RunSettings(suite='creative',provider='openai',model='test-model',allow_external_images=True)
    b=budget(max_image_requests=1)
    with pytest.raises(ValueError):authorize(s,b,opt_in=True,approval_sha=digest(b.model_dump()),authorization_id='STUB')


@pytest.mark.parametrize('provider_flag',[['--provider','groq'],['--provider=groq'],['--prov','groq']])
def test_legacy_coordinator_cli_cannot_bypass_stage3_budget_gate(tmp_path,provider_flag):
    import subprocess,sys
    result=subprocess.run([sys.executable,str(ROOT/'scripts/offline_validate.py'),'module','evaluation.coordinator',
                           *provider_flag,'--output',str(tmp_path/'bad')],text=True,capture_output=True)
    assert result.returncode==2 and not (tmp_path/'bad').exists()
    assert '"external_network_attempts": 0' in result.stdout


def test_one_authorization_cannot_create_a_fresh_request_budget(tmp_path,monkeypatch):
    result,sent,path,cases,s,b,clock=execute(tmp_path,monkeypatch)
    with pytest.raises(ValueError):run(cases,s,b,path,tmp_path/'another-run',tmp_path/'usage.sqlite3',opt_in=True,
          approval_sha=digest(b.model_dump()),authorization_id='test-stub-only',clock=clock.read,sleep=clock.sleep)
    assert len(sent)==2


def test_authorization_binding_is_durable_across_connections(tmp_path):
    c,_=controller(tmp_path)
    c.ledger.bind_authorization(c.exp,'grant-digest')
    other=UsageLedger(tmp_path/'usage.sqlite3');other.register('new-experiment','other',0)
    with pytest.raises(ValueError):other.bind_authorization('new-experiment','grant-digest')
    assert len(c.ledger.rows(c.exp))==0


def test_legacy_environment_cannot_change_experiment_wire_conditions(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_SCHEMA_ENFORCEMENT','false')
    c,_=controller(tmp_path);c.provider='openai'
    s=RunSettings(suite='coordinator',provider='openai',model='explicit-test-model')
    sent=install(monkeypatch,[response()])
    ExperimentProvider(s,c).structured('C',{},Analysis)
    assert sent[0][1]['response_format']['type']=='json_schema'


def test_persisted_retry_after_starts_when_error_response_is_received(tmp_path,monkeypatch):
    c,clock=controller(tmp_path)
    def slow_failure(*a,**k):
        clock.now+=20
        raise ProviderError('Rate',category='rate_limit',status=429,retry_after=9)
    monkeypatch.setattr('marketing_team.providers.post',slow_failure)
    with pytest.raises(ProviderError):ExperimentProvider(settings(),c).structured('C',{},Analysis)
    row=c.ledger.rows(c.exp)[0]
    assert row['retry_after_until']==clock.now+9
    c.reserve()
    assert sum(clock.waits)>=9


def test_unexpired_cooldown_is_not_lost_after_utc_day_rollover(tmp_path):
    c,clock=controller(tmp_path,budget(max_case_seconds=1000000,max_experiment_seconds=2000000,max_backoff_seconds=30))
    request=c.reserve()
    c.finish(request,{'outcome':'provider_error','response_received':False,
              'diagnostic':{'category':'rate_limit','retry_after_seconds':90000}})
    clock.now+=86401
    with pytest.raises(QuotaStop):c.reserve()
    assert len(c.ledger.rows(c.exp))==1
