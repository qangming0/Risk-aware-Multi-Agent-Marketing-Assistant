"""Strategy semantic output validation; arithmetic/reference checks are deterministic."""
from .models import (AgentResult, Box, Feedback, StrategyReport, SupportRequest)


def enforce_strategy(result, state):
    report=result.strategy
    if report is None:return result  # Compatibility with old stored/stub AgentResults.
    from .grounding import normalized, monetary_value
    available=set(state.evidence)
    for option in report.plan.options:
        for cost in option.costs:
            if cost.basis == 'USER_STATED':
                facts = [i for i in state.analysis.information if i.origin == 'USER' and i.verification == 'USER_STATED']
                # Match the actual item and amount, never the unrelated total budget.
                if not any(normalized(cost.item) == normalized(i.name) and
                           cost.amount_vnd == monetary_value(i.value) for i in facts):
                    raise ValueError('Strategy cost has no user-stated provenance')
        if not set(option.evidence_refs)<=available:
            raise ValueError('Strategy cites unavailable evidence')
        if state.analysis.budget_vnd is not None:
            over=sum(c.amount_vnd or 0 for c in option.costs)>state.analysis.budget_vnd
            unknown=any(c.amount_vnd is None or c.basis=='UNKNOWN' for c in option.costs)
            if (over or unknown) and option.feasibility=='FEASIBLE':
                raise ValueError('Unsupported feasibility claim')
    selected=next((o for o in report.plan.options if o.id==report.decision.selected_option_id),None)
    if selected:
        if [c.model_dump() for c in result.costs]!=[c.model_dump() for c in selected.costs]:
            raise ValueError('Selected option and top-level costs disagree')
        if set(result.evidence_refs)!=set(selected.evidence_refs):
            raise ValueError('Strategy handoff references disagree')
        if any(c.amount_vnd is None or c.basis == 'UNKNOWN' for c in selected.costs) and result.status == Feedback.COMPLETED:
            result.status = Feedback.PARTIAL
            report.assessment.sufficiency = 'CONDITIONAL'
            if 'Material costs remain unknown' not in report.assessment.issues:
                report.assessment.issues.append('Material costs remain unknown')
    elif result.status==Feedback.COMPLETED:
        raise ValueError('Completed strategy needs a selected option')
    if report.support:
        if result.status!=Feedback.NEED_SUPPORT:
            raise ValueError('Strategy support requires NEED_SUPPORT')
        request=report.support[0]
        if Box.RESEARCH in state.results:
            raise ValueError('Do not repeat already completed Research support; qualify limitations or ask user')
        result.support_requests=[SupportRequest(box=Box.RESEARCH,objective=request.objective,
                   reason=request.justification,affected_task=Box.STRATEGY,
                   context=request.model_dump_json())]
        result.requested_boxes=[]
    if report.assessment.sufficiency=='BLOCKING' and result.status==Feedback.COMPLETED:
        raise ValueError('Blocking strategy cannot complete')
    result.assumptions=list(dict.fromkeys([*result.assumptions,*report.assumptions]))
    report.plan.constraints=list(dict.fromkeys([*state.analysis.constraints,*report.plan.constraints]))
    return result


def mock_strategy(result, state, feedback):
    """Explicit legacy demonstration, enriched with typed metadata, not semantic inference."""
    from .models import StrategyAssessment, StrategyDecision, StrategyOption, StrategyPlan, StrategySupport
    if result.status==Feedback.NEED_SUPPORT:
        support=StrategySupport(objective='Tìm ví dụ công khai phục vụ lựa chọn',missing_information='Thiếu bằng chứng cho lựa chọn',
             justification=result.feedback,affected_decision=state.analysis.goal,expected_output='Nguồn có giới hạn và điểm chưa biết')
        result.strategy=StrategyReport(plan=StrategyPlan(objective=state.analysis.goal,unknowns=['Thiếu bằng chứng']),
             decision=StrategyDecision(rationale='Chưa đủ dữ liệu để chọn',affected_decision=state.analysis.goal),
             assessment=StrategyAssessment(sufficiency='BLOCKING',confidence='LOW',issues=['Thiếu bằng chứng'],
               refinement_justified=False,termination_reason='Targeted support'),support=[support],limitations=['MOCK: scripted support'])
    else:
        option=StrategyOption(id='O1',approach=result.text,tradeoffs=['Giới hạn quy mô để có thể điều chỉnh (fixture)'],
              costs=result.costs,evidence_refs=result.evidence_refs,feasibility='CONDITIONAL',limitations=result.assumptions)
        result.strategy=StrategyReport(plan=StrategyPlan(objective=state.analysis.goal,options=[option],constraints=state.analysis.constraints),
             decision=StrategyDecision(selected_option_id='O1',rationale='Lựa chọn fixture để kiểm tra review, không tối ưu marketing',affected_decision=state.analysis.goal),
             assessment=StrategyAssessment(sufficiency='CONDITIONAL',confidence='LOW',issues=['Cần review/kiểm chứng độc lập'],
               refinement_justified=False,termination_reason='Draft ready for review'),assumptions=result.assumptions,
             limitations=['MOCK: không đo chất lượng lựa chọn'],revision_reason=feedback)
    return result
