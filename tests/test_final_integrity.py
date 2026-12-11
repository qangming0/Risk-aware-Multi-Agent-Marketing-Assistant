"""Release gates, not semantic intelligence scores."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import pytest

from marketing_team.engine import Engine
from marketing_team.models import *
from marketing_team.providers import MockProvider
from marketing_team.runtime import ExecutionContext
from evaluation.system.models import SemanticReview,SystemAnswer,SystemEvaluationConfig
from evaluation.system.runner import load_cases,run_single,validate_answer,evaluate
from evaluation.agents.runner import evaluate as evaluate_agent,load_cases as agent_cases
from evaluation.agents.fixtures import AgentFixtureProvider

ROOT=Path(__file__).resolve().parents[1]


def test_all_original_test_modules_and_frozen_history_are_byte_identical():
    data=json.loads((ROOT/'docs/development/v0.5.0-baseline-integrity.json').read_text())
    assert len(data['original_tests'])==8
    for path,digest in {**data['original_tests'],**data['protected_hashes']}.items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
    tree=ast.parse((ROOT/'marketing_team/agents.py').read_text())
    prompt=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                and any(isinstance(t,ast.Name) and t.id=='ANALYZE' for t in n.targets))
    assert hashlib.sha256(prompt.strip().encode()).hexdigest()==data['coordinator_prompt_sha256']
    assert len(set(AGENTS.values()))==5


def test_new_runner_explicitly_rejects_real_provider(monkeypatch,tmp_path):
    from evaluation.system.__main__ import main
    monkeypatch.setattr(sys,'argv',['runner','--provider','groq','--output',str(tmp_path/'run')])
    with pytest.raises(SystemExit) as e:main()
    assert e.value.code==2 and not (tmp_path/'run').exists()


def test_unexpected_programming_errors_are_not_fixture_passes(monkeypatch):
    def broken(*args):raise KeyError('Programming failure, not an expected invalid output')
    monkeypatch.setattr(AgentFixtureProvider,'strategy',broken)
    c=next(c for c in agent_cases('strategy') if c['fixture']=='invalid').copy()
    c['fixture']='sufficient'
    with pytest.raises(KeyError):evaluate_agent(c)


@pytest.mark.parametrize('url',['https://user:secret@example.test/source','https://example.test/?api_key=sk-1234567890abc','file:///etc/passwd'])
def test_context_evidence_cannot_smuggle_sensitive_locators(url):
    with pytest.raises(ValueError):ExecutionContext(evidence={'E1':{'title':'Source','url':url,'snippet':'Data'}})


def test_single_budget_guard_preserves_unknowns_and_conflicts():
    context=ExecutionContext(budget_vnd=100)
    a=SystemAnswer(outcome='COMPLETE',text='Conditional',costs=[Cost(item='Fee',amount_vnd=10),Cost(item='Fee',amount_vnd=20)])
    assert validate_answer(a,context,{}).outcome=='PARTIAL'
    a.costs=[Cost(item='Unquoted supplier fee')]
    r=validate_answer(a,context,{})
    assert r.outcome=='PARTIAL' and r.costs[0].amount_vnd is None


def test_single_tools_use_one_role_and_same_evidence_policy():
    c=next(c for c in load_cases(ROOT/'evaluation/system/cases.vi.json') if c.fixture=='refinement')
    r,p=evaluate(c,SystemEvaluationConfig(architecture='single'))
    assert r.telemetry.search_attempts==2 and r.telemetry.delegations==0
    assert all(e['agent']=='single' for e in r.events)
    assert any(payload.get('tool_results') for _,payload,_ in p.calls)


def test_all_ablation_other_mechanisms_and_safety_remain_active():
    cases=load_cases(ROOT/'evaluation/system/cases.vi.json')
    support=next(c for c in cases if c.fixture=='support')
    revision=next(c for c in cases if c.fixture=='revision')
    refine=next(c for c in cases if c.fixture=='refinement')
    assert evaluate(support,SystemEvaluationConfig(policy={'cross_agent_feedback':False}))[0].telemetry.support_reroutes>0
    assert evaluate(revision,SystemEvaluationConfig(policy={'dynamic_support':False}))[0].telemetry.revisions>0
    assert evaluate(refine,SystemEvaluationConfig(policy={'dynamic_support':False}))[0].telemetry.research_refinements>0
    r,_=evaluate(revision,SystemEvaluationConfig(policy={'cross_agent_feedback':False}))
    assert r.answer.outcome=='PARTIAL'  # Disabling revisions never approves the over-cap draft.


def test_cli_mock_resource_flags(monkeypatch,capsys):
    import cli
    monkeypatch.setattr(sys,'argv',['cli','Viết caption','--json','--max-llm-calls','0'])
    cli.main()
    result=json.loads(capsys.readouterr().out)
    assert result['outcome']=='PARTIAL'
    assert result['telemetry']['logical_llm_invocations']==0


def test_typed_roles_and_retry_cannot_drop_production_report():
    from marketing_team.specialists import validate_specialist
    from evaluation.agents.fixtures import scenario_state
    c=agent_cases('strategy')[0];s,box=scenario_state(c)
    class Required(MockProvider):require_specialist_reports=True
    with pytest.raises(ValueError):validate_specialist(Engine(Required()),s,'strategy',AgentResult(text='Missing report'))


def test_late_provider_completion_is_provisional(monkeypatch):
    # A blocked call cannot be cancelled, but it must not become an on-time COMPLETE turn.
    from evaluation.system.fixtures import SystemFixtureProvider
    c=next(c for c in load_cases(ROOT/'evaluation/system/cases.vi.json') if c.fixture=='caption')
    p=SystemFixtureProvider(c);e=Engine(p)
    original=p.structured
    def delayed(instructions,payload,schema):
        result=original(instructions,payload,schema)
        e.ledger.started-=181
        return result
    monkeypatch.setattr(p,'structured',delayed)
    s=e.run(c.user_input)
    assert s.outcome=='PARTIAL' and s.termination_reason=='deadline'


def test_new_versioned_dataset_and_prompt_identities():
    data=json.loads((ROOT/'docs/development/v0.5.0-offline-manifest.json').read_text())
    assert data['semantic_quality']=='NOT_EVALUATED' and data['authored_nonblind']
    for path,digest in data['assets'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest


def test_review_cannot_invent_addressed_issue_ids():
    from evaluation.agents.fixtures import scenario_state
    from marketing_team.review import enforce_review
    c=next(c for c in agent_cases('risk_cost') if c['fixture']=='successful_revision')
    state,box=scenario_state(c);p=AgentFixtureProvider(c,state);engine=Engine(p)
    result=engine.execute(state,'risk_cost',[box],'')
    result.review.addressed_issue_ids=['INVENTED']
    with pytest.raises(ValueError):enforce_review(engine,result,state)


def test_new_unknown_cost_identified_by_review_is_preserved():
    from evaluation.agents.fixtures import scenario_state
    from marketing_team.review import enforce_review,mock_review
    c=next(c for c in agent_cases('risk_cost') if c['fixture']=='valid')
    state,box=scenario_state(c);engine=Engine();engine._current_group=[box]
    result=AgentResult(text='Chưa có báo giá cho vật tư bổ sung',assessment='ACCEPTABLE_WITH_CONDITIONS',
                       costs=[Cost(item='Vật tư bổ sung chưa có báo giá')])
    result=mock_review(engine,result,state)
    result=enforce_review(engine,result,state)
    assert result.status==Feedback.PARTIAL
    assert result.review.costs.known_total_vnd==40
    assert result.review.costs.feasibility=='UNKNOWN'
    assert result.review.costs.items[-1].amount_vnd is None
