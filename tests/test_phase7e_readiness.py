"""Targeted negative Creative replay and bounded SYS02 fixture execution, no network."""
import copy
import json
from pathlib import Path
import traceback

import pytest
from jsonschema import Draft202012Validator

from marketing_team.models import *
from marketing_team.providers import ProviderError,groq_coordinator_schema,groq_specialist_schema
from evaluation.live.models import LiveCase,RunSettings,ExperimentBudget
from evaluation.live.cases import load,execute_specialist
from evaluation.live.provider import ExperimentProvider
from evaluation.live.runner import execute_case
from evaluation.live.security import digest,source_identity,creative_prompt_identity
from evaluation.system.fixtures import SystemFixtureProvider
from test_live_infrastructure import controller,response,transport_guard
from test_research_best_effort import budget

ROOT=Path(__file__).resolve().parents[1]
NEGATIVE=json.loads((ROOT/'tests/fixtures/creative/lv02-context-failure.json').read_text())


def creative_settings():
    return RunSettings(suite='creative',provider='groq',model='openai/gpt-oss-120b',
        groq_compatibility='shared-best-effort',creative_prompt='contract-v3')


def replay(tmp_path,monkeypatch,data,runtime_input=None):
    c,_=controller(tmp_path,budget());p=ExperimentProvider(creative_settings(),c)
    monkeypatch.setattr('marketing_team.providers.post',lambda *a:response(json.dumps(data,ensure_ascii=False)))
    case=LiveCase(id='LV02',split='dev',agent='creative',
                  **copy.deepcopy(runtime_input or NEGATIVE['runtime_input']))
    return lambda:execute_specialist(case,p,budget()),p,c


def test_exact_historical_creative_context_error_and_not_null_assessment(tmp_path,monkeypatch):
    data=copy.deepcopy(NEGATIVE['response']);assert data['assessment'] is None
    AgentResult.model_validate(data,context={'llm':True})
    run,p,c=replay(tmp_path,monkeypatch,data)
    with pytest.raises(ValueError,match='^Creative draft and handoff disagree$') as e:run()
    frame=traceback.extract_tb(e.value.__traceback__)[-1]
    assert Path(frame.filename).as_posix().endswith('/marketing_team/creative.py') and frame.name=='enforce_creative'
    assert p.call_records[0]['outcome']=='valid' and c.ledger.rows(c.exp)[0]['status']=='valid'
    assert data==NEGATIVE['response']


def test_declared_claim_span_guard_is_separate_from_original_failure(tmp_path,monkeypatch):
    data=copy.deepcopy(NEGATIVE['response'])
    data['text']=data['creative']['draft']['text']  # Synthetic counterfactual, not production repair.
    run,_,_=replay(tmp_path,monkeypatch,data)
    with pytest.raises(ValueError,match='Declared creative claim not present in draft'):run()


def test_unverified_business_assertions_are_replaced_when_claims_are_omitted(tmp_path,monkeypatch):
    data=copy.deepcopy(NEGATIVE['response']);data['text']=data['creative']['draft']['text']
    data['creative']['draft']['claims']=[]
    run,_,_=replay(tmp_path,monkeypatch,data);out=run()['result']
    assert out['status']=='PARTIAL'
    assert '8:00 - 22:00' not in out['text']
    assert 'Thực đơn đa dạng' not in out['text']
    assert 'Dịch vụ nhanh chóng' not in out['text']
    assert '[CẦN XÁC MINH:' in out['text']
    assert out['creative']['assessment']['unsupported_claims']
    assert out['creative']['draft']['text']==out['text']
    assert NEGATIVE['runtime_input']['context']['facts']==[]


@pytest.mark.parametrize(('snippet','expected'),[
    ('Quán có không gian hiện đại.', 'COMPLETED'),
    ('Quán nằm ở khu vực trung tâm.', 'PARTIAL'),
])
def test_external_creative_claim_must_appear_in_its_cited_excerpt(tmp_path,monkeypatch,snippet,expected):
    data=copy.deepcopy(NEGATIVE['response'])
    text='Không gian hiện đại.'
    data['text']=data['creative']['draft']['text']=text
    data['evidence_refs']=['E1']
    data['creative']['draft']['claims']=[CreativeClaim(
        text='Không gian hiện đại',kind='EXTERNAL',evidence_refs=['E1'],
        qualification='Claim cần khớp với excerpt được dẫn').model_dump(mode='json')]
    runtime=copy.deepcopy(NEGATIVE['runtime_input'])
    runtime['context']['evidence']={'E1':{'title':'Nguồn fixture','url':'https://example.test/source','snippet':snippet}}
    run,_,_=replay(tmp_path,monkeypatch,data,runtime)

    result=run()['result']
    assert result['status']==expected
    if expected=='PARTIAL':
        assert 'Không gian hiện đại' not in result['text']
        assert '[CẦN XÁC MINH:' in result['text']


def test_v3_keeps_v2_identity_and_explicit_layer_hash(tmp_path,monkeypatch):
    s2=RunSettings(suite='creative',provider='groq',creative_prompt='contract-v2')
    assert creative_prompt_identity(s2)['prompt_assets']['candidate']=='b81824bb60da7116a9d568b2f46b782e63f1e4e2cbe5eac9e45ff3d59003f9e1'
    s3=creative_settings();meta=creative_prompt_identity(s3)
    assert meta['id']=='creative-contract-v3'
    assert meta['prompt_assets']['contract-v2']==creative_prompt_identity(s2)['prompt_assets']['candidate']
    from evaluation.hash_utils import sha256_text_file
    assert meta['prompt_assets']['candidate']==sha256_text_file(ROOT/'marketing_team/prompts/creative_contract_v3.txt')
    sent=[];c,_=controller(tmp_path,budget())
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return response(json.dumps(NEGATIVE['response']))
    monkeypatch.setattr('marketing_team.providers.post',post)
    ExperimentProvider(s3,c).structured('Frozen fixture',{'tasks':[{'box':'content'}]},AgentResult)
    content=sent[0]['messages'][0]['content']
    assert (ROOT/'marketing_team/prompts/creative_contract_v2.txt').read_text() in content
    assert (ROOT/'marketing_team/prompts/creative_contract_v3.txt').read_text() in content


@pytest.mark.parametrize('payload', [
    {'goal':'Fixture','findings':[],'incomplete':[]},
    {'query':'Fixture','history':[],'analysis':{},'conditions':[]},
])
def test_coordinator_wire_retains_canonical_fields_and_financial_safety(payload):
    wire=groq_coordinator_schema(AgentResult,payload);Draft202012Validator.check_schema(wire)
    assert set(wire['properties'])==set(wire['required'])==set(AgentResult.model_fields)
    for field in ['research','strategy','review','creative']:assert wire['properties'][field]=={'type':'null'}
    data=AgentResult(text='Fixture',costs=[Cost(item='Example estimate',amount_vnd=100,basis='ESTIMATE')],
                     risks=[Risk(level='HIGH',issue='Fixture risk')],material_risk=True).model_dump(mode='json')
    Draft202012Validator(wire).validate(data)
    assert AgentResult.model_validate(data,context={'llm':True}).material_risk is True
    def refs(node):
        if isinstance(node,dict):
            if '$ref' in node:assert node['$ref'].split('/')[-1] in wire['$defs']
            for v in node.values():refs(v)
        elif isinstance(node,list):
            for v in node:refs(v)
    refs(wire)


def test_no_role_guessing_for_other_unscoped_payloads():
    assert groq_coordinator_schema(AgentResult,{}) is None
    assert groq_specialist_schema(AgentResult,{'tasks':[]}) is None
    assert groq_coordinator_schema(Analysis,{'goal':'Fixture','findings':[],'incomplete':[]}) is None


def test_sys02_dry_run_uses_actual_initial_coordinator_path():
    from evaluation.live.runner import plan
    path,cases=load('system');case=next(c for c in cases if c.id=='SYS02' and c.split=='dev')
    b=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-e2e-budget.json').read_text())
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',configurations=['agentic'],
        groq_compatibility='shared-best-effort',creative_prompt='contract-v3')
    dry=plan([case],s,b,path)
    assert dry['estimated_first_input_byte_allowance']['SYS02']<=b.max_input_tokens_per_request
    assert dry['warnings']==[]


@pytest.mark.parametrize('repair',[False,True])
def test_sys02_actual_fixture_graph_fits_proposed_budget(tmp_path,monkeypatch,repair):
    b=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-e2e-budget.json').read_text())
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',configurations=['agentic'],
        groq_compatibility='shared-best-effort',strategy_prompt='contract-v2',risk_cost_prompt='context-v2',creative_prompt='contract-v3')
    _,cases=load('system');case=next(c for c in cases if c.id=='SYS02' and c.split=='dev')
    fixture=SystemFixtureProvider(case);sent=[];injected=[False]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));name=payload['response_format']['json_schema']['name']
        user=json.loads(payload['messages'][1]['content'])
        if repair and user.get('tasks') and not injected[0]:
            injected[0]=True;return {'choices':[{'finish_reason':'stop','message':{'content':'invalid JSON'}}]}
        schema={'Analysis':Analysis,'AgentResult':AgentResult}[name]
        answer=fixture.structured(payload['messages'][0]['content'],user,schema)
        return {'choices':[{'finish_reason':'stop','message':{'content':answer.model_dump_json()}}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    c,clock=controller(tmp_path,b);p=ExperimentProvider(s,c)
    result=execute_case(case,'agentic',s,b,p)
    assert result['answer']['outcome']=='COMPLETE'  # Software fixture only, not a live quality result.
    assert not any(e['kind']=='SYNTHESIS_FALLBACK' for e in result['events'])
    assert len(sent)==len(c.ledger.rows(c.exp))==(4 if repair else 3)
    assert c.ledger.experiment(c.exp)['logical']==3
    assert sum(r['repair'] for r in c.ledger.rows(c.exp))==int(repair)
    assert sum(r['charge_tokens'] for r in c.ledger.rows(c.exp))==(80000 if repair else 60000)
    assert all(len(json.dumps(r,ensure_ascii=False).encode())+512<=16000 for r in sent)
    assert sum(clock.waits)==(195 if repair else 130)
    assert b.max_requests==4 and b.max_logical_calls==3 and b.max_repairs==1
    assert b.max_search_requests==b.max_image_requests==0
    identity=source_identity(ROOT/'evaluation/system/cases.vi.json',s,b,[case])
    assert identity['creative_prompt']['id']=='creative-contract-v3'
