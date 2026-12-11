"""Budget-pinned resume, genuine production dispatch with HTTP stubs, manual review integrity."""
import json
from pathlib import Path
import pytest
from marketing_team.models import *
from marketing_team.agents import mock_analysis
from marketing_team.providers import ProviderError
from evaluation.live.cases import load
from evaluation.live.models import RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.runner import run
from evaluation.live.security import digest
from evaluation.live.review import analyze,DIMENSIONS
from test_live_infrastructure import budget,settings,Clock,response,install,controller,transport_guard

ROOT=Path(__file__).resolve().parents[1]


def execute(tmp_path,monkeypatch,cases=None,s=None,b=None,replies=None,**kwargs):
    path,default=load('coordinator');cases=cases or default[:2];s=s or settings();b=b or budget()
    sent=install(monkeypatch,replies or [response(),response()]);clock=Clock()
    result=run(cases,s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,
               approval_sha=digest(b.model_dump()),authorization_id='test-stub-only',clock=clock.read,sleep=clock.sleep,**kwargs)
    return result,sent,path,cases,s,b,clock


def test_successful_cases_never_rerun_and_exports_are_immutable(tmp_path,monkeypatch):
    result,sent,path,cases,s,b,clock=execute(tmp_path,monkeypatch)
    assert result['completed_units']==2 and len(sent)==2
    before={p.name:p.read_bytes() for p in (tmp_path/'run/units').glob('*.json')}
    def forbidden(*a,**k):pytest.fail('Completed case was rerun')
    monkeypatch.setattr('marketing_team.providers.post',forbidden)
    again=run(cases,s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,approval_sha=digest(b.model_dump()),
              authorization_id='same-approved-test',resume=True,clock=clock.read,sleep=clock.sleep)
    assert again['completed_units']==2
    assert before=={p.name:p.read_bytes() for p in (tmp_path/'run/units').glob('*.json')}
    assert (tmp_path/'run/summary-0001.json').exists() and (tmp_path/'run/summary-0002.json').exists()


@pytest.mark.parametrize('mutation',['model','budget','dataset','prompt','ledger'])
def test_incompatible_resume_is_rejected(tmp_path,monkeypatch,mutation):
    result,sent,path,cases,s,b,clock=execute(tmp_path,monkeypatch)
    ledger=tmp_path/'usage.sqlite3'
    if mutation=='model':s=s.model_copy(update={'model':'another-model'})
    if mutation=='budget':b=budget(max_requests=21)
    if mutation=='dataset':
        new=tmp_path/'dataset.json';new.write_text(path.read_text()+' ');path=new
    if mutation=='prompt':
        original=__import__('evaluation.live.runner',fromlist=['source_identity']).source_identity
        def changed(*args):
            data=original(*args);data['source_sha256']['candidate']='changed';return data
        monkeypatch.setattr('evaluation.live.runner.source_identity',changed)
    if mutation=='ledger':ledger=tmp_path/'missing.sqlite3'
    with pytest.raises(ValueError):run(cases,s,b,path,tmp_path/'run',ledger,opt_in=True,approval_sha=digest(b.model_dump()),
              authorization_id='test',resume=True,clock=clock.read,sleep=clock.sleep)
    assert len(sent)==2


def test_failed_case_preserved_and_resume_uses_remaining_budget(tmp_path,monkeypatch):
    result,sent,path,cases,s,b,clock=execute(tmp_path,monkeypatch,replies=[response(),ProviderError('auth',category='authentication')])
    assert result['completed_units']==1 and result['not_completed_units']==1
    old=[p.read_bytes() for p in sorted((tmp_path/'run/units').glob('*.json'))]
    sent=install(monkeypatch,[response()])
    again=run(cases,s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,approval_sha=digest(b.model_dump()),
              authorization_id='test',resume=True,retry_incomplete=True,clock=clock.read,sleep=clock.sleep)
    assert again['completed_units']==2 and len(sent)==1
    assert all(data in [p.read_bytes() for p in (tmp_path/'run/units').glob('*.json')] for data in old)
    assert again['local_usage_rows']==3


def test_shared_budget_does_not_reset_between_cases(tmp_path,monkeypatch):
    result,sent,*_=execute(tmp_path,monkeypatch,b=budget(max_requests=1),replies=[response()])
    assert len(sent)==1 and result['completed_units']==1 and result['not_completed_units']==1


def test_blinded_human_exports_have_no_config_identity_or_scores(tmp_path,monkeypatch):
    execute(tmp_path,monkeypatch)
    rows=[json.loads(x) for x in (tmp_path/'run/review-0001/review.jsonl').read_text().splitlines()]
    assert len(rows)==2 and len({r['output_id'] for r in rows})==2
    for row in rows:
        assert 'configuration' not in row and 'provider' not in row and 'case_id' not in row
        assert all(v is None for v in row['ratings'].values()) and row['status']=='NOT_EVALUATED'
    assert analyze(tmp_path/'run')['semantic_quality'] is None


def test_annotations_require_actual_reviewer_provenance(tmp_path,monkeypatch):
    execute(tmp_path,monkeypatch)
    rows=[json.loads(x) for x in (tmp_path/'run/review-0001/review.jsonl').read_text().splitlines()]
    rows[0]['ratings']['intent_alignment']=2
    annotation=tmp_path/'synthetic-test-annotations.jsonl'
    annotation.write_text('\n'.join(json.dumps(r) for r in rows))
    with pytest.raises(ValueError):analyze(tmp_path/'run',annotation)
    rows[0].update(reviewer='TEST_FIXTURE_REVIEWER',notes='Synthetic annotation for workflow test, not semantic evidence')
    annotation.write_text('\n'.join(json.dumps(r) for r in rows))
    assert analyze(tmp_path/'run',annotation)['semantic_quality']['intent_alignment']['n']==1


@pytest.mark.parametrize('agent',['research','strategy','risk_cost','creative'])
def test_each_specialist_uses_actual_engine_and_wire_with_local_evidence(tmp_path,monkeypatch,agent):
    path,cases=load(agent);case=cases[0];s=settings(agent);b=budget()
    def post(url,key,payload):
        user=json.loads(payload['messages'][1]['content'])
        assert not any(k in user for k in ('expected','rubric','fixture','split','id'))
        schema=payload['response_format']['json_schema']['name']
        if schema.startswith('Research'):
            from marketing_team.research_fixtures import mock_research
            schema_cls={'ResearchPlan':ResearchPlan,'ResearchReport':ResearchReport}[schema]
            answer=mock_research(user,schema_cls)
        else:
            analysis=Analysis(goal=user['goal'],boxes=[Requirement(box=x) for x in Box],constraints=user['constraints'],
                              information=[Information.model_validate(i) for i in user['information']],budget_vnd=user['budget_vnd'])
            state=State(session_id='wire-stub',query=user['goal'],analysis=analysis,
                        evidence=user['evidence'],results={Box(k):AgentResult.model_validate(v) for k,v in user['prior_results'].items()})
            if agent=='strategy':
                from marketing_team.strategy import mock_strategy
                answer=mock_strategy(AgentResult(text='Conditional fixture draft'),state,user['feedback'])
            elif agent=='risk_cost':
                from marketing_team.review import mock_review
                from marketing_team.engine import Engine
                answer=mock_review(Engine(),AgentResult(text='Conditional fixture review',assessment='ACCEPTABLE_WITH_CONDITIONS'),state)
            else:
                from marketing_team.creative import mock_creative
                answer=mock_creative(AgentResult(text='Conditional fixture draft'),state,user['feedback'])
        return response(answer.model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    clock=Clock()
    r=run([case],s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,approval_sha=digest(b.model_dump()),authorization_id='STUB',clock=clock.read,sleep=clock.sleep)
    assert r['completed_units']==1
    row=json.loads(next((tmp_path/'run/units').glob('*.json')).read_text())
    assert row['execution_usage']['physical_attempts']>=1 and row['result']['result'][{'research':'research','strategy':'strategy','risk_cost':'review','creative':'creative'}[agent]]


@pytest.mark.parametrize('architecture',['single','static','agentic'])
def test_all_system_live_paths_are_production_equivalent(tmp_path,monkeypatch,architecture):
    from evaluation.system.models import SingleDecision,SystemAnswer
    path,cases=load('system');case=next(c for c in cases if c.fixture=='caption')
    def post(url,key,payload):
        schema=payload['response_format']['json_schema']['name']
        user=json.loads(payload['messages'][1]['content'])
        assert 'expected' not in user and 'fixture' not in user and 'rubric' not in user
        if schema=='SingleDecision':answer=SingleDecision(answer=SystemAnswer(outcome='COMPLETE',text='Fixture caption'))
        elif schema=='Analysis':answer=mock_analysis(case.user_input,[])
        elif user.get('tasks'):
            from marketing_team.creative import mock_creative
            a=mock_analysis(case.user_input,[]);a.constraints=user['constraints']
            answer=mock_creative(AgentResult(text='Fixture caption'),State(session_id='stub',query=case.user_input,analysis=a),user.get('feedback',''))
        else:answer=AgentResult(text='Fixture summary')
        return response(answer.model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',post)
    b=budget();s=settings('system',configurations=[architecture]);clock=Clock()
    r=run([case],s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,approval_sha=digest(b.model_dump()),authorization_id='STUB',clock=clock.read,sleep=clock.sleep)
    assert r['completed_units']==1
    row=json.loads(next((tmp_path/'run/units').glob('*.json')).read_text())
    assert row['result']['config']['provider']=='groq'
    assert row['execution_usage']['physical_attempts']>=1
    assert row['result']['semantic_review']['intent_alignment'] is None
    assert row['result']['metrics']['common']['completion_expectation'] is None
    if architecture=='single':assert row['result']['telemetry']['delegations']==0


def test_orphaned_transport_requires_explicit_retry_after_crash(tmp_path,monkeypatch):
    import evaluation.live.runner as runner
    original=runner.execute_case
    def crash(case,configuration,settings,budget,provider):
        provider.structured('Coordinator',{'query':case.query},Analysis)
        raise RuntimeError('Synthetic crash after transport, before artifact')
    monkeypatch.setattr(runner,'execute_case',crash)
    with pytest.raises(RuntimeError):execute(tmp_path,monkeypatch,cases=load('coordinator')[1][:1],replies=[response()])
    monkeypatch.setattr(runner,'execute_case',original)
    def forbidden(*a,**k):pytest.fail('Ambiguous previous transport rerun without opt-in')
    monkeypatch.setattr('marketing_team.providers.post',forbidden)
    path,cases=load('coordinator');s=settings();b=budget();clock=Clock()
    result=run(cases[:1],s,b,path,tmp_path/'run',tmp_path/'usage.sqlite3',opt_in=True,
               approval_sha=digest(b.model_dump()),authorization_id='STUB',resume=True,clock=clock.read,sleep=clock.sleep)
    assert result['completed_units']==0 and result['local_usage_rows']==1


def test_resource_analysis_uses_all_persisted_attempts(tmp_path,monkeypatch):
    result,*_=execute(tmp_path,monkeypatch)
    data=analyze(tmp_path/'run')
    assert result['per_configuration']['isolated']['physical_attempts']==2
    assert data['per_configuration']['isolated']['reported_tokens']==30
    assert data['per_configuration']['isolated']['logical_calls']==2
    assert data['semantic_quality'] is None


def test_proposed_smoke_budget_reaches_stubbed_transport(tmp_path,monkeypatch):
    proposed=__import__('evaluation.live.models',fromlist=['ExperimentBudget']).ExperimentBudget.model_validate_json(
        (ROOT/'evaluation/live/proposed-smoke-budget.json').read_text())
    r,sent,*_=execute(tmp_path,monkeypatch,cases=load('coordinator')[1][:1],b=proposed,replies=[response()])
    assert len(sent)==1 and r['completed_units']==1


def test_manifest_identity_hash_matches_persisted_runtime_and_source_digests(tmp_path,monkeypatch):
    execute(tmp_path,monkeypatch)
    manifest=json.loads((tmp_path/'run/experiment.json').read_text())
    assert digest(manifest['identity'])==manifest['identity_sha256']
    assert len(manifest['identity']['runtime_sha256'])==2
