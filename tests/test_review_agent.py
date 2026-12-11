import pytest
from evaluation.agents.runner import evaluate,load_cases
from marketing_team.models import Cost,ReviewIssue

@pytest.mark.parametrize('case',load_cases('risk_cost'),ids=lambda c:c['id'])
def test_review_scenarios(case):
    r=evaluate(case)
    assert r['behavior_pass'],r
    if r['result']:
        review=r['result']['review']
        assert review['costs']['currency']=='VND'
        assert review['verdict']==r['result']['assessment']
        if case['fixture']=='budget':
            assert review['revision']['required_correction']
            assert review['issues'][0]['proposal_element']=='costs'
        if case['fixture']=='unknown':
            assert review['costs']['unknown_items']
            assert review['costs']['feasibility']=='UNKNOWN'
        if case['fixture']=='successful_revision':assert 'BUDGET' in review['addressed_issue_ids']

@pytest.mark.parametrize('value',[-1,True,2.5,'50'])
def test_money_validation_not_coerced(value):
    with pytest.raises(ValueError):Cost(item='Invalid',amount_vnd=value)
