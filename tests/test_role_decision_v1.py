"""New semantic decisions, pure adapters and real Engine paths under HTTP stubs."""
import copy
import json
from pathlib import Path

import pytest

from marketing_team.models import *
from marketing_team.decisions import *
from marketing_team.engine import Engine
from marketing_team.providers import ProviderError, strict_schema
from marketing_team.strategy import enforce_strategy
from marketing_team.creative import enforce_creative
from marketing_team.review import enforce_review, proposal_identity
from evaluation.live.models import RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.cases import load, execute_specialist
from evaluation.live.runner import execute_case, run
from evaluation.live.role_decision_offline import SyntheticTransport, project_fixture
from evaluation.live.security import source_identity, interface_identity, digest
from evaluation.system.fixtures import SystemFixtureProvider
from test_live_infrastructure import controller, budget, transport_guard

ROOT=Path(__file__).resolve().parents[1]


def settings(**changes):
    return RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',
        interface_version='role-decision-v1',groq_compatibility='shared-best-effort',**changes)


def dev(case_id):
    _,cases=load('system')
    return next(c for c in cases if c.id==case_id and c.split=='dev')


def strategy(**changes):
    option=StrategyOption(id='chosen',approach='Dùng một thông điệp trung tính',tradeoffs=['Giới hạn phạm vi'],
                          feasibility='CONDITIONAL')
    data=dict(intent='DELIVER',handoff='Phương án có điều kiện',plan=StrategyPlan(objective='Chọn thông điệp',options=[option]),
        decision=StrategyDecision(selected_option_id='chosen',rationale='Phù hợp dữ kiện',affected_decision='Nội dung caption'),
        assessment=StrategyAssessment(sufficiency='CONDITIONAL',confidence='LOW',refinement_justified=False,
            termination_reason='Bản nháp để đánh giá'),material_risk=False)
    data.update(changes);return StrategyDecisionV1(**data)


def creative(**changes):
    data=dict(action=ActionV1(kind='DELIVER'),plan=CreativeBriefV1(objective='Viết caption',audience='Người đọc',
        communication_objective='Giới thiệu cà phê',tone='Trung tính',format='Caption'),
        draft=CreativeDraft(text='Một chút cà phê cho khoảnh khắc của bạn.'),material_risk=False,
        assessment=CreativeAssessment(aligned=True,refinement_justified=False,termination_reason='Đã kiểm bản nháp'))
    data.update(changes);return CreativeDecisionV1(**data)


def payload(box='strategy',**changes):
    p=dict(tasks=[{'box':box}],strategy_id=None,review_id=None)
    p.update(changes);return p


def state_for_review(unknown=False):
    a=Analysis(goal='Đánh giá ngân sách',budget_vnd=100,boxes=[Requirement(box=b) for b in Box])
    selected=strategy()
    selected.plan.options[0].costs=[Cost(item='Khoản minh họa',amount_vnd=None if unknown else 80,
        basis='UNKNOWN' if unknown else 'ESTIMATE')]
    s=State(session_id='offline',query=a.goal,analysis=a,results={Box.STRATEGY:adapt_decision(selected,payload())})
    return s,payload('risk',proposal_id=proposal_identity(s.results[Box.STRATEGY]))


def execute(tmp_path,monkeypatch,case_id='SYS02',architecture='agentic',b=None,**transport_options):
    case=dev(case_id);b=b or budget();c,clock=controller(tmp_path,b)
    s=settings(configurations=[architecture]);stub=SyntheticTransport(case,**transport_options)
    monkeypatch.setattr('marketing_team.providers.post',stub)
    p=ExperimentProvider(s,c);result=execute_case(case,architecture,s,b,p)
    return result,p,c,stub


def test_exact_copy_and_selected_costs_without_mutating_inputs():
    d=strategy();before=d.model_dump();r=adapt_decision(d,payload())
    assert r.strategy.decision.selected_option_id=='chosen' and r.assessment is None
    assert r.requested_boxes==[] and r.support_requests==[] and d.model_dump()==before
    c=creative();r=adapt_decision(c,payload('content',strategy_id='trusted-binding'))
    assert r.text==c.draft.text and r.image_prompt==c.draft.image_prompt
    assert r.creative.plan.strategy_id=='trusted-binding'


def test_research_support_has_one_authority_and_routes_through_engine():
    request=ResearchSupportV1(target='research',objective='Tìm nguồn cho lựa chọn',reason='Thiếu bằng chứng quyết định',
        required_information='Ví dụ có nguồn',affected_decision='Chọn cách tiếp cận',expected_output='Nguồn và giới hạn')
    d=strategy(intent='RESEARCH_SUPPORT',research_support=request)
    r=adapt_decision(d,payload());assert r.status==Feedback.NEED_SUPPORT and r.feedback==request.reason
    assert r.strategy.support[0].justification==r.support_requests[0].reason and not r.requested_boxes
    a=Analysis(goal='Chọn cách tiếp cận',boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==Box.STRATEGY else Need.NOT_NEEDED,
        objective='Chọn cách tiếp cận' if b==Box.STRATEGY else '',reason='Yêu cầu' if b==Box.STRATEGY else '') for b in Box])
    s=State(session_id='offline',query=a.goal,analysis=a,mode='live');e=Engine()
    enforce_strategy(r,s);e.apply_support(s,'strategy',[Box.STRATEGY],r)
    assert next(x for x in s.analysis.boxes if x.box==Box.RESEARCH).necessity==Need.REQUIRED
    assert Box.RESEARCH in next(x for x in s.analysis.boxes if x.box==Box.STRATEGY).dependencies


@pytest.mark.parametrize('intent,status',[('ASK_USER',Feedback.NEED_INFORMATION),('REASSESS',Feedback.NEED_SUPPORT),('PARTIAL',Feedback.PARTIAL)])
def test_explicit_dispositions(intent,status):
    r=adapt_decision(strategy(intent=intent,message='Thông tin nào hỗ trợ quyết định?'),payload())
    assert r.status==status and r.reassessment_required==(intent=='REASSESS')
    assert not r.support_requests


def test_null_selection_sufficient_is_rejected_without_auto_selection():
    d=strategy().model_dump();d['decision']['selected_option_id']=None;d['assessment']['sufficiency']='SUFFICIENT'
    with pytest.raises(ValueError,match='Sufficient strategy'):StrategyDecisionV1.model_validate(d)


def test_low_confidence_never_invents_support_and_duplicate_routing_not_on_wire():
    r=adapt_decision(strategy(),payload());assert not r.support_requests
    schema=strict_schema(StrategyDecisionV1)
    assert not {'status','requested_boxes','support_requests','reassessment_required','text','costs'} & set(schema['properties'])
    with pytest.raises(ValueError):StrategyDecisionV1.model_validate({**strategy().model_dump(),'requested_boxes':['strategy']})


def test_verdict_single_authority_and_unknown_financial_costs_preserved():
    s,p=state_for_review(unknown=True);before=s.model_dump()
    d=RiskDecisionV1(verdict='INSUFFICIENT_INFORMATION',incomplete_action=ActionV1(kind='PARTIAL'),
        handoff='Còn chi phí chưa biết',material_risk=True,missing_information=['Cần báo giá'])
    r=adapt_decision(d,p,state=s,group=[Box.RISK]);assert r.assessment==r.review.verdict
    assert r.review.costs.items[0].amount_vnd is None and r.review.costs.items[0].basis=='UNKNOWN'
    assert r.review.costs.feasibility=='UNKNOWN' and s.model_dump()==before
    enforce_review(Engine(),r,s)


@pytest.mark.parametrize('target',[Box.COST,Box.CONTENT])
def test_invalid_revision_owner_not_guessed(target):
    s,p=state_for_review()
    d=RiskDecisionV1(verdict='REVISION_REQUIRED',handoff='Cần sửa phương án',material_risk=True,
        issues=[ReviewIssue(id='I1',category='FINANCIAL',severity='HIGH',likelihood='UNKNOWN',impact='Cần kiểm tra',
            affected_agent=target,proposal_element='costs',correction='Sửa thành phần chi',blocking=True)],
        revision=RevisionRequest(target=target,issue_ids=['I1'],required_correction='Sửa thành phần chi'))
    with pytest.raises(ValueError,match='own'):adapt_decision(d,p,state=s,group=[Box.RISK])
    assert d.revision.target==target


def test_reviewer_cannot_upgrade_estimate_to_user_stated():
    s,p=state_for_review()
    d=RiskDecisionV1(verdict='INSUFFICIENT_INFORMATION',incomplete_action=ActionV1(kind='PARTIAL'),
        handoff='Cần xác minh',material_risk=True,new_cost_items=[Cost(item='Khoản minh họa',amount_vnd=80,basis='USER_STATED')])
    with pytest.raises(ValueError,match='provenance'):adapt_decision(d,p,state=s)


def test_unauthorized_image_and_forged_evidence_remain_errors():
    with pytest.raises(ValueError,match='Unauthorized'):adapt_decision(creative(draft=CreativeDraft(text='Cà phê',image_prompt='Ảnh cà phê')),payload('content'))
    c=creative(draft=CreativeDraft(text='Cà phê có nguồn',claims=[CreativeClaim(text='Cà phê có nguồn',kind='EXTERNAL',
        evidence_refs=['FAKE'],qualification='Nguồn tham khảo')]))
    r=adapt_decision(c,payload('content'));s,_=state_for_review();s.results={}
    with pytest.raises(ValueError,match='reference'):enforce_creative(r,s,[Box.CONTENT])


def test_unverified_business_pattern_is_replaced_with_placeholder():
    c=creative(draft=CreativeDraft(text='Quán mở cửa 8:00 - 22:00.',claims=[]))
    r=adapt_decision(c,payload('content'));s,_=state_for_review();s.results={}
    enforce_creative(r,s,[Box.CONTENT])
    assert r.status==Feedback.PARTIAL
    assert '8:00' not in r.text and '[CẦN XÁC MINH: giờ hoạt động]' in r.text
    assert not s.analysis.information


@pytest.mark.parametrize('architecture',['static','agentic'])
def test_sys02_required_caption_and_conditional_synthesis(tmp_path,monkeypatch,architecture):
    result,p,c,stub=execute(tmp_path,monkeypatch,architecture=architecture,dependency=True)
    assert result['answer']['outcome']=='COMPLETE' and 'cà phê' in result['answer']['text'].lower()
    assert stub.roles==['Analysis','strategy','creative','AgentResult']
    assert 'findings' in json.loads(stub.requests[-1]['messages'][1]['content'])
    assert all(r.get('canonical_mapped_output') for r in p.call_records if r.get('adapter_version'))


def test_sys09_full_revision_rereview_fits_six_including_one_repair(tmp_path,monkeypatch):
    result,p,c,stub=execute(tmp_path,monkeypatch,'SYS09',b=budget(max_requests=6,max_logical_calls=5,max_repairs=1),inject_repair=True)
    assert result['answer']['outcome']=='COMPLETE'
    assert stub.roles==['Analysis','strategy','strategy','risk_cost','strategy','risk_cost']
    assert sum(r['repair'] for r in c.ledger.rows(c.exp))==1
    assert any(e['kind']=='REVISION' for e in result['events'])
    assert result['answer']['costs'][0]['amount_vnd']==4000000
    assert not any(e['kind']=='SYNTHESIS_FALLBACK' for e in result['events'])


def test_static_keeps_disabled_revision_and_single_has_no_delegation(tmp_path,monkeypatch):
    result,_,_,stub=execute(tmp_path,monkeypatch,'SYS09',architecture='static')
    assert result['answer']['outcome']=='PARTIAL' and not any(e['kind']=='REVISION' for e in result['events'])
    folder=tmp_path/'single';folder.mkdir()
    result,_,_,stub=execute(folder,monkeypatch,'SYS09',architecture='single')
    assert stub.roles==['SingleDecision'] and result['answer']['outcome']=='COMPLETE'


def test_budget_exhaustion_blocks_dependencies_and_preserves_partial(tmp_path,monkeypatch):
    result,_,c,stub=execute(tmp_path,monkeypatch,b=budget(max_requests=2),dependency=True)
    assert result['answer']['outcome']=='PARTIAL' and len(stub.requests)==2
    assert any(e['kind']=='AGENT_FAILED' for e in result['events'])


def test_repair_uses_actual_wire_and_no_legacy_fields(tmp_path,monkeypatch):
    result,p,c,stub=execute(tmp_path,monkeypatch,dependency=True,inject_repair=True)
    repair=next(r for r in stub.requests if len(r['messages'])==3)
    assert repair['response_format']['json_schema']['name']=='StrategyDecisionV1'
    text=repair['messages'][-1]['content']
    assert 'material_risk' in text and 'requested_boxes' not in text and 'review' not in text
    assert sum(r['repair'] for r in c.ledger.rows(c.exp))==1
    assert result['answer']['outcome']=='COMPLETE'


def test_identity_and_exclusive_prompt_conditions():
    s=settings();legacy=RunSettings(suite='system',provider='groq',model=s.model)
    assert legacy.interface_version=='legacy' and interface_identity(s)['adapter_version']==ADAPTER_VERSION
    with pytest.raises(ValueError):settings(strategy_prompt='contract-v2')
    assert digest(interface_identity(s))!=digest(interface_identity(legacy))
    assert s.resolved_schema_modes['RiskDecisionV1']=='best-effort'


@pytest.mark.parametrize('role',['strategy','risk_cost','creative'])
def test_isolated_production_boundary(tmp_path,monkeypatch,role):
    _,cases=load(role);case=next(c for c in cases if c.split=='dev')
    s=RunSettings(suite=role,provider='groq',model='openai/gpt-oss-120b',interface_version='role-decision-v1',
        groq_compatibility='shared-best-effort')
    # Authored system fixture supplies semantic software output for the isolated runtime.
    stub=SyntheticTransport(dev('SYS09' if role=='risk_cost' else 'SYS02'))
    monkeypatch.setattr('marketing_team.providers.post',stub);c,_=controller(tmp_path)
    p=ExperimentProvider(s,c)
    result=execute_specialist(case,p,budget())
    assert result['result'][{'strategy':'strategy','risk_cost':'review','creative':'creative'}[role]] is not None
    assert p.call_records[0]['schema']==ROLE_SCHEMAS[role].__name__


def two_revision_transform():
    from evaluation.live.role_decision_offline import second_revision_fixture
    return second_revision_fixture


@pytest.mark.parametrize('cap,outcome,count',[(6,'PARTIAL',6),(8,'COMPLETE',8)])
def test_two_legitimate_revisions_need_eight_with_repair(tmp_path,monkeypatch,cap,outcome,count):
    result,p,c,stub=execute(tmp_path,monkeypatch,'SYS09',
        b=budget(max_requests=cap,max_logical_calls=7,max_repairs=1),
        inject_repair=True,transform=two_revision_transform())
    assert result['answer']['outcome']==outcome and len(stub.requests)==count
    assert sum(e['kind']=='REVISION' for e in result['events'])==2
    assert sum(r['repair'] for r in c.ledger.rows(c.exp))==1


def test_ask_user_is_preserved_as_waiting_not_completed(tmp_path,monkeypatch):
    def transform(role,user,d):
        return strategy(intent='ASK_USER',message='Bạn muốn hướng tới nhóm khách nào?') if role=='strategy' else d
    result,p,c,stub=execute(tmp_path,monkeypatch,dependency=True,transform=transform)
    assert result['answer']['outcome']=='WAITING' and 'nhóm khách' in result['answer']['text']
    assert not any(e['kind']=='REVISION' for e in result['events'])


def test_actual_semantic_reassessment_uses_unchanged_analysis_contract(monkeypatch):
    a=Analysis(goal='Chọn cách tiếp cận',boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==Box.STRATEGY else Need.NOT_NEEDED,
        objective='Chọn cách tiếp cận' if b==Box.STRATEGY else '',reason='Yêu cầu' if b==Box.STRATEGY else '') for b in Box])
    s=State(session_id='offline',query=a.goal,analysis=a,mode='live')
    reassessed=a.model_copy(deep=True)
    row=next(r for r in reassessed.boxes if r.box==Box.RESEARCH)
    row.necessity=Need.REQUIRED;row.objective='Tìm ví dụ có nguồn';row.reason='Cần nguồn cho lựa chọn'
    e=Engine();seen=[]
    def structured(instructions,payload,schema):
        seen.append((schema,payload));return reassessed
    monkeypatch.setattr(e,'structured',structured)
    result=adapt_decision(strategy(intent='REASSESS',message='Đánh giá lại nhu cầu bằng chứng'),payload())
    e.apply_support(s,'strategy',[Box.STRATEGY],result)
    assert seen[0][0] is Analysis and s.counters['reassess']==1
    assert next(r for r in s.analysis.boxes if r.box==Box.RESEARCH).necessity==Need.REQUIRED


def test_refinement_preserves_binding_context_and_bounded_calls(tmp_path,monkeypatch):
    attempts=0
    def transform(role,user,d):
        nonlocal attempts
        if role=='creative':
            attempts+=1
            d.assessment.refinement_justified=attempts==1
            d.assessment.refinement_reason='Làm rõ cấu trúc bản nháp' if attempts==1 else ''
        return d
    result,p,c,stub=execute(tmp_path,monkeypatch,dependency=True,transform=transform)
    creative_requests=[json.loads(r['messages'][1]['content']) for r,role in zip(stub.requests,stub.roles) if role=='creative']
    assert len(creative_requests)==2 and result['answer']['outcome']=='COMPLETE'
    first,last=creative_requests
    for field in ('strategy_id','review_id','information','constraints','prior_results'):
        assert first[field]==last[field]
    assert last['previous_result']['creative']['draft']['text']==first.get('previous_result',{}).get('text',last['previous_result']['text'])


def test_contextual_failure_observed_with_bounded_repair(tmp_path,monkeypatch):
    def transform(role,user,d):
        if role=='creative':
            d.draft.text='Cà phê có nguồn'
            d.draft.claims=[CreativeClaim(text=d.draft.text,kind='EXTERNAL',evidence_refs=['MISSING'],qualification='Chưa xác minh')]
        return d
    result,p,c,stub=execute(tmp_path,monkeypatch,dependency=True,transform=transform)
    assert result['answer']['outcome']=='PARTIAL'
    assert len(stub.requests)==4
    assert any(e['kind']=='AGENT_FAILED' for e in result['events'])

    for record in p.call_records[-2:]:
        assert record['outcome']=='invalid_output'
        assert record['validation']['category']=='contextual_validation'
        assert record['contextual_validation']['outcome']=='invalid'

    rows=c.ledger.rows(c.exp)
    assert len(rows)==4
    assert sum(r['repair'] for r in rows)==1
    assert [r['repair'] for r in rows]==[0,0,0,1]
    assert all(r['status']=='invalid_output' for r in rows[-2:])
    assert all(r['category']=='contextual_validation' for r in rows[-2:])



def test_exact_historical_strategy_failures_stay_failures():
    path=ROOT/'artifacts/live-system-sys02-02/units/f8aaff27cd3f97b8bf7c37c8.attempt-0001.json'
    history=json.loads(path.read_text())
    responses=[json.loads(r['content']) for r in history['raw_public_outputs']]
    bad=[r for r in responses if r.get('strategy')]
    assert bad[0]['requested_boxes']==['strategy']
    for item in bad:
        with pytest.raises(ValueError):AgentResult.model_validate(item,context={'llm':True})
    # Explicit semantic projection from initial response, NOT a model output or history rewrite.
    s=bad[0]['strategy']
    projected=StrategyDecisionV1(intent='DELIVER',handoff=bad[0]['text'],material_risk=bad[0]['material_risk'],
        risks=bad[0]['risks'],**{k:v for k,v in s.items() if k!='support'})
    assert adapt_decision(projected,payload()).strategy.decision.selected_option_id=='warm_community'
    repaired=bad[1]['strategy']
    with pytest.raises(ValueError):StrategyDecisionV1(intent='DELIVER',handoff='Synthetic negative projection',
        material_risk=False,**{k:v for k,v in repaired.items() if k!='support'})
    assert json.loads(path.read_text())==history


def test_trace_journal_and_resume_identity_are_pinned(tmp_path,monkeypatch):
    from test_live_infrastructure import Clock
    from evaluation.live.security import sanitize
    case=dev('SYS02');s=settings();b=budget();clock=Clock();stub=SyntheticTransport(case,dependency=True)
    monkeypatch.setattr('marketing_team.providers.post',stub)
    path,_=load('system');out=tmp_path/'run'
    result=run([case],s,b,path,out,tmp_path/'journal.sqlite3',opt_in=True,
        approval_sha=digest(b.model_dump(mode='json')),authorization_id='offline-fixture-only',
        clock=clock.read,sleep=clock.sleep)
    assert result['completed_units']==1
    unit=json.loads(next((out/'units').glob('*.json')).read_text())
    assert len(unit['decision_traces'])==2
    assert all(r['raw_decision'] and r['canonical_mapped_output'] and len(r['prompt_sha256'])==64 for r in unit['decision_traces'])
    identity=json.loads((out/'experiment.json').read_text())['identity']
    assert identity['interface_version']==INTERFACE_VERSION
    assert sanitize(interface_identity(s))==interface_identity(s)
    changed=s.model_copy(update={'interface_version':'legacy'})
    with pytest.raises(ValueError,match='identity mismatch'):
        run([case],changed,b,path,out,tmp_path/'journal.sqlite3',opt_in=True,
            approval_sha=digest(b.model_dump(mode='json')),authorization_id='offline-fixture-only',resume=True)


@pytest.mark.parametrize('case_id',['SYS02','SYS09'])
def test_exact_proposed_budget_enforces_reservations_and_funds_fixture(tmp_path,monkeypatch,case_id):
    from evaluation.live.models import ExperimentBudget
    b=ExperimentBudget.model_validate_json((ROOT/f'evaluation/live/proposed-role-decision-v1-{case_id.lower()}-budget.json').read_text())
    result,p,c,stub=execute(tmp_path,monkeypatch,case_id,b=b,dependency=case_id=='SYS02',inject_repair=True,
        transform=two_revision_transform() if case_id=='SYS09' else None)
    assert result['answer']['outcome']=='COMPLETE'
    rows=c.ledger.rows(c.exp)
    assert sum(r['charge_tokens'] for r in rows)==len(rows)*24000<=b.max_total_tokens
    assert all(len(json.dumps(r,ensure_ascii=False).encode())+512<=b.max_input_tokens_per_request for r in stub.requests)
    assert b.requests_per_day==30 and b.min_interval_seconds==65
    assert b.max_search_requests==b.max_image_requests==0
