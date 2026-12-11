from copy import deepcopy
from marketing_team.models import *
from marketing_team.providers import MockProvider, ProviderError
from marketing_team.strategy import mock_strategy


def scenario_state(case):
    box={'strategy':Box.STRATEGY,'risk_cost':Box.RISK,'creative':Box.CONTENT}[case['agent']]
    a=Analysis(goal=case['input'],budget_vnd=case.get('budget_vnd'),constraints=case.get('constraints',[]),
        boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==box else Need.NOT_NEEDED,
                           objective=case['input'] if b==box else '',reason='Isolated authored scenario' if b==box else '') for b in Box])
    state=State(session_id='isolated',query=case['input'],mode='live',analysis=a)
    if case.get('image'):
        row=next(r for r in a.boxes if r.box==Box.IMAGE)
        row.necessity=Need.REQUIRED;row.objective='Tạo concept hình ảnh';row.reason='Người dùng yêu cầu'
    state.evidence=case.get('evidence',{})
    if case['agent']=='risk_cost':
        kind=case['fixture']
        costs=[Cost(item='Chi phí',amount_vnd=200 if kind=='budget' else 40,basis='ESTIMATE')]
        if kind=='unknown':costs=[Cost(item='Chưa có báo giá')]
        if kind=='conflict':
            costs=[Cost(item='Chi phí',amount_vnd=40,basis='ESTIMATE')]
            state.results[Box.CONTENT]=AgentResult(text='Khoản chi độc lập',costs=[Cost(item='Chi phí',amount_vnd=50,basis='ESTIMATE')])
        state.results[Box.STRATEGY]=AgentResult(text='Phương án fixture',costs=costs)
        if kind=='successful_revision':
            state.revision_context[Box.STRATEGY]=[{'review':{'issues':[{'id':'BUDGET'}]}}]
    return state,box


class AgentFixtureProvider(MockProvider):
    mode='live'
    name='offline-specialist-script'

    def __init__(self,case,state):
        self.kind=case['fixture'];self.agent=case['agent'];self.state=state
        self.calls=[]

    def structured(self,instructions,payload,schema):
        self.calls.append((instructions,deepcopy(payload),schema))
        if self.kind=='provider_failure':raise ProviderError('Synthetic offline failure',category='network')
        if self.kind=='invalid':return {'status':'COMPLETED','text':'Deliberately incomplete wire output'}
        if self.agent=='strategy':return self.strategy(payload)
        if self.agent=='risk_cost':return self.review(payload)
        return self.creative(payload)

    def strategy(self,payload):
        kind=self.kind
        result=AgentResult(text='DEMO: đề xuất có điều kiện',assumptions=['Chưa xác minh hiệu quả thực tế'])
        if kind in ('missing_evidence','targeted_support'):
            result=AgentResult(status=Feedback.NEED_SUPPORT,feedback='Cần nguồn cho quyết định cụ thể',requested_boxes=[Box.RESEARCH])
        result=mock_strategy(result,self.state,payload.get('feedback',''))
        r=result.strategy
        if kind=='conflict':
            result.status=Feedback.NEED_INFORMATION;result.feedback='Nguồn nào áp dụng cho khu vực và thời điểm hiện tại?'
            r.assessment.sufficiency='BLOCKING';r.plan.unknowns=['Nguồn mâu thuẫn']
        if r.plan.options:
            o=r.plan.options[0]
            if kind in ('budget','unknown','infeasible'):
                o.costs=[Cost(item='Chi phí thử nghiệm',amount_vnd=None if kind=='unknown' else 40 if kind=='budget' else 200,
                              basis='UNKNOWN' if kind=='unknown' else 'ESTIMATE')]
                result.costs=o.costs
                if kind=='infeasible':o.feasibility='FEASIBLE'
            if kind=='options':
                alternate=o.model_copy(update={'id':'O2','approach':'Phương án khác theo giới hạn fixture'},deep=True)
                r.plan.options.append(alternate);r.decision.selected_option_id='O2'
            if kind=='unavailable_ref':o.evidence_refs=['NO_SUCH_SOURCE'];result.evidence_refs=['NO_SUCH_SOURCE']
            if kind=='evidence':o.evidence_refs=['E1'];result.evidence_refs=['E1']
        if kind in ('refinement','exhaustion'):
            r.assessment.refinement_justified=not bool(payload.get('refinement_round')) or kind=='exhaustion'
            r.assessment.refinement_reason='Cần giải quyết mâu thuẫn trong lựa chọn fixture'
        if kind=='revision':r.revision_reason=payload.get('feedback','')
        return result

    def review(self,payload):
        from marketing_team.engine import Engine
        from marketing_team.review import mock_review
        result=AgentResult(text='DEMO: review có điều kiện',assessment='ACCEPTABLE_WITH_CONDITIONS')
        kind=self.kind
        if kind in ('budget','unsupported','infeasible','material','failed_revision'):
            result=AgentResult(status=Feedback.NEED_REVISION,assessment='REVISION_REQUIRED',revision_target=Box.STRATEGY,
                feedback='Sửa khoản chi hoặc claim cụ thể trước khi duyệt',risks=[Risk(level='HIGH',issue='Vấn đề trọng yếu fixture')])
        result=mock_review(Engine(),result,self.state)
        if kind in ('unsupported','infeasible','material','failed_revision'):
            result.review.issues[0].category='EVIDENCE' if kind=='unsupported' else 'OPERATIONAL'
        if kind=='unsupported':result.review.unsupported_claims=['Cam kết doanh thu chưa có bằng chứng']
        if kind=='missing_assumptions':
            result.review.missing_information=['Thiếu giả định về nhân sự']
        if kind=='bad_total':result.review.costs.known_total_vnd+=1
        if kind=='stale':result.review.proposal_id='stale-proposal'
        if kind=='successful_revision':result.review.addressed_issue_ids=['BUDGET']
        if kind=='unnecessary_revision':
            issue=ReviewIssue(id='STYLE',category='BRAND',severity='LOW',likelihood='UNKNOWN',impact='Khác phong cách',
                 affected_agent=Box.STRATEGY,proposal_element='wording',correction='Đổi một từ',blocking=False)
            result.review.issues=[issue];result.review.verdict='REVISION_REQUIRED'
            result.review.revision=RevisionRequest(target=Box.STRATEGY,issue_ids=['STYLE'],required_correction='Chỉ sửa cách viết')
            result.status=Feedback.NEED_REVISION;result.assessment='REVISION_REQUIRED';result.revision_target=Box.STRATEGY
            result.feedback='Sửa phong cách fixture'
        return result

    def creative(self,payload):
        from marketing_team.creative import mock_creative
        result=AgentResult(text='DEMO: một khoảnh khắc cà phê dành cho bạn.')
        if self.kind in ('image','image_failure'):result.image_prompt='Coffee cup, no text; mock placeholder only'
        result=mock_creative(result,self.state,payload.get('feedback',''))
        r=result.creative
        if self.kind=='unsupported':
            result.text='DEMO: doanh thu tăng 80% chưa được xác minh';r.draft.text=result.text
            r.assessment.unsupported_claims=['80% không có bằng chứng']
        if self.kind=='missing_details':
            result.text='Ghé [TÊN QUÁN] để thưởng thức cà phê.';r.draft.text=result.text
            r.draft.placeholders=['[TÊN QUÁN]']
        if self.kind=='user_fact_invalid':
            result.text='Giá 99.000 đồng';r.draft.text=result.text
            r.draft.claims=[CreativeClaim(text=result.text,kind='USER_FACT',fact_name='Giá bán',qualification='Claim fixture không hợp lệ')]
        if self.kind=='reference_invalid':
            r.draft.claims=[CreativeClaim(text=result.text,kind='EXTERNAL',evidence_refs=['MISSING'],qualification='Claim fixture không hợp lệ')]
        if self.kind=='misaligned':r.assessment.aligned=False;r.assessment.issues=['Không khớp quyết định upstream']
        if self.kind=='stale':r.plan.strategy_id='stale-strategy'
        if self.kind=='refinement':
            first=not payload.get('refinement_round')
            r.assessment.refinement_justified=first;r.assessment.refinement_reason='Bỏ thông tin không được cung cấp'
            if first:r.assessment.unsupported_claims=['Chi tiết chưa có nguồn']
            else:r.revision_reason='Đã bỏ chi tiết thiếu nguồn'
        if self.kind=='partial':result.status=Feedback.PARTIAL;r.limitations.append('Cần xác minh trước khi dùng')
        return result

    def image(self,prompt,folder):
        if self.kind=='image_failure':raise ProviderError('Mock image capability unavailable',category='unsupported_capability')
        return super().image(prompt,folder)
