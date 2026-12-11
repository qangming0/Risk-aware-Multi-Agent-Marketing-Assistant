import pytest
from evaluation.agents.runner import evaluate,load_cases
from evaluation.agents.fixtures import AgentFixtureProvider,scenario_state
from marketing_team.engine import Engine
from marketing_team.models import *

@pytest.mark.parametrize('case',load_cases('creative'),ids=lambda c:c['id'])
def test_creative_scenarios(case):
    r=evaluate(case)
    assert r['behavior_pass'],r
    if case['fixture']=='no_image':assert not any(e['kind']=='TOOL_CALL' for e in r['events'])
    if case['fixture']=='image_failure':assert r['result']['text'] and not r['result']['artifact_path']
    if case['fixture']=='missing_details':assert '[TÊN QUÁN]' in r['result']['text']
    if case['fixture']=='refinement':assert r['calls']==2 and r['result']['creative']['revision_reason']


def test_creative_refinement_cannot_bypass_local_bound():
    c=next(c for c in load_cases('creative') if c['fixture']=='refinement')
    c={**c,'limits':{'creative_refinements':0}}
    r=evaluate(c)
    assert r['observed']=='PARTIAL' and r['calls']==1


def test_image_prompt_cannot_activate_unrequested_tool():
    c=next(c for c in load_cases('creative') if c['fixture']=='image')
    c={**c,'image':False}
    r=evaluate(c)
    assert r['observed']=='REJECTED' and not any(e['kind']=='TOOL_CALL' for e in r['events'])
