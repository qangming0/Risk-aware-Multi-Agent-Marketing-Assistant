"""Independent reviewer role, not proof of independent cognition when using the same model."""
import hashlib
from .models import *


def proposal_identity(result):
    return hashlib.sha256(result.model_dump_json(exclude={'artifact_path'}).encode()).hexdigest()


def earlier_corrections(records):
    """An earlier review as the next review needs it: what was asked for, without the replaced plan, its costs, totals or verdict."""
    note = ('These corrections were asked for on an earlier plan that has since been replaced. Judge only the current plan in prior_results. '
            'List the IDs it now meets in addressed_issue_ids. Repeat an issue only if the current plan still has it, using the current figures.')
    return [{'requester': r.get('requester'), 'note': note, 'review': {'issues': [
        {k: i.get(k) for k in ('id', 'proposal_element', 'correction')} for i in r['review'].get('issues', [])]}}
        if r.get('review') else r for r in records]


def review_identity(state):
    if state.supervisor_mode:
        if state.review_target == 'user_proposal':
            return proposal_identity(state.user_proposal) if state.user_proposal else 'MISSING_USER_PROPOSAL'
        if state.review_target == 'creative_draft':
            import json
            candidates={b.value:r.model_dump(mode='json',exclude={'artifact_path'}) for b,r in state.results.items()
                        if b in (Box.CONTENT,Box.IMAGE)}
            return hashlib.sha256(json.dumps(candidates,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    proposal=state.results.get(Box.STRATEGY)
    if proposal:return proposal_identity(proposal)
    candidates={b.value:r.model_dump(mode='json',exclude={'artifact_path'}) for b,r in state.results.items()
                if b in (Box.CONTENT,Box.IMAGE)}
    if candidates:
        import json
        return hashlib.sha256(json.dumps(candidates,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return 'USER_OPTION'


def financial_review_state(engine, state, result):
    group=getattr(engine,'_current_group',[Box.RISK])
    return state.model_copy(update={'results':{**state.results,**{box:result for box in group}}})


def mock_review(engine,result,state):
    financial_state=financial_review_state(engine,state,result)
    financial=engine.financial_assessment(financial_state)
    costs=CostAssessment(items=engine.cost_items(financial_state),known_total_vnd=financial.known_total_vnd if financial else 0,
          unknown_items=financial.unknown_items if financial else [],feasibility=financial.feasibility if financial else 'UNKNOWN')
    issues=[];revision=None
    if result.status==Feedback.NEED_REVISION:
        issues=[ReviewIssue(id='BUDGET',category='FINANCIAL',severity='HIGH',likelihood='UNKNOWN',
            impact='Phương án vượt giới hạn chi phí',affected_agent=result.revision_target,proposal_element='costs',
            supporting_facts=[result.feedback],correction=result.feedback,constraints=state.analysis.constraints,blocking=True)]
        revision=RevisionRequest(target=result.revision_target,issue_ids=['BUDGET'],required_correction=result.feedback)
    result.review=ReviewReport(proposal_id=review_identity(state),issues=issues,costs=costs,
        verdict=result.assessment or 'INSUFFICIENT_INFORMATION',revision=revision,
        missing_information=['Cần dữ liệu vận hành thực tế'] if financial is None else financial.unknown_items,
        limitations=['MOCK reviewer fixture; cùng model role không chứng minh nhận thức độc lập'])
    return result


def enforce_review(engine,result,state):
    report=result.review
    if report is None:return result
    if report.proposal_id!=review_identity(state):raise ValueError('Review targets stale/unavailable proposal')
    if report.verdict!=result.assessment:raise ValueError('Review verdict and handoff disagree')
    if report.revision and (result.status!=Feedback.NEED_REVISION or result.revision_target!=report.revision.target):
        raise ValueError('Revision request and result disagree')
    if report.revision:
        from .decisions import revision_owners
        if report.revision.target not in revision_owners(state):
            raise ValueError('Revision target does not own the bound proposal')
    prior_ids={issue['id'] for records in state.revision_context.values() for record in records
               for issue in (record.get('review') or {}).get('issues',[])}
    if not set(report.addressed_issue_ids)<=prior_ids:
        raise ValueError('Addressed issues must refer to actual prior review feedback')
    if any(i.id in report.addressed_issue_ids and i.blocking for i in report.issues):
        raise ValueError('An unresolved blocking issue cannot be marked addressed')
    for issue in report.issues:
        if not set(issue.evidence_refs)<=set(state.evidence):raise ValueError('Review references unavailable evidence')
    financial_state=financial_review_state(engine,state,result)
    financial=engine.financial_assessment(financial_state)
    expected=financial.known_total_vnd if financial else 0
    if report.costs.known_total_vnd!=expected:
        raise ValueError('Review total disagrees with deterministic financial total')
    if report.costs.items!=engine.cost_items(financial_state):raise ValueError('Review omits/changes proposal cost components')
    if financial and (report.costs.feasibility!=financial.feasibility or set(report.costs.unknown_items)!=set(financial.unknown_items)):
        raise ValueError('Review feasibility disagrees with deterministic financial assessment')
    unresolved=bool(report.unsupported_claims or report.missing_information or any(i.blocking for i in report.issues)
                    or any(c.status=='FAIL' for c in report.constraints))
    if unresolved and result.status==Feedback.COMPLETED:
        result.status=Feedback.PARTIAL
        result.assessment=report.verdict='INSUFFICIENT_INFORMATION'
        report.revision=None
        result.feedback='Còn vấn đề trọng yếu chưa giải quyết; không coi phương án đã được duyệt.'
    return result


def sync_financial_override(result):
    """Record existing engine safety overrides in the typed report too."""
    report=result.review
    if report is None:return result
    report.verdict=result.assessment
    if result.status==Feedback.NEED_REVISION and report.revision is None:
        issue=ReviewIssue(id='ENGINE_BUDGET',category='FINANCIAL',severity='HIGH',likelihood='UNKNOWN',
            impact='Tổng chi vượt ngân sách',affected_agent=result.revision_target,proposal_element='costs',
            supporting_facts=[result.feedback],correction=result.feedback,blocking=True)
        report.issues.append(issue)
        report.revision=RevisionRequest(target=result.revision_target,issue_ids=[issue.id],required_correction=result.feedback)
    return result
