"""Explicit ResearchPlan candidate: canonical validation and budgets remain mandatory."""
import copy
import io
import json
from pathlib import Path
import urllib.error

import pytest
from pydantic import ValidationError

from marketing_team.agents import ANALYZE, mock_analysis
from marketing_team.models import Analysis, ResearchPlan, ResearchReport, ResearchInformationNeed
from marketing_team.providers import ProviderError, post as real_post
from marketing_team.research_fixtures import mock_research
from evaluation.live.__main__ import main
from evaluation.live.cases import load
from evaluation.live.models import ExperimentBudget, RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.runner import run
from evaluation.live.security import digest, source_identity
from test_live_infrastructure import controller, Clock, response, transport_guard

ROOT = Path(__file__).resolve().parents[1]


def budget(**changes):
    b = ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-specialist-budget.json').read_text())
    return b.model_copy(update=changes)


def candidate(**changes):
    return RunSettings(suite='research',provider='groq',model='openai/gpt-oss-120b',
                       research_plan_schema_mode='best-effort',**changes)


def plan():
    return ResearchPlan(objective='Nghiên cứu bằng chứng có sẵn', deliverables=['Tóm tắt có giới hạn'],
        needs=[ResearchInformationNeed(id='N1',description='Thông tin đã cung cấp',priority='HIGH',external_required=False)],
        search_needed=False,search_reason='Dùng thông tin có sẵn; không gọi search')


def stub(monkeypatch, answers):
    sent=[];items=iter(answers)
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload))
        return next(items)
    monkeypatch.setattr('marketing_team.providers.post',post)
    return sent


@pytest.mark.parametrize('provider,suite', [('openai','research'),('mock','research'),('groq','coordinator'),('groq','specialists')])
def test_candidate_cannot_change_unrelated_evaluations(provider,suite):
    with pytest.raises(ValidationError):
        RunSettings(suite=suite,provider=provider,research_plan_schema_mode='best-effort')


def test_candidate_changes_only_explicit_strict_flag_and_keeps_canonical_acceptance(tmp_path,monkeypatch):
    captured=[]
    for mode in ['strict','best-effort']:
        folder=tmp_path/mode;folder.mkdir()
        s=RunSettings(suite='research',provider='groq',model='openai/gpt-oss-120b',research_plan_schema_mode=mode)
        c,_=controller(folder,budget())
        sent=stub(monkeypatch,[response(plan().model_dump_json())])
        answer=ExperimentProvider(s,c).structured('Frozen fixture prompt',{'query':'Fixture'},ResearchPlan)
        assert answer == plan()
        captured.append(sent[0])
    first,second=captured
    assert first['response_format']['json_schema']['strict'] is True
    assert second['response_format']['type']=='json_schema'
    assert second['response_format']['json_schema']['strict'] is False
    first['response_format']['json_schema']['strict']=False
    assert first==second


@pytest.mark.parametrize('invalid', ['json','duplicate','extra','search'])
def test_best_effort_invalid_output_requires_canonical_repair(tmp_path,monkeypatch,invalid):
    data=plan().model_dump(mode='json')
    if invalid=='duplicate':data['needs'].append(dict(data['needs'][0]))
    if invalid=='extra':data['invented_decision']='Not permitted'
    if invalid=='search':data['search_needed']=True
    bad='{invalid JSON' if invalid=='json' else json.dumps(data)
    c,_=controller(tmp_path,budget())
    sent=stub(monkeypatch,[response(bad),response(plan().model_dump_json())])
    answer=ExperimentProvider(candidate(),c).structured('Frozen prompt',{},ResearchPlan)
    assert answer==plan() and len(sent)==len(c.ledger.rows(c.exp))==2
    assert all(r['response_format']['json_schema']['strict'] is False for r in sent)
    rows=c.ledger.rows(c.exp)
    assert [r['status'] for r in rows]==['invalid_output','valid']
    assert [r['repair'] for r in rows]==[0,1]
    assert c.ledger.experiment(c.exp)['logical']==1


def test_invalid_candidate_remains_rejected_after_one_repair(tmp_path,monkeypatch):
    c,_=controller(tmp_path,budget())
    sent=stub(monkeypatch,[response('{}'),response('{}')])
    with pytest.raises(ProviderError,match='after one repair'):
        ExperimentProvider(candidate(),c).structured('Frozen prompt',{},ResearchPlan)
    assert len(sent)==len(c.ledger.rows(c.exp))==2
    assert all(row['status']=='invalid_output' for row in c.ledger.rows(c.exp))


@pytest.mark.parametrize('changes', [dict(max_repairs=0),dict(max_requests=1),dict(max_total_tokens=20000)])
def test_candidate_cannot_bypass_existing_caps(tmp_path,monkeypatch,changes):
    c,_=controller(tmp_path,budget(**changes))
    sent=stub(monkeypatch,[response('{}',usage=False)])
    with pytest.raises(ProviderError):
        ExperimentProvider(candidate(),c).structured('Frozen prompt',{},ResearchPlan)
    assert len(sent)==len(c.ledger.rows(c.exp))==1
    assert c.ledger.rows(c.exp)[0]['charge_tokens']==20000


@pytest.mark.parametrize('schema,answer', [
    (Analysis,mock_analysis('Viết caption',[])),
    (ResearchReport,ResearchReport(objective='Nghiên cứu',completion='PARTIAL',confidence='LOW',
        additional_research_justified=False,downstream_may_proceed=False,handoff='Cần thêm bằng chứng',limitations=['Chưa đủ']))])
def test_other_schemas_stay_strict(schema,answer,tmp_path,monkeypatch):
    c,_=controller(tmp_path,budget())
    sent=stub(monkeypatch,[response(answer.model_dump_json())])
    result=ExperimentProvider(candidate(),c).structured(ANALYZE,{},schema)
    assert result==answer
    assert sent[0]['response_format']['json_schema']['strict'] is True
    if schema is Analysis:assert len(result.boxes)==8


@pytest.mark.parametrize('code,status,category', [('json_validate_failed',400,'schema'),('invalid_json_schema',400,'schema'),('',401,'authentication'),('insufficient_quota',429,'quota')])
def test_provider_errors_stay_terminal_and_charged_with_no_mode_fallback(tmp_path,monkeypatch,code,status,category):
    sent=[]
    def fail(request,timeout):
        sent.append(json.loads(request.data))
        raise urllib.error.HTTPError(request.full_url,status,'not retained',{},io.BytesIO(
            json.dumps({'error':{'code':code,'message':'schema private-secret'}}).encode()))
    monkeypatch.setattr('urllib.request.urlopen',fail)
    monkeypatch.setattr('marketing_team.providers.post',real_post)
    c,_=controller(tmp_path,budget())
    p=ExperimentProvider(candidate(),c)
    with pytest.raises(ProviderError) as e:p.structured('Frozen prompt',{},ResearchPlan)
    assert e.value.category==category
    assert len(sent)==len(c.ledger.rows(c.exp))==1
    assert sent[0]['response_format']['json_schema']['strict'] is False
    assert p.call_records[0]['schema_mode']=='best-effort'
    assert c.ledger.rows(c.exp)[0]['charge_tokens']==20000
    assert 'private-secret' not in json.dumps(p.call_records)


def test_candidate_mode_is_pinned_in_experiment_and_actual_request_artifacts(tmp_path,monkeypatch):
    path,cases=load('research');case=next(x for x in cases if x.id=='LR02')
    sent=[]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload))
        name=payload['response_format']['json_schema']['name']
        schema={'ResearchPlan':ResearchPlan,'ResearchReport':ResearchReport}[name]
        answer=mock_research(json.loads(payload['messages'][1]['content']),schema)
        return response(answer.model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    b=budget();s=candidate();clock=Clock();out=tmp_path/'run'
    result=run([case],s,b,path,out,tmp_path/'usage.sqlite3',opt_in=True,
        approval_sha=digest(b.model_dump(mode='json')),authorization_id='OFFLINE_CANDIDATE_STUB',clock=clock.read,sleep=clock.sleep)
    assert result['completed_units']==1
    manifest=json.loads((out/'experiment.json').read_text())
    assert manifest['identity']['wire_mode']=='json-schema-research-plan-best-effort'
    assert manifest['identity']['settings']['research_plan_schema_mode']=='best-effort'
    row=json.loads(next((out/'units').glob('*.json')).read_text())
    assert [(r['schema'],r['schema_mode']) for r in row['schema_requests']]==[
        ('ResearchPlan','best-effort'),('ResearchReport','strict')]
    assert [r['response_format']['json_schema']['strict'] for r in sent]==[False,True]
    strict_settings=RunSettings(suite='research',provider='groq',model=s.model)
    assert digest(source_identity(path,s,b,[case])) != digest(source_identity(path,strict_settings,b,[case]))


def test_candidate_dry_run_records_selection_without_provider(tmp_path,monkeypatch):
    def forbidden(*a,**k):pytest.fail('Dry-run must not construct provider')
    monkeypatch.setattr('evaluation.live.runner.ExperimentProvider',forbidden)
    out=tmp_path/'dry'
    assert main(['--suite','research','--provider','groq','--model','openai/gpt-oss-120b',
        '--research-plan-schema-mode','best-effort','--case','LR02','--dry-run',
        '--budget',str(ROOT/'evaluation/live/proposed-specialist-budget.json'),'--output',str(out)])==0
    row=json.loads((out/'dry-run.json').read_text())
    assert row['research_plan_schema_mode']=='best-effort'
    assert row['schema_modes']=={'ResearchPlan':'best-effort','other_schemas':'strict'}
    assert row['external_requests']==0
