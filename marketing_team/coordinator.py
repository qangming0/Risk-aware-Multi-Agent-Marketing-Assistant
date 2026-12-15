"""Coordinator-only context invariants; semantic task selection remains with the LLM."""
from pathlib import Path

from .agents import ANALYZE
from .models import Box, Need, actionable_question


def coordinator_instructions(version='guided-v2'):
    if version == 'historical':
        return ANALYZE
    if version != 'guided-v2':
        raise ValueError('Unknown Coordinator prompt version')
    guidance = (Path(__file__).with_name('prompts') / 'coordinator_guided_v2.txt').read_text(encoding='utf-8')
    return ANALYZE + '\n\n' + guidance.strip()


CONTEXT_REPAIR = {
    'Coordinator budget contradicts current context': ('budget_context',
        'Use user_context.budget_vnd as the current explicit business spending cap, including zero. '
        'It supersedes previous_analysis. Do not confuse it with provider request/token limits. '
        'Reconsider the plan consistently; do not invent or alter supplied facts.'),
    'Coordinator fact contradicts current context': ('supplied_information',
        'Respect the current user_context.facts value and provenance for the same information name. '
        'Do not replace it with an older fact or an assumption. Preserve genuine unknowns.'),
    'Clarification repeats supplied information': ('supplied_information',
        'The declared blocking information is already supplied. Re-evaluate whether any genuinely '
        'blocking requirement remains. Do not ask for supplied facts or invent another missing fact; '
        'use conditional work with explicit assumptions when appropriate.'),
    'Coordinator needs an actionable clarification': ('actionable_clarification',
        'Use an actual specific question or actionable request for genuinely blocking information. '
        'A placeholder, no-question statement or generic request to clarify is not a question. '
        'If nothing blocks progress, return blocking_question="" and do not require clarification. '
        'Do not invent critical gaps or fill missing facts to pass validation.'),
}


def _name(value):
    return ' '.join(value.casefold().split())


def validate_coordinator_context(analysis, payload):
    """Reject demonstrable contradictions, never infer facts or pick tasks from query text."""
    context = payload.get('user_context') or {}
    budget = context.get('budget_vnd')
    # Missing budget may be merged from trusted context by the Engine; an explicitly
    # contradictory model value requires repair, rather than rewriting a model plan.
    if budget is not None and analysis.budget_vnd is not None and analysis.budget_vnd != budget:
        raise ValueError('Coordinator budget contradicts current context')
    supplied = {_name(f['name']): f for f in context.get('facts', []) if f.get('value')}
    active = {r.box for r in analysis.boxes if r.necessity == Need.REQUIRED or
              (payload.get('execution_options') or {}).get('include_recommended') and r.necessity == Need.RECOMMENDED}
    blocking = []
    for info in analysis.information:
        fact = supplied.get(_name(info.name))
        if fact and info.value and (info.value, info.origin, info.verification) != (
                fact['value'], fact.get('origin', 'UNKNOWN'), fact.get('verification', 'UNKNOWN')):
            raise ValueError('Coordinator fact contradicts current context')
        if info.affected_boxes and not active.intersection(info.affected_boxes):
            continue
        uncertain = info.origin in ('ASSUMED', 'UNKNOWN') or (
            info.origin == 'INFERRED' and info.verification != 'VERIFIED')
        supplied_uncertain = fact and (fact.get('origin') in ('ASSUMED', 'UNKNOWN') or (
            fact.get('origin') == 'INFERRED' and fact.get('verification') != 'VERIFIED'))
        supplied_resolved = bool(fact and fact.get('verification') != 'CONFLICTING' and not supplied_uncertain)
        resolved = supplied_resolved or bool(info.value and info.verification != 'CONFLICTING' and not uncertain)
        impact = info.decision_impact or ('BLOCKING' if not info.value and info.importance == 'CRITICAL' else 'CONDITIONAL')
        if info.importance in ('CRITICAL', 'NECESSARY') and impact == 'BLOCKING':
            blocking.append(resolved)
            if not resolved and info.question and not actionable_question(info.question):
                raise ValueError('Coordinator needs an actionable clarification')
    if analysis.blocking_question and blocking and all(blocking):
        raise ValueError('Clarification repeats supplied information')
