"""Historical Creative failures and the final explicit prompt candidate, offline only."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from marketing_team.models import *
from marketing_team.providers import ProviderError,strict_schema,validation_diagnostic
from evaluation.live.__main__ import main
from evaluation.live.models import RunSettings
from evaluation.live.cases import load,execute_specialist
from evaluation.live.provider import ExperimentProvider
from evaluation.live.security import source_identity,digest
from test_live_infrastructure import controller,response,transport_guard
from test_research_best_effort import budget

ROOT=Path(__file__).resolve().parents[1]
FAILED=json.loads((ROOT/'tests/fixtures/creative/lv02-support-failures.json').read_text())


def completed():
    text='Bản nháp lời mời: Hẹn gặp bạn tại [cơ sở], [vị trí].'
    markers=['[cơ sở]','[vị trí]']
    return AgentResult(text=text,creative=CreativeReport(
        plan=CreativePlan(objective='Bản nháp lời mời có thông tin chưa cung cấp',audience='Người đọc bản nháp',
            communication_objective='Tạo lời mời có giới hạn thông tin',tone='Thân thiện, không cam kết',format='Bản nháp văn bản'),
        draft=CreativeDraft(text=text,placeholders=markers,claims=[
            CreativeClaim(text=marker,kind='PLACEHOLDER',qualification='Giá trị chưa được cung cấp') for marker in markers]),
        assessment=CreativeAssessment(aligned=True,refinement_justified=False,termination_reason='Fixture draft returned'),
        unknowns=['Thông tin cơ sở và vị trí chưa cung cấp'],limitations=['Bản nháp cần người dùng bổ sung chi tiết']))


def settings():
    return RunSettings(suite='creative',provider='groq',model='openai/gpt-oss-120b',
        groq_compatibility='shared-best-effort',creative_prompt='contract-v2')


def replay(tmp_path,monkeypatch,data):
    c,_=controller(tmp_path,budget());sent=[]
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return response(json.dumps(data,ensure_ascii=False))
    monkeypatch.setattr('marketing_team.providers.post',post)
    p=ExperimentProvider(settings(),c);_,cases=load('creative');case=next(x for x in cases if x.id=='LV02')
    return lambda:execute_specialist(case,p,budget()),p,c,sent


@pytest.mark.parametrize('item',FAILED,ids=['business-claims','incomplete-template'])
def test_historical_responses_remain_rejected_and_feedback_is_field_specific(item):
    with pytest.raises(ValidationError,match='Support fields require NEED_SUPPORT') as e:
        AgentResult.model_validate(item['response'],context={'llm':True})
    instruction=validation_diagnostic(e.value,strict_schema(AgentResult))['errors'][0]['repair_instruction']
    for literal in ['requested_boxes=[]','support_requests=[]','reassessment_required=false']:
        assert literal in instruction
    assert 'currently assigned task' in instruction
    assert 'strategy.support' not in instruction and 'SUFFICIENT' not in instruction
    source=[json.loads(x) for x in (ROOT/item['source']).read_text().splitlines()][item['attempt']-1]
    assert digest(source['raw_content'].encode())==item['raw_content_sha256']


def test_valid_completed_placeholder_draft_passes_actual_creative_pipeline(tmp_path,monkeypatch):
    data=completed().model_dump(mode='json');run,p,c,sent=replay(tmp_path,monkeypatch,data)
    result=run()['result']
    assert result['status']=='COMPLETED'
    assert result['requested_boxes']==result['support_requests']==[] and result['reassessment_required'] is False
    assert result['text']==result['creative']['draft']['text']==data['text']
    assert result['creative']['draft']['placeholders']==data['creative']['draft']['placeholders']
    assert all(claim['kind']=='PLACEHOLDER' and claim['fact_name'] is None for claim in result['creative']['draft']['claims'])
    assert result['image_prompt']==result['creative']['draft']['image_prompt']==''
    assert len(sent)==1 and p.call_records[0]['outcome']=='valid'


def test_legitimate_additional_support_is_preserved(tmp_path,monkeypatch):
    data=completed().model_dump(mode='json');data.update(status='NEED_SUPPORT',feedback='A requested external claim needs public evidence',
        support_requests=[SupportRequest(box=Box.RESEARCH,objective='Find the requested public evidence',
            reason='The requested factual claim lacks a source',affected_task=Box.CONTENT,context='Software fixture').model_dump(mode='json')])
    c,_=controller(tmp_path,budget())
    monkeypatch.setattr('marketing_team.providers.post',lambda *a:response(json.dumps(data)))
    result=ExperimentProvider(settings(),c).structured('Fixture',{'tasks':[{'box':'content'}]},AgentResult)
    assert result.status==Feedback.NEED_SUPPORT and result.support_requests[0].box==Box.RESEARCH


@pytest.mark.parametrize('kind',['USER_FACT','EXTERNAL'])
def test_declared_business_claim_requires_supplied_provenance(tmp_path,monkeypatch,kind):
    data=completed().model_dump(mode='json');claim=data['creative']['draft']['claims'][0]
    claim.update(kind=kind,fact_name='not_supplied' if kind=='USER_FACT' else None,
                 evidence_refs=['E_NOT_AVAILABLE'] if kind=='EXTERNAL' else [])
    if kind=='EXTERNAL':data['evidence_refs']=['E_NOT_AVAILABLE']
    run,_,_,_=replay(tmp_path,monkeypatch,data)
    with pytest.raises(ValueError,match='provenance|reference unavailable'):run()


@pytest.mark.parametrize('issue',['aligned','unsupported_claims','issues'])
def test_existing_self_assessment_guard_retains_unresolved_state(tmp_path,monkeypatch,issue):
    data=completed().model_dump(mode='json')
    data['creative']['assessment'][issue]=False if issue=='aligned' else ['Unresolved fixture issue']
    run,_,_,_=replay(tmp_path,monkeypatch,data);result=run()['result']
    assert result['status']=='PARTIAL' and result['text']==data['text']
    assert result['creative']['assessment'][issue]==data['creative']['assessment'][issue]


def test_no_image_guard_remains_active(tmp_path,monkeypatch):
    data=completed().model_dump(mode='json');data['image_prompt']=data['creative']['draft']['image_prompt']='Fixture image request'
    run,_,_,_=replay(tmp_path,monkeypatch,data)
    with pytest.raises(ValueError,match='without active image task'):run()


def test_both_real_outputs_still_fail_after_one_repair_without_rewriting(tmp_path,monkeypatch):
    c,_=controller(tmp_path,budget());sent=[];items=iter(FAILED);before=copy.deepcopy(FAILED)
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return response(json.dumps(next(items)['response']))
    monkeypatch.setattr('marketing_team.providers.post',post)
    with pytest.raises(ProviderError,match='after one repair'):
        ExperimentProvider(settings(),c).structured('Frozen fixture',{'tasks':[{'box':'content'}]},AgentResult)
    assert len(sent)==len(c.ledger.rows(c.exp))==2 and FAILED==before
    assert [r['repair'] for r in c.ledger.rows(c.exp)]==[0,1]
    assert all(r['status']=='invalid_output' for r in c.ledger.rows(c.exp))
    assert 'requested_boxes=[]' in sent[1]['messages'][-1]['content']
    assert 'strategy.support' not in sent[1]['messages'][-1]['content']


def test_prompt_candidate_selection_and_hash_are_distinct_from_baseline(tmp_path,monkeypatch):
    _,cases=load('creative');case=next(x for x in cases if x.id=='LV02')
    text=(ROOT/'marketing_team/prompts/creative_contract_v2.txt').read_text();messages=[];identities=[]
    for selection in ['baseline','contract-v2']:
        folder=tmp_path/selection;folder.mkdir();c,_=controller(folder,budget())
        s=RunSettings(suite='creative',provider='groq',model='openai/gpt-oss-120b',groq_compatibility='shared-best-effort',creative_prompt=selection)
        def post(url,key,payload):messages.append(payload['messages'][0]['content']);return response(completed().model_dump_json())
        monkeypatch.setattr('marketing_team.providers.post',post)
        ExperimentProvider(s,c).structured('Frozen fixture',{'tasks':[{'box':'content'}]},AgentResult)
        identities.append(source_identity(ROOT/'evaluation/live/cases.vi.json',s,budget(),[case]))
    assert text not in messages[0] and text in messages[1]
    assert identities[0]['creative_prompt']['id']=='creative-v1'
    assert identities[1]['creative_prompt']['id']=='creative-contract-v2'
    assert identities[1]['creative_prompt']['prompt_assets']['candidate']==digest(text.encode())
    assert digest(identities[0])!=digest(identities[1])


@pytest.mark.parametrize('protocol',['matched','natural'])
def test_existing_comparative_cli_selects_all_candidates_offline(tmp_path,monkeypatch,protocol):
    def forbidden(*a,**k):pytest.fail('System dry-run constructed live provider')
    monkeypatch.setattr('evaluation.live.runner.ExperimentProvider',forbidden)
    out=tmp_path/'dry'
    assert main(['--suite','system','--provider','groq','--model','openai/gpt-oss-120b','--protocol',protocol,
        '--configuration','single','--configuration','static','--configuration','agentic',
        '--groq-compatibility','shared-best-effort','--strategy-prompt','contract-v2','--risk-cost-prompt','context-v2',
        '--creative-prompt','contract-v2','--budget',str(ROOT/'evaluation/live/proposed-specialist-budget.json'),
        '--dry-run','--output',str(out)])==0
    d=json.loads((out/'dry-run.json').read_text())
    assert d['configurations']==['single','static','agentic'] and d['external_requests']==0
    assert [d[field]['id'] for field in ['strategy_prompt','risk_cost_prompt','creative_prompt']]==[
        'strategy-contract-v2','risk-cost-context-v2','creative-contract-v2']


def test_system_provider_propagates_each_candidate_only_to_its_actual_role(tmp_path,monkeypatch):
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',groq_compatibility='shared-best-effort',
        strategy_prompt='contract-v2',risk_cost_prompt='context-v2',creative_prompt='contract-v2')
    c,_=controller(tmp_path,budget());sent=[]
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return response(AgentResult(text='Fixture output').model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    p=ExperimentProvider(s,c)
    labels=['strategy-contract-v2','risk-cost-context-v2','creative-contract-v2']
    for box in ['strategy','risk','content']:p.structured('Frozen role fixture',{'tasks':[{'box':box}]},AgentResult)
    for i,request in enumerate(sent):
        assert request['response_format']['json_schema']['strict'] is False
        content=request['messages'][0]['content']
        assert labels[i] in content and all(label not in content for j,label in enumerate(labels) if j!=i)
    path,cases=load('system');identity=source_identity(path,s,budget(),cases[:1])
    assert identity['resolved_schema_modes']=={'Analysis':'strict','ResearchPlan':'best-effort',
        'ResearchReport':'strict','AgentResult':'best-effort','other_schemas':'strict'}
    assert identity['settings']['strategy_prompt']=='contract-v2'
    assert identity['settings']['risk_cost_prompt']=='context-v2'
    assert identity['settings']['creative_prompt']=='contract-v2'
