"""Focused shared-mode tests: HTTP stubs, fake clocks and temporary ledgers only."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation.live.__main__ import main
from evaluation.live.cases import load
from evaluation.live.models import RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.runner import run
from evaluation.live.security import digest
from evaluation.system.models import SingleDecision, SystemAnswer
from marketing_team.agents import mock_analysis
from marketing_team.models import *
from marketing_team.providers import ProviderError
from test_live_infrastructure import controller, Clock, response, transport_guard
from test_research_best_effort import budget, plan

ROOT=Path(__file__).resolve().parents[1]
MODES={'Analysis':'strict','ResearchPlan':'best-effort','ResearchReport':'strict',
       'AgentResult':'best-effort','other_schemas':'strict'}


def candidate(suite='strategy'):
    return RunSettings(suite=suite,provider='groq',model='openai/gpt-oss-120b',
                       groq_compatibility='shared-best-effort')


@pytest.mark.parametrize('provider',['openai','mock'])
def test_groq_candidate_cannot_select_another_provider(provider):
    with pytest.raises(ValidationError):
        RunSettings(suite='system',provider=provider,groq_compatibility='shared-best-effort')


def test_shared_modes_and_legacy_research_option_remain_distinct():
    assert candidate('system').resolved_schema_modes==MODES
    legacy=RunSettings(suite='research',provider='groq',research_plan_schema_mode='best-effort')
    assert legacy.resolved_schema_modes['ResearchPlan']=='best-effort'
    assert legacy.resolved_schema_modes['AgentResult']=='strict'
    strict=RunSettings(suite='strategy',provider='groq')
    assert set(strict.resolved_schema_modes.values())=={'strict'}


@pytest.mark.parametrize('schema,answer,strict', [
    (Analysis,mock_analysis('Viết caption',[]),True),
    (ResearchPlan,plan(),False),
    (ResearchReport,ResearchReport(objective='Research fixture',completion='PARTIAL',confidence='LOW',
        additional_research_justified=False,downstream_may_proceed=False,handoff='Needs evidence',limitations=['Fixture']),True),
    (AgentResult,AgentResult(text='Canonical fixture output'),False),
    (SingleDecision,SingleDecision(answer=SystemAnswer(outcome='PARTIAL',text='Fixture',limitations=['Fixture'])),True),
])
def test_resolved_modes_apply_per_schema_and_keep_canonical_acceptance(tmp_path,monkeypatch,schema,answer,strict):
    c,_=controller(tmp_path,budget());sent=[]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));return response(answer.model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    payload={'tasks':[{'box':'strategy'}]} if schema is AgentResult else {}
    result=ExperimentProvider(candidate('system'),c).structured('Fixture prompt',payload,schema)
    assert result==answer
    assert sent[0]['response_format']['type']=='json_schema'
    assert sent[0]['response_format']['json_schema']['strict'] is strict
    if schema is Analysis:assert len({r.box for r in result.boxes})==8


@pytest.mark.parametrize('agent,case_id,expected_hash', [
    ('strategy','LS02','11a9b3bcb3ac6dacfc9ae439309391719027204c196ff7d2b6e110ea694c5f53'),
    ('risk_cost','LK01','5478de08df5c967d4c3648f6974f6bf4bd9b0c161f572ebb44a7f1fc0ba3397b'),
    ('creative','LV02','f5dce93bec24a606a2c70b04409e25968ff483f2b6d9e4ba43390040aced080d'),
])
def test_pilots_keep_role_schema_and_store_actual_modes(tmp_path,monkeypatch,agent,case_id,expected_hash):
    path,cases=load(agent);case=next(x for x in cases if x.id==case_id);sent=[]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));user=json.loads(payload['messages'][1]['content'])
        a=Analysis(goal=user['goal'],boxes=[Requirement(box=x) for x in Box],constraints=user['constraints'],
            information=[Information.model_validate(i) for i in user['information']],budget_vnd=user['budget_vnd'])
        state=State(session_id='wire-fixture',query=user['goal'],analysis=a,evidence=user['evidence'],
            results={Box(k):AgentResult.model_validate(v) for k,v in user['prior_results'].items()})
        if agent=='strategy':
            from marketing_team.strategy import mock_strategy
            answer=mock_strategy(AgentResult(text='Conditional fixture'),state,user['feedback'])
        elif agent=='risk_cost':
            from marketing_team.review import mock_review
            from marketing_team.engine import Engine
            answer=mock_review(Engine(),AgentResult(text='Conditional fixture',assessment='ACCEPTABLE_WITH_CONDITIONS'),state)
        else:
            from marketing_team.creative import mock_creative
            answer=mock_creative(AgentResult(text='Conditional fixture'),state,user['feedback'])
        return response(answer.model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    b=budget();s=candidate(agent);clock=Clock();out=tmp_path/'run'
    result=run([case],s,b,path,out,tmp_path/'usage.sqlite3',opt_in=True,approval_sha=digest(b.model_dump(mode='json')),
        authorization_id='OFFLINE_ROLE_FIXTURE',clock=clock.read,sleep=clock.sleep)
    assert result['completed_units']==1
    assert sent
    for request in sent:
        wire=request['response_format']['json_schema']
        assert wire['strict'] is False and digest(wire['schema'])==expected_hash
        assert len(json.dumps(request,ensure_ascii=False).encode())+512<=16000
    manifest=json.loads((out/'experiment.json').read_text())
    assert manifest['identity']['resolved_schema_modes']==MODES
    assert manifest['identity']['wire_mode']=='json-schema-groq-shared-best-effort'
    row=json.loads(next((out/'units').glob('*.json')).read_text())
    assert all(r['schema_mode']=='best-effort' for r in row['schema_requests'])
    assert row['execution_usage']['physical_attempts']<=4


def test_shared_candidate_does_not_resume_a_different_mode_or_lose_error_charge(tmp_path,monkeypatch):
    path,cases=load('strategy');case=next(x for x in cases if x.id=='LS02');sent=[]
    def fail(url,key,payload):
        sent.append(payload);raise ProviderError('Offline rejection',category='schema',status=400)
    monkeypatch.setattr('marketing_team.providers.post',fail)
    b=budget();clock=Clock();out=tmp_path/'run';ledger=tmp_path/'usage.sqlite3'
    run([case],candidate(),b,path,out,ledger,opt_in=True,approval_sha=digest(b.model_dump(mode='json')),
        authorization_id='OFFLINE_ERROR_FIXTURE',clock=clock.read,sleep=clock.sleep)
    row=json.loads(next((out/'units').glob('*.json')).read_text())
    assert row['provider_diagnostics'][0]['schema_mode']=='best-effort'
    assert row['execution_usage']['conservative_charge_tokens']==20000
    strict=RunSettings(suite='strategy',provider='groq',model='openai/gpt-oss-120b')
    with pytest.raises(ValueError,match='identity mismatch'):
        run([case],strict,b,path,out,ledger,opt_in=True,approval_sha=digest(b.model_dump(mode='json')),
            authorization_id='OFFLINE_ERROR_FIXTURE',resume=True,clock=clock.read,sleep=clock.sleep)
    assert len(sent)==1


@pytest.mark.parametrize('repair_cap,physical_cap',[(1,4),(0,4),(1,1)])
def test_invalid_best_effort_is_never_accepted_or_given_extra_repairs(tmp_path,monkeypatch,repair_cap,physical_cap):
    c,_=controller(tmp_path,budget(max_repairs=repair_cap,max_requests=physical_cap));sent=[]
    def invalid(url,key,payload):
        sent.append(copy.deepcopy(payload));return response('{invalid JSON')
    monkeypatch.setattr('marketing_team.providers.post',invalid)
    with pytest.raises(ProviderError):
        ExperimentProvider(candidate(),c).structured('Fixture',{'tasks':[{'box':'strategy'}]},AgentResult)
    assert len(sent)==len(c.ledger.rows(c.exp))==(2 if repair_cap and physical_cap>1 else 1)
    assert all(r['response_format']['json_schema']['strict'] is False for r in sent)
    assert all(r['status']=='invalid_output' for r in c.ledger.rows(c.exp))


def test_cli_dry_run_resolves_shared_config_without_provider(tmp_path,monkeypatch):
    def forbidden(*a,**k):pytest.fail('Offline dry-run constructed provider')
    monkeypatch.setattr('evaluation.live.runner.ExperimentProvider',forbidden)
    out=tmp_path/'dry'
    assert main(['--suite','strategy','--provider','groq','--model','openai/gpt-oss-120b',
        '--groq-compatibility','shared-best-effort','--case','LS02','--dry-run',
        '--budget',str(ROOT/'evaluation/live/proposed-specialist-budget.json'),'--output',str(out)])==0
    data=json.loads((out/'dry-run.json').read_text())
    assert data['resolved_schema_modes']==MODES
    assert data['external_requests']==0


def test_semantically_invalid_best_effort_requires_canonical_repair(tmp_path,monkeypatch):
    valid=AgentResult(text='Canonical fixture output')
    invalid=valid.model_dump(mode='json');invalid['assessment']='REVISION_REQUIRED'
    replies=iter([response(json.dumps(invalid)),response(valid.model_dump_json())]);sent=[]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));return next(replies)
    monkeypatch.setattr('marketing_team.providers.post',post)
    c,_=controller(tmp_path,budget());p=ExperimentProvider(candidate(),c)
    assert p.structured('Fixture',{'tasks':[{'box':'strategy'}]},AgentResult)==valid
    assert len(sent)==len(c.ledger.rows(c.exp))==2
    assert json.loads(c.ledger.rows(c.exp)[0]['validation'])['category']=='semantic_validation'
    assert all(r['response_format']['json_schema']['strict'] is False for r in sent)
