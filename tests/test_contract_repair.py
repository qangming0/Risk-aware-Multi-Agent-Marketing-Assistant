"""Real LS02 failures, trusted repair guidance and explicit support routing offline."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from marketing_team.models import *
from marketing_team.engine import Engine
from marketing_team.providers import ProviderError,strict_schema,validation_diagnostic
from evaluation.live.cases import load
from evaluation.live.models import RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.security import digest,source_identity
from test_live_infrastructure import controller,response,transport_guard
from test_research_best_effort import budget

ROOT=Path(__file__).resolve().parents[1]
FAILED=json.loads((ROOT/'tests/fixtures/strategy/ls02-support-failures.json').read_text())


def valid_support():
    request=StrategySupport(objective='Compare public evidence',missing_information='Decision-critical source gap',
        justification='Current evidence does not resolve the choice',affected_decision='Fixture decision',expected_output='Bounded evidence summary')
    return AgentResult(status=Feedback.NEED_SUPPORT,text='Fixture draft with a documented gap',
        feedback=request.justification,support_requests=[SupportRequest(box=Box.RESEARCH,objective=request.objective,
            reason=request.justification,affected_task=Box.STRATEGY,context=request.model_dump_json())],
        strategy=StrategyReport(plan=StrategyPlan(objective='Fixture decision',unknowns=[request.missing_information]),
            decision=StrategyDecision(selected_option_id=None,rationale=request.justification,affected_decision=request.affected_decision),
            assessment=StrategyAssessment(sufficiency='CONDITIONAL',confidence='LOW',issues=[request.missing_information],
                refinement_justified=False,termination_reason='Support needed before decision'),support=[request]))


def settings(prompt='contract-v2'):
    return RunSettings(suite='strategy',provider='groq',model='openai/gpt-oss-120b',
        groq_compatibility='shared-best-effort',strategy_prompt=prompt)


def diagnostic(data,llm=True):
    with pytest.raises(ValidationError) as e:AgentResult.model_validate(data,context={'llm':True} if llm else None)
    return validation_diagnostic(e.value,strict_schema(AgentResult))


@pytest.mark.parametrize('item',FAILED,ids=['support-without-route','missing-review-and-gaps'])
def test_original_real_outputs_still_rejected(item):
    with pytest.raises(ValidationError):AgentResult.model_validate(item['response'],context={'llm':True})
    source=[json.loads(x) for x in (ROOT/item['source']).read_text().splitlines()][item['attempt']-1]
    assert digest(source['raw_content'].encode())==item['raw_content_sha256']


def test_missing_review_is_exact_and_nullable_fields_must_be_explicit():
    d=diagnostic(FAILED[1]['response']);error=d['errors'][0]
    assert error['code']=='missing_explicit_fields'
    assert error['missing_fields']==['review']
    assert error['missing_field_paths']==[['review']]
    assert 'null' in error['repair_instruction'] and 'complete response' in error['repair_instruction']


def test_nested_missing_fields_report_exact_schema_paths():
    data=valid_support().model_dump(mode='json');del data['strategy']['decision']['selected_option_id']
    error=diagnostic(data)['errors'][0]
    assert error['missing_fields']==['selected_option_id']
    assert error['missing_field_paths']==[['strategy','decision','selected_option_id']]


def test_support_feedback_is_actionable_without_prescribing_case_answer():
    error=diagnostic(FAILED[0]['response'])['errors'][0]
    assert error['constraint']=='support_consistency'
    text=error['repair_instruction']
    for field in ['feedback','requested_boxes','support_requests','reassessment_required','objective','reason','affected_task','context']:
        assert field in text
    assert 'nested strategy.support' in text and 'SUFFICIENT' in text
    assert FAILED[0]['response']['text'] not in text


def test_independent_strategy_sufficiency_error_explains_real_constraints():
    d=diagnostic(FAILED[1]['response'],llm=False);error=d['errors'][0]
    assert error['path']==['strategy'] and error['constraint']=='strategy_sufficiency'
    for token in ['selected_option_id','non-INFEASIBLE','plan.unknowns','assessment.issues','support','merely change labels']:
        assert token in error['repair_instruction']


def test_explicit_support_is_canonical_and_existing_router_consumes_it(tmp_path):
    result=valid_support();accepted=AgentResult.model_validate_json(result.model_dump_json(),context={'llm':True})
    before=accepted.model_dump(mode='json')
    a=Analysis(goal='Fixture decision',boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==Box.STRATEGY else Need.NOT_NEEDED,
        objective='Fixture decision' if b==Box.STRATEGY else '',reason='User task' if b==Box.STRATEGY else '') for b in Box])
    state=State(session_id='support-fixture',query=a.goal,analysis=a)
    Engine(artifact_dir=tmp_path).apply_support(state,'strategy',[Box.STRATEGY],accepted)
    assert accepted.model_dump(mode='json')==before
    by={r.box:r for r in state.analysis.boxes}
    assert by[Box.RESEARCH].necessity==Need.REQUIRED
    assert Box.RESEARCH in by[Box.STRATEGY].dependencies
    routed=state.support_context[Box.RESEARCH][0]
    assert routed['objective']==accepted.support_requests[0].objective
    assert routed['reason']==accepted.support_requests[0].reason
    assert routed['affected_task']=='strategy'


@pytest.mark.parametrize('item',FAILED,ids=['support','missing-field'])
def test_actual_repair_uses_sanitized_contract_feedback_once(tmp_path,monkeypatch,item):
    c,_=controller(tmp_path,budget());sent=[];replies=iter([response(json.dumps(item['response'])),response(valid_support().model_dump_json())])
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return next(replies)
    monkeypatch.setattr('marketing_team.providers.post',post)
    result=ExperimentProvider(settings(),c).structured('Frozen Strategy fixture',{'tasks':[{'box':'strategy'}]},AgentResult)
    assert result==valid_support()
    assert len(sent)==len(c.ledger.rows(c.exp))==2
    assert [r['repair'] for r in c.ledger.rows(c.exp)]==[0,1]
    assert all(r['response_format']['json_schema']['strict'] is False for r in sent)
    instruction=sent[1]['messages'][-1]['content']
    assert ('support_requests' in instruction) if item['attempt']==1 else ('review' in instruction)
    assert 'Preserve supported decisions' in instruction
    assert item['response']['text'] not in instruction


def test_two_real_failures_still_terminate_without_completion_or_third_attempt(tmp_path,monkeypatch):
    c,_=controller(tmp_path,budget());sent=[];replies=iter([response(json.dumps(x['response'])) for x in FAILED])
    def post(url,key,payload):sent.append(copy.deepcopy(payload));return next(replies)
    monkeypatch.setattr('marketing_team.providers.post',post)
    with pytest.raises(ProviderError,match='after one repair'):
        ExperimentProvider(settings(),c).structured('Fixture',{'tasks':[{'box':'strategy'}]},AgentResult)
    assert len(sent)==len(c.ledger.rows(c.exp))==2
    assert all(r['status']=='invalid_output' for r in c.ledger.rows(c.exp))


def test_sensitive_exception_prose_is_not_reflected_and_missing_fields_are_schema_owned():
    secret='gsk_private_credential_123456789 customer@example.com'
    exc=ValidationError.from_exception_data('AgentResult',[{'type':'value_error','loc':(),
        'input':{'private':secret},'ctx':{'error':ValueError('Missing output fields: review, '+secret)}}])
    d=validation_diagnostic(exc,strict_schema(AgentResult))
    assert d['errors'][0]['missing_fields']==['review']
    assert secret not in json.dumps(d) and 'customer@example.com' not in json.dumps(d)
    exc=ValidationError.from_exception_data('AgentResult',[{'type':'value_error','loc':(),
        'input':secret,'ctx':{'error':ValueError(secret)}}])
    d=validation_diagnostic(exc,strict_schema(AgentResult))
    assert secret not in json.dumps(d) and 'repair_instruction' not in d['errors'][0]


def test_prompt_candidate_is_explicit_and_identity_hash_is_recorded(tmp_path,monkeypatch):
    path,cases=load('strategy');case=next(x for x in cases if x.id=='LS02')
    candidate=(ROOT/'marketing_team/prompts/strategy_contract_v2.txt').read_text()
    captured=[]
    for selection in ['baseline','contract-v2']:
        folder=tmp_path/selection;folder.mkdir();c,_=controller(folder,budget());sent=[]
        def post(url,key,payload):sent.append(copy.deepcopy(payload));return response(valid_support().model_dump_json())
        monkeypatch.setattr('marketing_team.providers.post',post)
        s=settings(selection)
        ExperimentProvider(s,c).structured('Frozen Strategy fixture',{'tasks':[{'box':'strategy'}]},AgentResult)
        captured.append(sent[0]['messages'][0]['content'])
        identity=source_identity(path,s,budget(),[case])
        if selection=='contract-v2':
            assert identity['strategy_prompt']['id']=='strategy-contract-v2'
            assert identity['strategy_prompt']['prompt_assets']['candidate']==digest(candidate.encode())
    assert candidate not in captured[0] and candidate in captured[1]
    assert captured[1].startswith('Frozen Strategy fixture\n'+candidate)
