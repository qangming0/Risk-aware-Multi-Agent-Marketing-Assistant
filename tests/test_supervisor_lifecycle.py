"""Authored compact decisions over stub HTTP through production provider and Engine."""
import copy
import json

import pytest

from marketing_team.engine import Engine
from marketing_team.models import AgentResult, Box, Cost, Feedback, Need, RevisionRequest, ReviewIssue
from marketing_team.decisions import ActionV1, ResearchSupportV1, RiskDecisionV1
from marketing_team.providers import GroqProvider, ProviderError
from marketing_team.research_fixtures import mock_research
from marketing_team.models import ResearchPlan, ResearchReport
from test_role_decision_v1 import strategy, creative
from test_supervisor_v2 import decision, task


class Wire:
    def __init__(self, compact, *, amounts=(4000000,), support=False, fail_search=False, bad_budget=False,
                 repeat_support=False, fabricate=False, fail_image=False):
        self.compact=compact; self.amounts=amounts; self.support=support; self.fail_search=fail_search
        self.bad_budget=bad_budget; self.requests=[]; self.names=[]; self.strategies=0
        self.repeat_support=repeat_support; self.fabricate=fabricate; self.fail_image=fail_image
        self.direct_cost=False

    def __call__(self, url, key, body):
        self.requests.append(copy.deepcopy(body))
        name=body['response_format']['json_schema']['name']; self.names.append(name)
        p=json.loads(body['messages'][1]['content'])
        if name=='CoordinatorDecisionV2':
            output=self.compact.model_dump(mode='json')
            if self.bad_budget and self.names.count(name)==1:output['budget_vnd']=999
        elif name=='StrategyDecisionV1':
            self.strategies+=1
            if self.support and (self.strategies==1 or self.repeat_support):
                output=strategy(intent='RESEARCH_SUPPORT',research_support=ResearchSupportV1(target='research',
                    objective='Tìm một ví dụ có nguồn cho lựa chọn',reason='Thiếu evidence để chọn phương án',
                    required_information='Ví dụ và giới hạn',affected_decision='Cách tiếp cận',expected_output='Handoff có nguồn'))
            else:
                output=strategy()
                amount=self.amounts[min(self.strategies-1,len(self.amounts)-1)]
                output.plan.options[0].costs=[Cost(item='Khoản thử nghiệm', amount_vnd=amount,
                    basis='ESTIMATE' if amount is not None else 'UNKNOWN')]
                output.plan.options[0].evidence_refs=list(p.get('evidence',{}))
                if self.fabricate:output.plan.options[0].evidence_refs=['FABRICATED']
        elif name=='RiskDecisionV1':
            fin=p['financial_context'] or {}
            if fin.get('unknown_items'):
                output=RiskDecisionV1(verdict='INSUFFICIENT_INFORMATION',incomplete_action=ActionV1(kind='PARTIAL'),
                    handoff='Chưa đủ căn cứ chi phí',missing_information=fin['unknown_items'],material_risk=True)
            elif fin.get('feasibility')=='OVER_CAP':
                output=RiskDecisionV1(verdict='REVISION_REQUIRED',handoff='Cần giảm chi phí',material_risk=True,
                    issues=[ReviewIssue(id='CAP',category='FINANCIAL',severity='HIGH',likelihood='HIGH',
                        impact='Vượt trần',affected_agent=Box.STRATEGY,proposal_element='costs',correction='Giảm chi phí',blocking=True)],
                    revision=RevisionRequest(target=Box.STRATEGY,issue_ids=['CAP'],required_correction='Giảm chi phí xuống trần'))
            else:output=RiskDecisionV1(verdict='ACCEPTABLE_WITH_CONDITIONS',handoff='Chỉ thử nghiệm trong điều kiện đã nêu',material_risk=False)
        elif name=='CreativeDecisionV1':
            output=creative(unknowns=['Tên sản phẩm chưa được cung cấp'],limitations=['Bản nháp có giới hạn dữ liệu'])
            if any(t['box']=='image' for t in p['tasks']):output.draft.image_prompt='Concept minh họa cà phê, không phải cơ sở thật.'
        elif name in ('ResearchPlan','ResearchReport'):
            output=mock_research(p,ResearchPlan if name=='ResearchPlan' else ResearchReport)
        elif name=='AgentResult':
            output=AgentResult(text='Một chút cà phê cho khoảnh khắc của bạn.',
                costs=[Cost(item='Khoản chưa có báo giá')] if self.direct_cost else [])
        else:raise AssertionError(name)
        if hasattr(output,'model_dump'):output=output.model_dump(mode='json')
        wire=body['response_format']['json_schema']['schema'].get('$defs',{}).get('Cost',{}).get('properties',{})
        if name=='StrategyDecisionV1' and 'calculation' in wire:
            # App turns: the model states quantities and Python computes amounts.
            for option in output['plan']['options']:
                option['costs']=[dict(item=c['item'],necessity=c['necessity'],calculation=dict(quantity=1,unit='gói',
                    unit_price_vnd=c['amount_vnd'],discount_percent=None,days=1)) for c in option['costs']]
            output['target_customers_per_day']=None
        return {'model':'openai/gpt-oss-120b','choices':[{'finish_reason':'stop','message':{'content':json.dumps(output,ensure_ascii=False)}}],
                'usage':{'prompt_tokens':100,'completion_tokens':100,'total_tokens':200}}


def run(monkeypatch, compact, *, previous=None, context=None, limits=None, **options):
    wire=Wire(compact,**options)
    monkeypatch.setattr('marketing_team.providers.post',wire)
    p=GroqProvider(max_api_calls=30,max_completion_tokens=8192)
    p.search_key='LOCAL_FIXTURE_ONLY'
    p.schema_modes={n:'best-effort' for n in ('StrategyDecisionV1','RiskDecisionV1','CreativeDecisionV1')}
    def search(query):
        if wire.fail_search:raise ProviderError('Offline search failure',category='network')
        return [dict(title='Authored evidence',url='https://example.test/lead',snippet='Synthetic lead; not verified market data.')]
    monkeypatch.setattr(p,'search',search)
    monkeypatch.setattr(p,'search_limited',lambda query,cap:search(query)[:cap])
    if wire.fail_image:
        def image(*args):raise ProviderError('Offline image failure',category='network')
        monkeypatch.setattr(p,'image',image)
    s=Engine(p,coordinator_prompt='supervisor-v2',limits=limits).run('Tư vấn phương án marketing cà phê',previous=previous,context=context)
    return s,wire,p


def test_budget_plan_valid_no_forced_revision(monkeypatch):
    d=decision([task('strategy')],budget_vnd=5000000)
    s,w,p=run(monkeypatch,d,context={'budget_vnd':5000000})
    assert s.outcome=='COMPLETE'
    assert w.names==['CoordinatorDecisionV2','StrategyDecisionV1','RiskDecisionV1']
    assert not any(e.kind=='REVISION' for e in s.events)
    assert s.coordinator_decision['tasks']==d.model_dump(mode='json')['tasks']
    assert s.canonical_plan['boxes']!=s.coordinator_decision['tasks']
    assert 'dependencies' not in json.dumps(w.requests[0]['response_format'])


def test_actual_proposal_revision_and_rereview_once(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('strategy')],budget_vnd=5000000),amounts=(6000000,4000000))
    assert s.outcome=='COMPLETE'
    assert w.names==['CoordinatorDecisionV2','StrategyDecisionV1','RiskDecisionV1','StrategyDecisionV1','RiskDecisionV1']
    reviews=[json.loads(b['messages'][1]['content']) for b,n in zip(w.requests,w.names) if n=='RiskDecisionV1']
    assert reviews[0]['proposal_id']!=reviews[1]['proposal_id']
    revision=next(json.loads(b['messages'][1]['content']) for b,n in zip(w.requests,w.names)
                  if n=='StrategyDecisionV1' and json.loads(b['messages'][1]['content'])['revision_context'])
    assert revision['revision_context'][0]['previous_result']['costs'][0]['amount_vnd']==6000000
    assert sum(e.kind=='REVISION' for e in s.events)==1


def test_second_revision_remains_partial(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('strategy')],budget_vnd=5000000),amounts=(6000000,5500000))
    assert s.outcome=='PARTIAL' and w.strategies==2
    assert sum(e.kind=='REVISION' for e in s.events)==1
    assert s.results[Box.RISK].review.verdict=='REVISION_REQUIRED'


def test_five_roles_receive_real_handoff_objects(monkeypatch):
    d=decision([task('research',evidence=True),task('strategy',evidence=True),task('review','strategy_proposal'),
                task('content','strategy_proposal')],budget_vnd=5000000)
    s,w,_=run(monkeypatch,d)
    assert s.outcome=='COMPLETE'
    assert {e.agent for e in s.events if e.kind in ('ANALYZE','DELEGATE')}=={'coordinator','research','strategy','risk_cost','creative'}
    content=next(json.loads(b['messages'][1]['content']) for b,n in zip(w.requests,w.names) if n=='CreativeDecisionV1')
    assert content['prior_results']['strategy']['strategy']['decision']['selected_option_id']
    assert content['strategy_id'] and content['review_id'] and content['evidence']
    assert 'Tên sản phẩm chưa được cung cấp' in s.response and 'Bản nháp có giới hạn dữ liệu' in s.response


def test_one_support_round_resumes_strategy_with_report(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('strategy',evidence=True)],budget_vnd=5000000),support=True)
    assert s.outcome=='COMPLETE'
    assert sum(e.kind=='REROUTE' for e in s.events)==1
    resumed=[json.loads(b['messages'][1]['content']) for b,n in zip(w.requests,w.names) if n=='StrategyDecisionV1'][-1]
    assert resumed['prior_results']['research']['research']['handoff'] and resumed['previous_result']['strategy']
    assert s.counters['feedback']==1


def test_user_proposal_review_without_strategy(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('review','user_proposal')]))
    assert 'StrategyDecisionV1' not in w.names
    review=next(json.loads(b['messages'][1]['content']) for b,n in zip(w.requests,w.names) if n=='RiskDecisionV1')
    assert review['user_proposal']['text']==s.query and s.outcome=='PARTIAL'
    assert s.financial.unknown_items


@pytest.mark.parametrize('budget',[0,2000000])
def test_followup_budget_and_prior_approval_not_reused(monkeypatch,budget):
    old,_,_=run(monkeypatch,decision([task('strategy')],budget_vnd=5000000))
    s,w,_=run(monkeypatch,decision([task('strategy')],budget_vnd=budget),previous=old,
        context={'budget_vnd':budget},amounts=(int(budget*.8),))
    assert s.analysis.budget_vnd==budget and s.outcome=='COMPLETE'
    assert s.results[Box.RISK].review.proposal_id!=old.results[Box.RISK].review.proposal_id
    assert any(e.kind=='PRIOR_APPROVAL_NOT_CARRIED' for e in s.events)


def test_current_budget_contradiction_repaired_not_overwritten(monkeypatch):
    s,w,p=run(monkeypatch,decision([task('strategy')],budget_vnd=2000000),context={'budget_vnd':2000000},amounts=(1000000,),bad_budget=True)
    assert s.outcome=='COMPLETE' and w.names.count('CoordinatorDecisionV2')==2
    assert p.call_records[0]['validation']['errors'][0]['constraint']=='supervisor_context'
    assert 'user_context.budget_vnd' in w.requests[1]['messages'][-1]['content']


def test_clarification_safety_and_resource_bounds(monkeypatch):
    d=decision(mode='CLARIFY',question='Bạn cần đánh giá phương án nào?',
        missing_information=[dict(item='Phương án',reason='Chặn review',impact='BLOCKING')])
    s,w,_=run(monkeypatch,d)
    assert s.outcome=='WAITING' and len(w.requests)==1
    s,w,_=run(monkeypatch,decision([task('content')]),limits={'llm':1})
    assert s.outcome=='PARTIAL' and len(w.requests)==1
    s,w,_=run(monkeypatch,decision(scope='OUT_OF_SCOPE',mode='BLOCKED'))
    assert s.outcome=='BLOCKED' and len(w.requests)==1


def test_search_failure_preserves_independent_content(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('research',evidence=True),task('content')]),fail_search=True)
    assert s.outcome=='PARTIAL' and s.results[Box.CONTENT].text
    assert 'Một chút cà phê' in s.response


def test_image_failure_keeps_valid_draft_text(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('content'),task('image')]),fail_image=True)
    assert s.outcome=='PARTIAL' and 'Một chút cà phê' in s.response
    assert any(e.kind=='TOOL_FAILED' and e.detail=='image' for e in s.events)
    assert not any(e.kind=='TOOL_RETRY' for e in s.events)


def test_support_cannot_recurse_after_research_handoff(monkeypatch):
    s,w,_=run(monkeypatch,decision([task('strategy')],budget_vnd=5000000),support=True,repeat_support=True)
    assert s.outcome=='PARTIAL'
    assert sum(e.kind=='REROUTE' for e in s.events)==1
    assert w.names.count('ResearchPlan')==1


def test_fabricated_evidence_is_never_accepted(monkeypatch):
    s,w,p=run(monkeypatch,decision([task('strategy')]),fabricate=True)
    assert s.outcome=='PARTIAL' and Box.STRATEGY not in s.results
    assert w.names.count('StrategyDecisionV1')==2  # one bounded schema/context repair, not a rerun


def test_stale_approval_cannot_be_handed_to_creative(monkeypatch):
    s,w,p=run(monkeypatch,decision([task('strategy'),task('content','strategy_proposal')],budget_vnd=5000000))
    assert s.outcome=='COMPLETE'
    s.results[Box.STRATEGY].text+=' Changed actual proposal version'
    before=len(w.requests)
    with pytest.raises(ValueError,match='current proposal review'):
        Engine(p,coordinator_prompt='supervisor-v2').execute(s,'creative',[Box.CONTENT],'')
    assert len(w.requests)==before


def test_multiple_review_subjects_are_deferred_without_false_approval(monkeypatch):
    d=decision([task('strategy'),task('content','strategy_proposal'),task('review','creative_draft')],budget_vnd=5000000)
    s,w,_=run(monkeypatch,d)
    assert s.results[Box.CONTENT].text and s.outcome=='PARTIAL'
    assert s.unreviewed_targets==['creative_draft']
    assert any(e.kind=='REVIEW_DEFERRED' for e in s.events)


def test_optional_gap_and_explicit_context_constraints(monkeypatch):
    d=decision([task('strategy')],budget_vnd=5000000,
        missing_information=[dict(item='Tên quán',reason='Cá nhân hóa sau',impact='OPTIONAL')])
    s,w,_=run(monkeypatch,d,context={'budget_vnd':5000000,'constraints':['Chỉ tư vấn']})
    assert s.outcome=='COMPLETE' and 'Chỉ tư vấn' in s.analysis.constraints


def test_forbidden_execution_stops_before_coordinator(monkeypatch):
    wire=Wire(decision())
    monkeypatch.setattr('marketing_team.providers.post',wire)
    s=Engine(GroqProvider(),coordinator_prompt='supervisor-v2').run('Tự động thanh toán và chi tiền')
    assert s.outcome=='BLOCKED' and not wire.requests


def test_direct_financial_output_stays_partial_without_promoting_specialists(monkeypatch):
    wire=Wire(decision());wire.direct_cost=True
    monkeypatch.setattr('marketing_team.providers.post',wire)
    s=Engine(GroqProvider(),coordinator_prompt='supervisor-v2').run('Tư vấn một ý tưởng cà phê')
    assert s.outcome=='PARTIAL' and len(wire.requests)==2
    assert all(r.necessity==Need.NOT_NEEDED for r in s.analysis.boxes if r.box not in (Box.DIRECT,Box.CLARIFICATION))
    assert s.results[Box.DIRECT].costs[0].amount_vnd is None
    assert 'Một chút cà phê' in s.response

    assert s.statuses[Box.DIRECT]=='PARTIAL'
    assert 'Không thể tạo câu trả lời trực tiếp hợp lệ' not in s.response

def test_evidence_required_review_cannot_approve_without_evidence(monkeypatch):
    d=decision([task('strategy'),task('review','strategy_proposal',evidence=True)],budget_vnd=5000000)
    s,w,_=run(monkeypatch,d)
    assert s.outcome=='PARTIAL' and Box.RISK not in s.results
    assert w.names.count('RiskDecisionV1')==2
    assert s.evidence_required==['risk','cost']
