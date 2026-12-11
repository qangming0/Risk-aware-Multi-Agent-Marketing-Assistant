"""Behavioral integration and stress checks; no semantic quality assertions."""
import json
from pathlib import Path
import pytest
from marketing_team.engine import Engine
from marketing_team.models import *
from marketing_team.providers import LiveProvider, MockProvider
from marketing_team.runtime import ExecutionControls
from evaluation.system.runner import load_cases
from evaluation.system.fixtures import SystemFixtureProvider
from evaluation.agents.fixtures import AgentFixtureProvider,scenario_state
from evaluation.agents.runner import load_cases as agent_cases

DATA=Path(__file__).resolve().parents[1]/'evaluation/system/cases.vi.json'


def system(kind,**kwargs):
    c=next(c for c in load_cases(DATA) if c.fixture==kind)
    p=SystemFixtureProvider(c)
    state=Engine(p,**kwargs).run(c.user_input,context=c.context)
    return state,p


def test_minimal_activation_and_research_skip():
    s,p=system('caption')
    assert [e.agent for e in s.events if e.kind=='DELEGATE']==['creative']
    assert not any(e.kind=='TOOL_CALL' for e in s.events)
    assert s.results[Box.CONTENT].creative


def test_structured_targeted_support_and_partial_handoff():
    s,p=system('support')
    assert any(e.kind=='REROUTE' for e in s.events)
    research_payload=next(payload for _,payload,schema in p.calls if schema=='ResearchPlan')
    assert research_payload['support_context']
    assert 'expected_output' in research_payload['support_context'][0]['context']
    partial,p=system('partial')
    assert partial.outcome=='PARTIAL'
    assert partial.statuses[Box.STRATEGY]==Status.COMPLETED


def test_review_feedback_and_revised_strategy_reach_creative():
    c=next(c for c in load_cases(DATA) if c.fixture=='revision').model_copy(update={
        'user_input':'Lập kế hoạch ngân sách 5 triệu và viết caption'})
    p=SystemFixtureProvider(c);s=Engine(p).run(c.user_input,context=c.context)
    assert s.outcome=='COMPLETE'
    revisions=[payload for _,payload,_ in p.calls if payload.get('feedback') and payload.get('tasks') and payload['tasks'][0]['box']=='strategy']
    assert revisions and revisions[0]['revision_context'][0]['review']['revision']['required_correction']
    creative=next(payload for _,payload,_ in p.calls if payload.get('tasks') and payload['tasks'][0]['box']=='content')
    assert creative['prior_results']['strategy']['strategy']['revision_reason']
    assert creative['prior_results']['risk']['review']['verdict']=='ACCEPTABLE_WITH_CONDITIONS'
    assert s.results[Box.CONTENT].creative.plan.strategy_id


def test_unresolved_critical_review_blocks_completion():
    s,p=system('revision',limits={'revision':0})
    assert s.outcome=='PARTIAL'
    assert s.results[Box.RISK].review.issues[0].blocking


def test_blocking_clarification_has_no_specialist_invocations():
    s,p=system('blocking')
    assert s.outcome=='WAITING' and not any(e.kind=='DELEGATE' for e in s.events)


def test_bounded_session_evidence_continuity_and_isolation():
    e=Engine(controls={'carry_evidence_records':1,'carry_evidence_chars':12})
    first=e.run('Nghiên cứu thị trường')
    second=e.run('Viết caption',first)
    assert len(second.evidence)==1 and len(next(iter(second.evidence.values()))['snippet'])<=12
    assert second.evidence_provenance
    assert all(r.relevance=='UNASSESSED' for r in second.research_evidence.values())
    assert not Engine().run('Viết caption').evidence
    assert first.research_evidence[next(iter(first.research_evidence))].relevance!='UNASSESSED'


def test_user_correction_replaces_budget_without_reusing_old_result():
    c=next(c for c in load_cases(DATA) if c.fixture=='correction')
    old=Engine().run('Lập kế hoạch ngân sách 5 triệu')
    p=SystemFixtureProvider(c);s=Engine(p).run(c.user_input,old,context=c.context)
    assert s.analysis.budget_vnd==2000000
    assert s.financial.known_total_vnd<=2000000
    assert s.results[Box.STRATEGY]!=old.results[Box.STRATEGY]


@pytest.mark.parametrize('limit',[0,1,2])
def test_global_logical_limits_bound_complete_workflow(limit):
    s,p=system('revision',limits={'llm':limit})
    assert len(p.calls)<=limit
    assert s.outcome=='PARTIAL'
    assert s.telemetry['logical_llm_invocations']<=limit


def test_zero_deadline_and_large_context_fail_without_requests():
    s,p=system('caption',controls={'deadline_seconds':0})
    assert not p.calls and s.outcome=='PARTIAL' and s.termination_reason=='deadline'
    c=next(c for c in load_cases(DATA) if c.fixture=='caption')
    c.context.constraints=['Long user constraint '*200]
    p=SystemFixtureProvider(c);s=Engine(p,controls={'max_context_chars':100}).run(c.user_input,context=c.context)
    assert not p.calls and s.termination_reason=='context_budget'


def test_refinement_failure_preserves_last_valid_partial_draft():
    c=next(c for c in agent_cases('strategy') if c['fixture']=='refinement')
    state,box=scenario_state(c);p=AgentFixtureProvider(c,state)
    r=Engine(p,limits={'llm':1}).execute(state,'strategy',[box],'')
    assert r.status==Feedback.PARTIAL and r.strategy and r.text
    assert len(p.calls)==1
    assert any(e.kind=='SPECIALIST_RECOVERY' for e in state.events)


def test_repeated_support_and_revision_terminate():
    s,p=system('support',limits={'feedback':0})
    assert s.outcome=='PARTIAL' and len(p.calls)<=32
    s,p=system('revision',limits={'strategy_refinements':0})
    assert s.outcome=='PARTIAL' and not any(e.kind=='REVISION' for e in s.events)


def test_local_refinement_budget_shared_across_invocations():
    c=next(c for c in agent_cases('strategy') if c['fixture']=='refinement')
    state,box=scenario_state(c);p=AgentFixtureProvider(c,state);e=Engine(p,limits={'strategy_refinements':1})
    e.execute(state,'strategy',[box],'')
    r=e.execute(state,'strategy',[box],'')
    assert state.counters['strategy_refinements']==1 and r.status==Feedback.PARTIAL


@pytest.mark.parametrize('cap',[0,1,2,3])
def test_http_repairs_respect_global_physical_cap_and_restore_configuration(monkeypatch,cap):
    calls=[]
    def post(url,key,payload):
        calls.append(payload)
        return {'choices':[{'finish_reason':'stop','message':{'content':'{broken'}}],
                'usage':{'prompt_tokens':10,'completion_tokens':2,'total_tokens':12}}
    monkeypatch.setattr('marketing_team.providers.post',post)
    p=LiveProvider(max_api_calls=10,max_completion_tokens=1000,min_request_interval_seconds=0)
    e=Engine(p,controls={'max_provider_requests':cap,'max_completion_tokens':200})
    s=e.run('Viết caption')
    assert len(calls)==min(cap,2)
    assert s.telemetry['provider_attempts']==len(calls)
    assert s.telemetry['repair_attempts']==max(0,len(calls)-1)
    assert p.max_api_calls==10 and p.max_completion_tokens==1000
    assert all(c['max_completion_tokens']==200 for c in calls)
    assert s.telemetry['reported_tokens']==({'prompt_tokens':10*len(calls),'completion_tokens':2*len(calls),'total_tokens':12*len(calls)} if calls else None)


def test_campaign_costs_and_api_costs_stay_distinct():
    s=Engine().run('Lập kế hoạch ngân sách 5 triệu')
    assert s.financial.known_total_vnd==4000000
    assert s.telemetry['api_cost'] is None and s.telemetry['reported_tokens'] is None
    assert s.telemetry['provider_attempts'] is None


@pytest.mark.parametrize('invalid',[{'max_provider_requests':-1},{'deadline_seconds':float('inf')},{'max_completion_tokens':0}])
def test_invalid_resource_controls_rejected(invalid):
    with pytest.raises(ValueError):ExecutionControls(**invalid)
