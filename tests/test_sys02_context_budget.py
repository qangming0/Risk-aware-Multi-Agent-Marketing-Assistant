"""Historical system call graph with explicitly synthetic downstream fixtures."""
import copy
import json
from pathlib import Path

import pytest

from marketing_team.models import *
from marketing_team.providers import ProviderError
from evaluation.live.models import RunSettings,ExperimentBudget
from evaluation.live.cases import load
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import QuotaStop
from evaluation.live.runner import execute_case
from evaluation.system.fixtures import SystemFixtureProvider
from test_live_infrastructure import controller,transport_guard

ROOT=Path(__file__).resolve().parents[1]
HISTORY=json.loads((ROOT/'tests/fixtures/system/sys02-live-context.json').read_text())


def creative_fixture(user,review=False,partial=False):
    """Software fixture only; no claim about a new model answer or real business."""
    text='DEMO fixture: bản nháp trung tính về cà phê, không khẳng định thuộc tính kinh doanh.'
    return AgentResult(status=Feedback.PARTIAL if partial else Feedback.COMPLETED,text=text,
        material_risk=review,risks=[Risk(level='MEDIUM',issue='Fixture requiring independent review',mitigation='Review fixture draft')] if review else [],
        creative=CreativeReport(plan=CreativePlan(objective=user['goal'],audience='Fixture readers',communication_objective='Fixture draft',
            tone='Neutral fixture',format='Fixture caption',constraints=user['constraints'],strategy_id=user['strategy_id'],review_id=user['review_id']),
            draft=CreativeDraft(text=text),assessment=CreativeAssessment(aligned=not partial,
                issues=['Unresolved fixture condition'] if partial else [],refinement_justified=False,termination_reason='Fixture only'),
            limitations=['OFFLINE FIXTURE: not new live output or semantic quality evidence']))


def review_fixture(user):
    return AgentResult(text='OFFLINE review fixture, advisory conditions only',assessment='ACCEPTABLE_WITH_CONDITIONS',
        review=ReviewReport(proposal_id=user['proposal_id'],costs=CostAssessment(items=[],known_total_vnd=0,unknown_items=[],feasibility='UNKNOWN'),
            verdict='ACCEPTABLE_WITH_CONDITIONS',limitations=['OFFLINE FIXTURE: not independent real-world review']))


def replay_system(tmp_path,monkeypatch,budget,review=False,partial=False,architecture='agentic'):
    path,cases=load('system');case=next(c for c in cases if c.id=='SYS02' and c.split=='dev')
    settings=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',configurations=[architecture],protocol='matched',
        groq_compatibility='shared-best-effort',strategy_prompt='contract-v2',risk_cost_prompt='context-v2',creative_prompt='contract-v3')
    c,clock=controller(tmp_path,budget);sent=[];captured=[];seed=iter(HISTORY);single=SystemFixtureProvider(case)
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));wire=payload['response_format']['json_schema'];user=json.loads(payload['messages'][1]['content'])
        if wire['name']=='SingleDecision':
            from evaluation.system.models import SingleDecision
            answer=single.structured(payload['messages'][0]['content'],user,SingleDecision)
            return {'choices':[{'finish_reason':'stop','message':{'content':answer.model_dump_json()}}]}
        if wire['name']=='Analysis' or user.get('tasks',[{}])[0].get('box')=='strategy':
            item=next(seed);assert item['response'].get('boxes') is not None or item['response'].get('strategy') is not None
            return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(item['response'],ensure_ascii=False)}}],'usage':item['usage']}
        if user.get('tasks',[{}])[0].get('box')=='content':answer=creative_fixture(user,review,partial)
        elif user.get('tasks',[{}])[0].get('box') in ('risk','cost'):answer=review_fixture(user)
        else:answer=AgentResult(text='OFFLINE synthesis fixture')
        return {'choices':[{'finish_reason':'stop','message':{'content':answer.model_dump_json()}}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    class Observe(ExperimentProvider):
        def _completion(self,payload,attempt,schema_name):
            captured.append(copy.deepcopy({**payload,**self.settings.generation.model_dump(exclude_none=True)}))
            return super()._completion(payload,attempt,schema_name)
    provider=Observe(settings,c);result=execute_case(case,architecture,settings,budget,provider)
    return result,c,clock,provider,sent,captured


def old_budget():
    return ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-e2e-budget.json').read_text())


def diagnostic_budget():
    # In-memory probe only, never a live authorization or proposed approved limit.
    return old_budget().model_copy(update=dict(max_requests=6,max_logical_calls=5,max_input_tokens_per_request=50000,
        tokens_per_minute=54000,max_total_tokens=324000,max_case_seconds=600,max_experiment_seconds=660))


def test_exact_historical_block_and_lossless_upstream_handoff(tmp_path,monkeypatch):
    result,c,_,p,sent,captured=replay_system(tmp_path,monkeypatch,old_budget())
    assert len(sent)==3 and len(captured)==4
    request=captured[-1];user=json.loads(request['messages'][1]['content'])
    assert len(json.dumps(request,ensure_ascii=False).encode())+512==16168
    upstream=AgentResult.model_validate(HISTORY[-1]['response'],context={'llm':True}).model_dump(mode='json')
    assert user['prior_results']=={'strategy':upstream}
    assert user['strategy_id'] and user['information']==HISTORY[0]['response']['information']
    assert user['tasks'][0]['box']=='content' and 'strategy' in user['tasks'][0]['dependencies']
    assert 'history' not in user and 'analysis' not in user
    assert c.ledger.rows(c.exp)[-1]['status']=='valid' and str(p.stopped)=='Conservative input estimate exceeds approved input bound'
    assert result['answer']['outcome']=='PARTIAL' and any(e['kind']=='AGENT_FAILED' for e in result['events'])
    assert 'content' in result['answer']['text'] and 'Không xem phương án này là đã được duyệt' in result['answer']['text']


@pytest.mark.parametrize('review',[False,True])
def test_historical_graph_completes_only_with_explicit_downstream_fixtures(tmp_path,monkeypatch,review):
    result,c,_,p,sent,captured=replay_system(tmp_path,monkeypatch,diagnostic_budget(),review=review)
    boxes=[json.loads(r['messages'][1]['content']).get('tasks',[{}])[0].get('box','coordinator') for r in sent]
    assert boxes==(['coordinator','strategy','strategy','content','risk'] if review else ['coordinator','strategy','strategy','content'])
    assert result['answer']['outcome']=='COMPLETE'
    assert c.ledger.experiment(c.exp)['logical']==(4 if review else 3)
    assert sum(r['repair'] for r in c.ledger.rows(c.exp))==1
    assert not any('findings' in json.loads(r['messages'][1]['content']) for r in sent)
    assert ('RISK_GATE' in [e['kind'] for e in result['events']]) is review
    assert result['config']['limits']['search']==5 and result['config']['limits']['image']==0


def test_partial_creative_never_becomes_approved_completion(tmp_path,monkeypatch):
    result,_,_,_,_,_=replay_system(tmp_path,monkeypatch,diagnostic_budget(),partial=True)
    assert result['answer']['outcome']=='PARTIAL'
    assert 'Không xem phương án này là đã được duyệt' in result['answer']['text']


def test_same_matched_caps_and_context_for_static_and_agentic(tmp_path,monkeypatch):
    outputs=[]
    for architecture in ['single','static','agentic']:
        folder=tmp_path/architecture;folder.mkdir()
        outputs.append(replay_system(folder,monkeypatch,diagnostic_budget(),architecture=architecture))
    configs=[item[0]['config'] for item in outputs]
    assert configs[0]['controls']==configs[1]['controls']==configs[2]['controls']
    assert configs[0]['limits']==configs[1]['limits']==configs[2]['limits']
    creative=[json.loads(item[4][-1]['messages'][1]['content']) for item in outputs[1:]]
    assert creative[0]==creative[1]
    assert configs[1]['policy']['cross_agent_feedback'] is False and configs[2]['policy']['cross_agent_feedback'] is True


def test_input_increase_without_tpm_increase_is_still_rejected(tmp_path):
    b=old_budget().model_copy(update={'max_input_tokens_per_request':22000})
    c,_=controller(tmp_path,b)
    with pytest.raises(QuotaStop,match='One reservation exceeds token-per-minute budget'):c.reserve(input_estimate=16168)
    assert c.ledger.rows(c.exp)==[]


def test_local_search_fixture_is_not_an_external_search_attempt(tmp_path,monkeypatch):
    from evaluation.live.models import RunSettings
    b=diagnostic_budget();c,_=controller(tmp_path,b)
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b')
    p=ExperimentProvider(s,c,{'E1':{'title':'Synthetic','url':'https://example.test/fixture','snippet':'Synthetic fixture only'}})
    assert len(p.search_limited('fixture',1))==1
    assert c.ledger.rows(c.exp)==[] and b.max_search_requests==0
    s2=s.model_copy(update={'allow_external_search':True});p2=ExperimentProvider(s2,c)
    with pytest.raises(QuotaStop,match='search request budget'):p2.search_limited('fixture',1)
    assert c.ledger.rows(c.exp)==[]


def test_revised_proposal_funds_actual_optional_review_path_without_lowering_guards(tmp_path,monkeypatch):
    b=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-context-budget-v2.json').read_text())
    result,c,_,_,sent,captured=replay_system(tmp_path,monkeypatch,b,review=True)
    reserve=b.max_input_tokens_per_request+b.max_completion_tokens
    assert reserve==24000 and b.tokens_per_minute==reserve
    assert b.max_total_tokens==b.max_requests*reserve==120000
    assert len(sent)==5 and c.ledger.experiment(c.exp)['logical']==4
    assert result['answer']['outcome']=='COMPLETE'
    assert all(len(json.dumps(r,ensure_ascii=False).encode())+512<=b.max_input_tokens_per_request for r in captured)
    assert b.max_case_seconds>=5*45+4*b.min_interval_seconds
    assert b.max_repairs==1 and b.max_search_requests==b.max_image_requests==0


def test_conditional_synthesis_path_still_fits_same_proposal(tmp_path,monkeypatch):
    """Existing all-synthetic fixture branch, distinct from historical Strategy.assessment."""
    b=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-context-budget-v2.json').read_text())
    _,cases=load('system');case=next(c for c in cases if c.id=='SYS02' and c.split=='dev')
    fixture=SystemFixtureProvider(case);sent=[]
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload));name=payload['response_format']['json_schema']['name']
        answer=fixture.structured(payload['messages'][0]['content'],json.loads(payload['messages'][1]['content']),
            {'Analysis':Analysis,'AgentResult':AgentResult}[name])
        return {'choices':[{'finish_reason':'stop','message':{'content':answer.model_dump_json()}}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',configurations=['agentic'],
        groq_compatibility='shared-best-effort',strategy_prompt='contract-v2',risk_cost_prompt='context-v2',creative_prompt='contract-v3')
    c,_=controller(tmp_path,b);result=execute_case(case,'agentic',s,b,ExperimentProvider(s,c))
    assert len(sent)==3 and 'findings' in json.loads(sent[-1]['messages'][1]['content'])
    assert result['answer']['outcome']=='COMPLETE'
    assert not any(e['kind']=='SYNTHESIS_FALLBACK' for e in result['events'])
    assert all(len(json.dumps(r,ensure_ascii=False).encode())+512<=b.max_input_tokens_per_request for r in sent)
