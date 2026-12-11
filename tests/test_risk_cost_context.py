"""Offline historical LK01 pipeline replay and contextual review safeguards."""
import copy
import json
from pathlib import Path
import traceback

import pytest
from pydantic import ValidationError

from marketing_team.models import *
from marketing_team.engine import Engine
from evaluation.live.cases import execute_specialist
from evaluation.live.models import LiveCase,RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.security import source_identity,digest
from test_live_infrastructure import controller,transport_guard
from test_research_best_effort import budget
from test_core_reliability import Stub,analysis,delegates

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=json.loads((ROOT/'tests/fixtures/risk_cost/lk01-context-failure.json').read_text())


def case():return LiveCase(id='LK01',split='dev',agent='risk_cost',**copy.deepcopy(FIXTURE['runtime_input']))


def setup(tmp_path,monkeypatch,data=None,prompt='baseline'):
    c,_=controller(tmp_path,budget());sent=[]
    answer=FIXTURE['response'] if data is None else data
    def post(url,key,payload):
        sent.append(copy.deepcopy(payload))
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(answer,ensure_ascii=False)}}],
                'usage':FIXTURE['recorded_usage']}
    monkeypatch.setattr('marketing_team.providers.post',post)
    settings=RunSettings(suite='risk_cost',provider='groq',model='openai/gpt-oss-120b',
        groq_compatibility='shared-best-effort',risk_cost_prompt=prompt)
    return ExperimentProvider(settings,c),c,sent,settings


def synthetic_owner_consistent_response():
    """Explicitly edited test response, NOT an automatic correction of the real output."""
    data=copy.deepcopy(FIXTURE['response'])
    data['assessment']='REVISION_REQUIRED'
    data['revision_target']=data['review']['revision']['target']='strategy'
    for issue in data['review']['issues']:issue['affected_agent']='strategy'
    return data


@pytest.mark.parametrize('prompt',['baseline','context-v2'])
def test_unchanged_real_response_is_provider_valid_but_contextually_invalid(tmp_path,monkeypatch,prompt):
    original=copy.deepcopy(FIXTURE['response'])
    AgentResult.model_validate(original,context={'llm':True})
    p,c,sent,_=setup(tmp_path,monkeypatch,prompt=prompt)
    with pytest.raises(ValueError,match='^Review verdict and handoff disagree$') as e:
        execute_specialist(case(),p,budget())
    last=traceback.extract_tb(e.value.__traceback__)[-1]
    assert Path(last.filename).as_posix().endswith('/marketing_team/review.py') and last.name=='enforce_review'
    assert len(sent)==len(c.ledger.rows(c.exp))==1
    assert p.call_records[0]['outcome']=='valid' and 'diagnostic' not in p.call_records[0]
    assert c.ledger.rows(c.exp)[0]['status']=='valid'
    assert c.ledger.rows(c.exp)[0]['total_tokens']==4501
    assert FIXTURE['response']==original


def test_fixture_matches_historical_public_output():
    row=json.loads((ROOT/FIXTURE['source']).read_text().splitlines()[0])
    assert digest(row['raw_content'].encode())==FIXTURE['raw_content_sha256']
    assert json.loads(row['raw_content'])==FIXTURE['response']


def test_synthetic_consistent_request_passes_actual_review_pipeline_and_retains_overrun(tmp_path,monkeypatch):
    data=synthetic_owner_consistent_response();p,c,sent,_=setup(tmp_path,monkeypatch,data=data,prompt='context-v2')
    result=execute_specialist(case(),p,budget())['result']
    assert result['status']=='NEED_REVISION' and result['revision_target']=='strategy'
    assert result['assessment']==result['review']['verdict']=='REVISION_REQUIRED'
    assert result['review']['revision']['target']=='strategy'
    assert result['review']['issues'][0]['blocking'] is True
    assert result['review']['constraints'][0]['status']=='FAIL'
    financial=json.loads(sent[0]['messages'][1]['content'])['financial_context']
    assert financial['known_total_vnd']==2500000 and financial['cap_vnd']==2000000
    assert financial['known_total_vnd']-financial['cap_vnd']==500000
    assert financial['estimated_total_vnd']==2500000 and financial['user_stated_total_vnd']==0
    assert financial['feasibility']==result['review']['costs']['feasibility']=='OVER_CAP'
    assert result['costs'][0]['basis']==result['review']['costs']['items'][0]['basis']=='ESTIMATE'
    assert len(sent)==1


@pytest.mark.parametrize('tamper,message', [
    ('total','Review total disagrees with deterministic financial total'),
    ('provenance','Review omits/changes proposal cost components'),
    ('identity','Review targets stale/unavailable proposal'),
    ('handoff_target','Revision request and result disagree'),
])
def test_contextual_and_financial_guards_are_not_weakened(tmp_path,monkeypatch,tamper,message):
    data=synthetic_owner_consistent_response()
    if tamper=='total':data['review']['costs']['known_total_vnd']=2000000
    if tamper=='provenance':data['review']['costs']['items'][0]['basis']='USER_STATED'
    if tamper=='identity':data['review']['proposal_id']='unavailable-proposal'
    if tamper=='handoff_target':data['revision_target']='cost'
    p,_,_,_=setup(tmp_path,monkeypatch,data=data)
    with pytest.raises(ValueError,match=message):execute_specialist(case(),p,budget())


def test_revision_target_cost_is_not_forbidden_by_enum_but_is_not_an_upstream_owner():
    result=AgentResult.model_validate(FIXTURE['response'],context={'llm':True})
    assert result.revision_target==Box.COST
    assert result.review.revision.target==result.review.issues[0].affected_agent==Box.COST
    assert 'cost' not in case().upstream and 'strategy' in case().upstream


def test_unknown_cost_is_not_converted_to_zero_or_verified_spending():
    c=case();proposal=c.upstream['strategy'].model_copy(deep=True)
    proposal.costs.append(Cost(item='Quote not available',amount_vnd=None,basis='UNKNOWN'))
    a=analysis({Box.STRATEGY:Need.REQUIRED},budget_vnd=2000000)
    state=State(session_id='provenance-fixture',query=c.query,analysis=a,results={Box.STRATEGY:proposal})
    engine=Engine();financial=engine.financial_assessment(state);items=engine.cost_items(state)
    assert financial.known_total_vnd==financial.estimated_total_vnd==2500000
    assert financial.user_stated_total_vnd==0 and financial.feasibility=='OVER_CAP'
    assert 'Quote not available' in financial.unknown_items
    assert items[-1].amount_vnd is None and items[-1].basis=='UNKNOWN'


def test_valid_revision_is_routed_to_existing_strategy_owner(tmp_path):
    runtime=case();a=analysis({Box.STRATEGY:Need.REQUIRED,Box.RISK:Need.REQUIRED,Box.COST:Need.REQUIRED},budget_vnd=2000000)
    second_strategy=[];calls=[0]
    def respond(payload):
        owner=payload['tasks'][0]['box']
        if owner=='strategy':
            calls[0]+=1
            if calls[0]==1:return runtime.upstream['strategy'].model_copy(deep=True)
            second_strategy.append(copy.deepcopy(payload))
            return AgentResult(status=Feedback.NEED_INFORMATION,feedback='Synthetic stop after routing; user input needed')
        assert owner in ('risk','cost')
        return AgentResult.model_validate(synthetic_owner_consistent_response(),context={'llm':True})
    state=Engine(Stub(a,respond),artifact_dir=tmp_path).run(runtime.query)
    assert delegates(state)[:3]==['strategy','risk_cost','strategy']
    assert len(second_strategy)==1
    assert any(e.kind=='REVISION' and e.detail=='strategy' for e in state.events)
    context=second_strategy[0]['revision_context'][0]
    assert context['requester']=='risk_cost'
    assert context['review']['revision']['target']=='strategy'
    assert state.outcome=='WAITING'  # Software routing fixture, not a fabricated resolved plan.


def test_revision_issue_references_remain_canonical():
    data=synthetic_owner_consistent_response();data['review']['revision']['issue_ids']=['NOT_PRESENT']
    with pytest.raises(ValidationError,match='existing issues'):
        AgentResult.model_validate(data,context={'llm':True})


def test_prompt_candidate_is_explicit_and_hash_pinned(tmp_path,monkeypatch):
    candidate=(ROOT/'marketing_team/prompts/risk_cost_context_v2.txt').read_text()
    messages=[]
    for selection in ['baseline','context-v2']:
        directory=tmp_path/selection;directory.mkdir()
        p,_,sent,s=setup(directory,monkeypatch,prompt=selection)
        with pytest.raises(ValueError,match='Review verdict and handoff disagree'):
            execute_specialist(case(),p,budget())
        messages.append(sent[0]['messages'][0]['content'])
        if selection=='context-v2':
            identity=source_identity(ROOT/'evaluation/live/cases.vi.json',s,budget(),[case()])
            assert identity['risk_cost_prompt']['id']=='risk-cost-context-v2'
            assert identity['risk_cost_prompt']['prompt_assets']['candidate']==digest(candidate.encode())
    assert candidate not in messages[0] and candidate in messages[1]
