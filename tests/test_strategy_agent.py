import pytest
from evaluation.agents.runner import evaluate,load_cases
from evaluation.agents.fixtures import AgentFixtureProvider,scenario_state
from marketing_team.engine import Engine
from marketing_team.models import *
from marketing_team.strategy import enforce_strategy

@pytest.mark.parametrize('case',load_cases('strategy'),ids=lambda c:c['id'])
def test_strategy_scenarios(case):
    r=evaluate(case)
    assert r['behavior_pass'],r
    assert r['semantic_quality'] is None
    if case['fixture']=='options':assert r['result']['strategy']['decision']['selected_option_id']=='O2'
    if case['fixture']=='revision':assert r['result']['strategy']['revision_reason']==case['feedback']
    if case['fixture']=='no_search':assert not any(e['kind']=='TOOL_CALL' for e in r['events'])
    if case['fixture']=='unknown':assert r['result']['costs'][0]['amount_vnd'] is None


def test_strategy_refinement_zero_and_global_limit():
    c=next(c for c in load_cases('strategy') if c['fixture']=='refinement')
    c={**c,'limits':{'strategy_refinements':0}}
    r=evaluate(c)
    assert r['observed']=='PARTIAL' and r['calls']==1
    c={**c,'limits':{'llm':0}}
    assert evaluate(c)['observed']=='REJECTED'


def test_support_contains_all_decision_context_and_no_gold_leakage():
    c=next(c for c in load_cases('strategy') if c['fixture']=='targeted_support')
    state,box=scenario_state(c);p=AgentFixtureProvider(c,state)
    r=Engine(p).execute(state,'strategy',[box],'')
    req=r.support_requests[0]
    assert req.box==Box.RESEARCH and req.affected_task==Box.STRATEGY
    assert all(k in req.context for k in ('missing_information','affected_decision','expected_output'))
    assert all('expected' not in payload and 'fixture' not in payload for _,payload,_ in p.calls)


def test_declared_feasibility_cannot_hide_cap_violation():
    c=next(c for c in load_cases('strategy') if c['fixture']=='budget')
    c={**c,'fixture':'infeasible'}
    assert evaluate(c)['observed']=='REJECTED'
