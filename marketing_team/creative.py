"""Creative handoff integrity and declared-claim checks, not semantic entailment detection."""
from .models import *
from .review import proposal_identity


def upstream_ids(state):
    strategy=state.results.get(Box.STRATEGY)
    review=state.results.get(Box.RISK) or state.results.get(Box.COST)
    return (proposal_identity(strategy) if strategy else None,
            proposal_identity(review) if review else None)


def mock_creative(result,state,feedback):
    strategy_id,review_id=upstream_ids(state)
    result.creative=CreativeReport(plan=CreativePlan(objective=state.analysis.goal,audience='Chưa cung cấp đối tượng cụ thể',
         communication_objective='Tạo bản nháp theo yêu cầu',tone='Thân thiện, không cam kết hiệu quả',format='Caption hoặc concept theo task',
         constraints=state.analysis.constraints,strategy_id=strategy_id,review_id=review_id,
         prohibited_claims=['Không bịa giá, ưu đãi, địa chỉ, giờ mở cửa, đánh giá khách hàng hoặc tăng trưởng']),
         draft=CreativeDraft(text=result.text,image_prompt=result.image_prompt),
         assessment=CreativeAssessment(aligned=True,refinement_justified=False,termination_reason='Draft fixture returned'),
         unknowns=['Thông tin kinh doanh chưa cung cấp'],limitations=['MOCK: không đo chất lượng sáng tạo'],revision_reason=feedback)
    return result


def enforce_creative(result,state,group):
    report=result.creative
    if report is None:return result
    if (report.plan.strategy_id,report.plan.review_id)!=upstream_ids(state):
        raise ValueError('Creative uses stale/missing upstream decision')
    if report.draft.text!=result.text or report.draft.image_prompt!=result.image_prompt:
        raise ValueError('Creative draft and handoff disagree')
    if report.draft.image_prompt and Box.IMAGE not in group:
        raise ValueError('Creative image prompt without active image task')
    facts={i.name:i for i in state.analysis.information if i.origin=='USER' and i.verification=='USER_STATED'}
    for claim in report.draft.claims:
        if not set(claim.evidence_refs)<=set(state.evidence):raise ValueError('Creative reference unavailable')
        if claim.kind=='USER_FACT':
            fact=facts.get(claim.fact_name)
            if fact is None or not fact.value or fact.value not in claim.text:
                raise ValueError('Creative user fact lacks supplied provenance')
        if claim.text not in result.text and claim.text not in result.image_prompt:
            raise ValueError('Declared creative claim not present in draft')
    declared={ref for c in report.draft.claims for ref in c.evidence_refs}
    if not declared<=set(result.evidence_refs):raise ValueError('Creative handoff drops claim references')
    if not report.assessment.aligned or report.assessment.unsupported_claims or report.assessment.issues:
        if result.status==Feedback.COMPLETED:result.status=Feedback.PARTIAL
    report.plan.constraints=list(dict.fromkeys([*state.analysis.constraints,*report.plan.constraints]))
    result.assumptions=list(dict.fromkeys([*result.assumptions,*report.assumptions]))
    return result
