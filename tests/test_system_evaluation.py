import json
from pathlib import Path
import pytest
from evaluation.system.models import SystemEvaluationConfig
from evaluation.system.runner import evaluate,load_cases,write_run
from marketing_team.engine import Engine
from marketing_team.runtime import ExecutionPolicy

DATA=Path(__file__).resolve().parents[1]/'evaluation/system/cases.vi.json'

@pytest.mark.parametrize('architecture',['single','static','agentic'])
@pytest.mark.parametrize('case',load_cases(DATA),ids=lambda c:c.id)
def test_common_boundary_offline_cases(case,architecture):
    result,p=evaluate(case,SystemEvaluationConfig(architecture=architecture))
    assert result.answer.outcome in ('COMPLETE','PARTIAL','WAITING','BLOCKED')
    assert result.semantic_review.intent_alignment is None
    assert result.telemetry.tokens is None
    assert result.metrics.common['completion_expectation'] is True
    assert all('fixture' not in payload and 'expected' not in payload and 'rubric' not in payload and 'id' not in payload
               for _,payload,_ in p.calls)
    if architecture=='single':assert result.telemetry.delegations==0
    if architecture=='static':assert result.telemetry.support_reroutes==result.telemetry.revisions==result.telemetry.research_refinements==0


def test_config_switches_are_isolated_and_defaults_unchanged():
    for mechanism in ExecutionPolicy.model_fields:
        e=Engine(policy={mechanism:False})
        assert getattr(e.policy,mechanism) is False
        assert all(getattr(e.policy,k) is True for k in ExecutionPolicy.model_fields if k!=mechanism)
    assert Engine().limits['research_iterations']==2
    assert Engine(policy={'research_refinement':False}).limits['research_iterations']==1


def test_actual_ablation_paths():
    for kind,mechanism,event in [('support','dynamic_support','REROUTE'),('revision','cross_agent_feedback','REVISION'),('refinement','research_refinement','RESEARCH_REFINEMENT')]:
        case=next(c for c in load_cases(DATA) if c.fixture==kind)
        enabled,_=evaluate(case,SystemEvaluationConfig())
        disabled,_=evaluate(case,SystemEvaluationConfig(policy=ExecutionPolicy(**{mechanism:False})))
        assert any(e['kind']==event for e in enabled.events)
        assert not any(e['kind']==event for e in disabled.events)
        assert disabled.metrics.common['evidence_reference_integrity']


def test_dataset_and_no_overwrite(tmp_path):
    cases=load_cases(DATA)
    assert len(cases)==16 and sum(c.split=='held_out' for c in cases)==4
    out=tmp_path/'run'
    write_run(cases[:1],SystemEvaluationConfig(),out,DATA)
    assert {p.name for p in out.iterdir()}=={'run_config.json','cases.jsonl','metrics.json','report.md'}
    assert json.loads((out/'metrics.json').read_text())['semantic_quality'] is None
    with pytest.raises(FileExistsError):write_run(cases[:1],SystemEvaluationConfig(),out,DATA)
