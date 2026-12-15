"""Matched semantic interface, independent Single baseline and durable stub journal."""
import json
from pathlib import Path

from marketing_team.providers import GroqProvider
from evaluation.live.models import RunSettings,GenerationSettings
from evaluation.live.security import digest,interface_identity
from evaluation.live.runner import run
from evaluation.live.cases import load
from evaluation.system.runner import evaluate
from evaluation.system.models import SystemEvaluationConfig
from test_supervisor_lifecycle import Wire
from test_supervisor_v2 import decision,task
from test_live_infrastructure import budget,Clock,transport_guard


def test_static_and_agentic_share_compact_input_and_caps(monkeypatch):
    _,cases=load('system');case=next(c for c in cases if c.id=='SYS09')
    inputs=[]
    for architecture in ('static','agentic'):
        wire=Wire(decision([task('strategy')],budget_vnd=5000000),amounts=(6000000,4000000))
        monkeypatch.setattr('marketing_team.providers.post',wire)
        p=GroqProvider(max_api_calls=8,max_completion_tokens=8192)
        config=SystemEvaluationConfig(architecture=architecture,coordinator_interface='supervisor-v2',
            limits={'llm':7},controls={'max_provider_requests':8,'max_completion_tokens':8192})
        result,_=evaluate(case,config,p)
        inputs.append(wire.requests[0])
        assert result.config.controls==config.controls and result.config.limits==config.limits
        assert sum(e['kind']=='REVISION' for e in result.events)==(architecture=='agentic')
    assert inputs[0]==inputs[1]


def test_single_stays_single_decision_and_has_no_coordinator(monkeypatch):
    _,cases=load('system');case=next(c for c in cases if c.id=='SYS02')
    from evaluation.system.models import SingleDecision,SystemAnswer
    seen=[]
    def post(url,key,body):
        seen.append(body['response_format']['json_schema']['name'])
        return {'choices':[{'finish_reason':'stop','message':{'content':SingleDecision(answer=SystemAnswer(
            outcome='COMPLETE',text='Một chút cà phê cho khoảnh khắc của bạn.')).model_dump_json()}}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    result,_=evaluate(case,SystemEvaluationConfig(architecture='single',coordinator_interface='supervisor-v2'),GroqProvider())
    assert result.answer.outcome=='COMPLETE' and seen==['SingleDecision']


def test_exact_live_runner_persists_compact_and_canonical_trace_offline(tmp_path,monkeypatch):
    path,cases=load('system');case=next(c for c in cases if c.id=='SYS09')
    wire=Wire(decision([task('strategy')],budget_vnd=5000000))
    monkeypatch.setattr('marketing_team.providers.post',wire)
    settings=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',
        interface_version='supervisor-v2',groq_compatibility='shared-best-effort',generation=GenerationSettings(temperature=.2))
    b=budget();clock=Clock();out=tmp_path/'run'
    result=run([case],settings,b,path,out,tmp_path/'local-fixture-ledger.sqlite3',opt_in=True,
        approval_sha=digest(b.model_dump(mode='json')),authorization_id='offline-supervisor-fixture',clock=clock.read,sleep=clock.sleep)
    assert result['completed_units']==1
    row=json.loads(next((out/'units').glob('*.json')).read_text())
    assert row['coordinator_traces'][0]['raw_coordinator_decision']['mode']=='DELEGATE'
    assert len(row['coordinator_traces'][0]['canonical_analysis']['boxes'])==8
    assert row['schema_requests'][0]['schema']=='CoordinatorDecisionV2'
    assert all(b['temperature']==.2 for b in wire.requests)
    identity=interface_identity(settings)
    assert identity['coordinator_wire_sha256']==row['coordinator_traces'][0]['schema_sha256']


def test_supervisor_transport_retries_are_rejected_before_transport(tmp_path):
    import pytest
    from evaluation.live.provider import ExperimentProvider
    from test_live_infrastructure import controller
    settings=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',interface_version='supervisor-v2')
    control,_=controller(tmp_path,budget(max_transport_retries=1))
    with pytest.raises(ValueError,match='does not permit transport retries'):
        ExperimentProvider(settings,control)


def test_product_provider_factory_selects_supervisor_without_network():
    from marketing_team.engine import Engine
    from marketing_team.providers import create_provider
    assert Engine(create_provider('mock')).supervisor_mode
