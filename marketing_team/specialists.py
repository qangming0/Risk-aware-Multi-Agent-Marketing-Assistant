"""One structured plan/decision/self-check per invocation; bounded extra calls only when justified."""
from pathlib import Path
from .models import AgentResult, Box, Feedback
from .strategy import enforce_strategy
from .providers import ProviderError

PROMPTS=Path(__file__).with_name('prompts')


def instructions(agent):
    path=PROMPTS/f'{agent}_v1.txt'
    return path.read_text() if path.exists() else ''


def validate_specialist(engine, state, agent, result):
    records = getattr(engine.provider, 'call_records', [])
    trace = (records[-1] if records and records[-1].get('adapter_version') and
             getattr(engine.provider, 'interface_version', 'legacy') in ('role-decision-v1','supervisor-v2') else None)
    try:
        result = _validate_specialist(engine, state, agent, result)
    except (ValueError, ProviderError):
        if trace is not None:
            trace['contextual_validation'] = {'outcome':'invalid','category':'contextual_validation','role':agent}
        raise
    if trace is not None:
        trace['contextual_validation'] = {'outcome':'valid','category':None,'role':agent}
    return result


def _validate_specialist(engine, state, agent, result):
    if state.supervisor_mode and result.status == 'COMPLETED' and any(
            b.value in state.evidence_required for b in getattr(engine, '_current_group', [])) and not result.evidence_refs:
        raise ValueError('Evidence-dependent conclusion has no supporting evidence')
    field={'strategy':'strategy','risk_cost':'review','creative':'creative'}[agent]
    if getattr(engine.provider,'require_specialist_reports',False) and getattr(result,field) is None:
        raise ValueError('Production specialist requires its typed report')
    if any(getattr(result,k) is not None for k in ('research','strategy','review','creative') if k!=field):
        raise ValueError('Specialist cannot impersonate another report role')
    if agent=='strategy':result=enforce_strategy(result,state)
    if agent=='risk_cost':
        from .review import enforce_review
        result=enforce_review(engine,result,state)
    if agent=='creative':
        from .creative import enforce_creative
        group=getattr(engine, '_current_group', [Box.CONTENT])
        result=enforce_creative(result,state,group)
    if not set(result.evidence_refs) <= set(state.evidence):
        raise ValueError('Result references unavailable evidence')
    return engine.validated(AgentResult,result)


def validate_bound_specialist(provider, state, group, agent, result):
    """Run the existing contextual checks on the invocation snapshot before repair closes.

    The view exposes only the stateless validation/financial functions used by the
    guards. No Engine execution, tool call, event, or mutation of the live state.
    Validate a defensive copy; the Engine still applies the original guard mutations
    at handoff, exactly as before. This does not replace its guards.
    """
    from types import SimpleNamespace
    from .engine import Engine
    view = SimpleNamespace(provider=provider, _current_group=list(group),
                           validated=Engine.validated, cost_items=Engine.cost_items)
    view.financial_assessment = lambda s: Engine.financial_assessment(view, s)
    _validate_specialist(view, state.model_copy(deep=True), agent,
                         Engine.validated(AgentResult, result))


def refine(engine,state,agent,result,payload,instructions_text):
    rounds=0
    while True:
        result=validate_specialist(engine,state,agent,result)
        report=getattr(result,{'strategy':'strategy','risk_cost':'review','creative':'creative'}[agent],None)
        if report is None:
            engine.event(state,'LEGACY_RESULT',agent,'No typed specialist report supplied')
            break
        engine.event(state,'SPECIALIST_REPORT',agent,report.model_dump_json())
        if state.supervisor_mode:
            engine.event(state,'SPECIALIST_STOP',agent,'One specialist decision; support/revision handled by bounded runtime')
            return result
        assessment=getattr(report,'assessment',None)
        justified=bool(assessment and assessment.refinement_justified)
        if not justified or result.status not in (Feedback.COMPLETED,Feedback.PARTIAL):break
        if rounds>=engine.limits.get(agent+'_refinements',2) or not engine.count(state, agent+'_refinements'):
            result.status=Feedback.PARTIAL
            engine.event(state,'SPECIALIST_STOP',agent,'Refinement budget exhausted')
            break
        rounds+=1
        engine.event(state,'SPECIALIST_REFINEMENT',agent,str(rounds))
        try:
            updated=engine.structured(instructions_text,{**payload,'previous_result':result.model_dump(mode='json'),
                           'refinement_feedback':assessment.refinement_reason,'refinement_round':rounds},AgentResult,
                           state=state,group=getattr(engine, '_current_group', None))
            updated=validate_specialist(engine,state,agent,updated)
            result=updated
        except (ProviderError, ValueError):
            result.status=Feedback.PARTIAL
            result.feedback='Refinement unavailable; last validated draft retained with limitations.'
            engine.event(state,'SPECIALIST_RECOVERY',agent,'Retained last valid draft')
            break
    engine.event(state,'SPECIALIST_STOP',agent,'Returned bounded result')
    return result
