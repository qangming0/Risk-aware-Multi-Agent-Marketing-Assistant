"""Compact semantic supervision; role relationships belong to the runtime."""
from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Literal

from pydantic import Field, model_validator

from .models import Analysis, Box, Contract, Information, Need, Requirement, actionable_question, meaningful
from .policy import assess_request

VERSION = 'supervisor-v2'
COMPATIBLE_INPUTS = {
    'research': {'user_brief'},
    'strategy': {'user_brief', 'user_proposal'},
    'review': {'user_proposal', 'strategy_proposal', 'creative_draft'},
    'content': {'user_brief', 'strategy_proposal'},
    'image': {'user_brief', 'strategy_proposal'},
}


class UserFactV2(Contract):
    name: str = Field(min_length=1)
    value: str = Field(min_length=1)


class MissingInformationV2(Contract):
    item: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    impact: Literal['BLOCKING', 'CONDITIONAL', 'OPTIONAL']


class SupervisorTaskV2(Contract):
    task: Literal['research', 'strategy', 'review', 'content', 'image']
    objective: str = Field(min_length=1)
    input_source: Literal['user_brief', 'user_proposal', 'strategy_proposal', 'creative_draft']
    needs_evidence: bool

    @model_validator(mode='after')
    def compatible(self):
        if not meaningful(self.objective) or self.input_source not in COMPATIBLE_INPUTS[self.task]:
            raise ValueError('Task input is incompatible with its role')
        return self


class CoordinatorDecisionV2(Contract):
    goal: str = Field(min_length=1)
    scope: Literal['IN_SCOPE', 'MIXED', 'OUT_OF_SCOPE']
    mode: Literal['DIRECT', 'DELEGATE', 'CLARIFY', 'BLOCKED']
    tasks: list[SupervisorTaskV2]
    budget_vnd: int | None = Field(default=None, ge=0, strict=True)
    constraints: list[str]
    facts: list[UserFactV2]
    assumptions: list[str]
    missing_information: list[MissingInformationV2]
    question: str

    @model_validator(mode='after')
    def coherent(self):
        if not meaningful(self.goal):
            raise ValueError('Supervisor goal must be meaningful')
        kinds = [t.task for t in self.tasks]
        if len(kinds) != len(set(kinds)):
            raise ValueError('Select each task at most once')
        if (self.mode == 'DELEGATE') != bool(self.tasks):
            raise ValueError('Only DELEGATE selects specialist tasks')
        blocking = any(i.impact == 'BLOCKING' for i in self.missing_information)
        if self.mode == 'CLARIFY':
            if not blocking or not actionable_question(self.question):
                raise ValueError('CLARIFY requires blocking information and an actionable question')
        elif self.question or blocking:
            raise ValueError('Blocking information requires CLARIFY; other modes have no question')
        if self.scope == 'OUT_OF_SCOPE' and self.mode != 'BLOCKED':
            raise ValueError('OUT_OF_SCOPE requires BLOCKED')
        for task in self.tasks:
            if task.input_source == 'strategy_proposal' and 'strategy' not in kinds:
                raise ValueError('A strategy proposal input requires a selected Strategy producer')
            if task.input_source == 'creative_draft' and not {'content', 'image'}.intersection(kinds):
                raise ValueError('A creative draft input requires a selected Creative producer')
        if len({f.name.casefold().strip() for f in self.facts}) != len(self.facts):
            raise ValueError('User facts must have unique names')
        return self


def explicit_budget(query):
    """Read only literal budget assignments, never quotes/prices or task routing.

    Supported: ngân sách [marketing] [của tôi] [còn/là/mới/tối đa/giảm xuống còn] NUMBER triệu/tr/đồng/VND.
    Multiple assignments or an immediate range/alternative require clarification.
    Historical queries are deliberately excluded.
    """
    money = r'(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(triệu(?:\s+đồng)?|tr\b|đồng|vnd\b|vnđ\b|đ\b|₫)'
    assignment = r'ngân\s+sách(?:\s+marketing)?\s*(?:của\s+tôi\s*)?(?:(?:giảm\s+xuống\s+còn|còn|là|mới|tối đa)\s*)?[:=]?\s*' + money
    matches = list(re.finditer(assignment, query, re.IGNORECASE))
    if not matches:
        if re.search(r'ngân\s+sách', query, re.IGNORECASE) and re.search(money, query, re.IGNORECASE):
            raise ValueError('Current budget is not one unambiguous literal assignment')
        return None
    if len(matches) != 1:
        raise ValueError('Current budget has multiple assignments; clarify the spending cap')
    match = matches[0]
    if re.match(r'\s*[,;(]?\s*(?:hoặc|hay|đến|tới|và|nhưng|[-–/])\s*(?:ngân\s+sách\s*)?' + money,
                query[match.end():], re.IGNORECASE):
        raise ValueError('Current budget has alternatives; clarify the spending cap')
    value, unit = match.groups()
    if unit.casefold().split()[0] in ('triệu', 'tr'):
        amount = Decimal(value.replace(',', '.')) * 1000000
    else:
        if not re.fullmatch(r'\d+|\d{1,3}(?:[.,]\d{3})+', value):
            raise ValueError('Current VND budget must be a whole amount')
        amount = Decimal(value.replace('.', '').replace(',', ''))
    if amount != int(amount):
        raise ValueError('Current VND budget must be a whole amount')
    return int(amount)


def validate_supervisor_context(decision, payload):
    """Check demonstrable contradictions, never choose tasks from keywords."""
    context = payload.get('user_context') or {}
    cap = context.get('budget_vnd')
    literal = explicit_budget(payload.get('query', ''))
    if literal is not None:
        if cap is not None and cap != literal:
            raise ValueError('Supervisor budget contradicts current context')
        cap = literal
    if cap is not None and decision.budget_vnd is not None and cap != decision.budget_vnd:
        raise ValueError('Supervisor budget contradicts current context')
    supplied = {f['name'].casefold().strip(): f for f in context.get('facts', []) if f.get('value')}
    previous_facts = {f['name'].casefold().strip(): f for f in (payload.get('previous_brief') or {}).get('facts', []) if f.get('value')}
    history = ' '.join(h.get('query', '') for h in payload.get('history', []))
    text = (payload.get('query', '') + ' ' + history).casefold()
    for fact in decision.facts:
        source = supplied.get(fact.name.casefold().strip())
        if source and source['value'] != fact.value:
            raise ValueError('Supervisor fact contradicts current context')
        prior = previous_facts.get(fact.name.casefold().strip())
        if not source and not (prior and prior['value']==fact.value) and fact.value.casefold() not in text:
            raise ValueError('Supervisor fact lacks user provenance')
    if any(i.impact == 'BLOCKING' and i.item.casefold().strip() in supplied for i in decision.missing_information):
        raise ValueError('Supervisor clarification repeats supplied information')
    if any(assess_request(text)[1] for text in [decision.goal, *(t.objective for t in decision.tasks)]):
        raise ValueError('Supervisor task includes prohibited execution')


@dataclass
class SupervisorPlan:
    analysis: Analysis
    inputs: dict[str, str]
    evidence_tasks: list[str]
    review_target: str
    deferred_reviews: list[str]
    policies: list[str]


def adapt_supervisor(decision, payload):
    """Pure projection of selected semantic work into five-role relationships."""
    decision = CoordinatorDecisionV2.model_validate(decision.model_dump(mode='json'))
    validate_supervisor_context(decision, payload)
    context = payload.get('user_context') or {}
    previous = payload.get('previous_brief') or {}
    cap = decision.budget_vnd
    policies = []
    if cap is None:
        cap = explicit_budget(payload.get('query', ''))
        if cap is None:
            cap = context.get('budget_vnd')
        if cap is None:
            cap = previous.get('budget_vnd')
        if cap is not None:
            policies.append('Bind supplied budget omitted by supervisor; no contradictory value replaced')
    tasks = {t.task: t for t in decision.tasks}
    review_target = tasks['review'].input_source if 'review' in tasks else ''
    mandatory = 'strategy' in tasks and cap is not None
    deferred = []
    if mandatory:
        if review_target and review_target != 'strategy_proposal':
            deferred.append(review_target)
        review_target = 'strategy_proposal'
        policies.append('Budgeted Strategy requires independent review of its actual proposal')
    rows = {b: Requirement(box=b, affects_conclusion=False) for b in Box}
    inputs = {t.task: t.input_source for t in decision.tasks}
    if review_target:
        inputs['review'] = review_target
    for name, task in tasks.items():
        if name == 'review':
            continue
        box = Box(name)
        deps = []
        if task.input_source == 'strategy_proposal':
            deps.append(Box.STRATEGY)
            if review_target == 'strategy_proposal':
                deps.extend([Box.RISK, Box.COST])
        if task.needs_evidence and name != 'research' and 'research' in tasks:
            deps.append(Box.RESEARCH)
        rows[box] = Requirement(box=box, necessity=Need.REQUIRED, origin='EXPLICIT',
            objective=task.objective, reason='Selected by semantic supervisor',
            dependencies=list(dict.fromkeys(deps)))
    if review_target:
        deps = ([Box.STRATEGY] if review_target == 'strategy_proposal' else
                [b for b in (Box.CONTENT, Box.IMAGE) if b.value in tasks] if review_target == 'creative_draft' else [])
        if 'review' in tasks and tasks['review'].needs_evidence and 'research' in tasks:
            deps.append(Box.RESEARCH)
        for box in (Box.RISK, Box.COST):
            rows[box] = Requirement(box=box, necessity=Need.REQUIRED, origin='POLICY' if mandatory else 'EXPLICIT',
                objective='Independent review of ' + review_target, reason='Review the bound proposal; do not allocate a new strategy',
                dependencies=list(deps))
    if decision.mode == 'DIRECT':
        rows[Box.DIRECT] = Requirement(box=Box.DIRECT, necessity=Need.REQUIRED, origin='EXPLICIT',
            objective=decision.goal, reason='Direct-only response; not workflow finalization')
    if decision.mode == 'CLARIFY':
        rows[Box.CLARIFICATION] = Requirement(box=Box.CLARIFICATION, necessity=Need.REQUIRED, origin='EXPLICIT',
            objective=decision.question, reason='Blocking user information')
    # Explicit context wins; previous facts are retained unless a current user correction is supplied.
    facts = {f['name'].casefold().strip(): Information.model_validate(f) for f in previous.get('facts', [])}
    for fact in decision.facts:
        key = fact.name.casefold().strip()
        if key in facts and facts[key].value != fact.value and fact.value.casefold() not in payload.get('query', '').casefold():
            raise ValueError('Supervisor cannot change a previous fact without a current correction')
        facts[key] = Information(name=fact.name, value=fact.value, origin='USER', verification='USER_STATED')
    for fact in context.get('facts', []):
        facts[fact['name'].casefold().strip()] = Information.model_validate(fact)
    information = list(facts.values())
    for missing in decision.missing_information:
        information.append(Information(name=missing.item, reason=missing.reason,
            importance='NECESSARY' if missing.impact != 'OPTIONAL' else 'OPTIONAL',
            decision_impact={'BLOCKING':'BLOCKING', 'CONDITIONAL':'CONDITIONAL', 'OPTIONAL':'NONESSENTIAL'}[missing.impact],
            question=decision.question if missing.impact == 'BLOCKING' else ''))
    # An explicit current context is a trusted replacement snapshot; otherwise
    # retain earlier constraints instead of silently discarding them.
    base_constraints = context.get('constraints') or previous.get('constraints', [])
    constraints = list(dict.fromkeys([*base_constraints, *decision.constraints]))
    analysis = Analysis(goal=decision.goal, scope=decision.scope, budget_vnd=cap, constraints=constraints,
        information=information, assumptions=decision.assumptions, boxes=list(rows.values()),
        blocking_question=decision.question, material_risk=False)
    policies.append('No finalization or clarification dependency; only selected work and role-required review')
    evidence_tasks = [box for t in decision.tasks if t.needs_evidence
                      for box in (('risk','cost') if t.task=='review' else (t.task,))]
    return SupervisorPlan(analysis, inputs, evidence_tasks,
                          review_target, deferred, policies)


def mock_supervisor(query, history, previous_analysis=None):
    """Labelled product demo fixture; never evidence of semantic reliability."""
    from .agents import mock_analysis
    old = mock_analysis(query, history)
    # Historical classifier supplies only demo task selection, never the cap.
    budget = explicit_budget(query)
    selected = {r.box for r in old.boxes if r.necessity == Need.REQUIRED}
    if history:
        current = mock_analysis(query, [])
        current_selected = {r.box for r in current.boxes if r.necessity == Need.REQUIRED}
        normalized_query = re.sub(r'\s+', ' ', query)
        retain = bool(re.search(r'(?<!không )giữ nguyên (?:(?:các|tất cả|toàn bộ) )?yêu cầu', normalized_query, re.IGNORECASE))
        prior = previous_analysis if previous_analysis is not None else mock_analysis(history[-1]['query'], history[:-1])
        prior_selected = {r.box for r in prior.boxes if r.necessity == Need.REQUIRED}
        if retain:
            selected.update(prior_selected)
        excluded_image = re.search(r'không\s+(?:cần|muốn|tạo|làm)\s+(?:tạo\s+)?(?:poster|hình\s+ảnh|ảnh)', query, re.IGNORECASE)
        selected.discard(Box.IMAGE)
        if not excluded_image and (Box.IMAGE in current_selected or (retain and Box.IMAGE in prior_selected)):
            selected.add(Box.IMAGE)
    tasks = [SupervisorTaskV2(task=b.value, objective=next((r.objective for r in old.boxes if r.box==b and r.objective), query),
        input_source='strategy_proposal' if b in (Box.CONTENT,Box.IMAGE) and Box.STRATEGY in selected else 'user_brief',
        needs_evidence=b==Box.RESEARCH) for b in (Box.RESEARCH,Box.STRATEGY,Box.CONTENT,Box.IMAGE) if b in selected]
    if not tasks and selected.intersection({Box.RISK,Box.COST}):
        tasks=[SupervisorTaskV2(task='review',objective=query,input_source='user_proposal',needs_evidence=False)]
    # Literal labelled brief fields only; the adapter retains these USER facts on follow-ups.
    facts = {}
    for match in re.finditer(r'^[ \t]*(Mục tiêu|Thời gian)[ \t]*:[ \t]*([^\r\n]+)', query, re.IGNORECASE | re.MULTILINE):
        facts[match[1].casefold()] = UserFactV2(name=match[1], value=match[2].strip())
    return CoordinatorDecisionV2(goal=old.goal,scope=old.scope,
        mode='BLOCKED' if old.scope=='OUT_OF_SCOPE' else 'DELEGATE' if tasks else 'DIRECT',tasks=tasks,
        budget_vnd=budget,constraints=old.constraints,facts=list(facts.values()),assumptions=['Mock routing fixture; không phải suy luận LLM.'],
        missing_information=[],question='')


REPAIR = {
    'Supervisor budget contradicts current context': 'Preserve user_context.budget_vnd including zero; do not substitute a different cap.',
    'Supervisor fact contradicts current context': 'Preserve the current supplied fact value; never replace it with an assumption.',
    'Supervisor fact lacks user provenance': 'facts contains only actual user/context name/value pairs. Keep hypotheses in assumptions, not facts.',
    'Supervisor clarification repeats supplied information': 'Do not ask for already supplied facts; clarify only genuinely blocking missing information.',
    'Supervisor cannot change a previous fact without a current correction': 'Keep previous user facts unless the current user/context explicitly corrects their value.',
    'Supervisor task includes prohibited execution': 'Return advisory-only work or BLOCKED; do not plan publishing, messaging or spending.',
    'Task input is incompatible with its role': 'Use compatible role inputs: Research=user_brief; Strategy=user_brief/user_proposal; review=user_proposal/strategy_proposal/creative_draft; Creative=user_brief/strategy_proposal.',
    'Select each task at most once': 'Select each specialist task once; do not include inactive boxes or graph fields.',
    'Only DELEGATE selects specialist tasks': 'DELEGATE needs selected tasks; DIRECT, CLARIFY and BLOCKED have tasks=[].',
    'CLARIFY requires blocking information and an actionable question': 'CLARIFY requires a genuinely blocking item and a specific actionable question; optional gaps do not block preliminary work.',
    'Blocking information requires CLARIFY; other modes have no question': 'Represent genuine blocking needs with CLARIFY and an actionable question; other modes use question="".',
    'OUT_OF_SCOPE requires BLOCKED': 'OUT_OF_SCOPE uses BLOCKED with tasks=[].',
    'A strategy proposal input requires a selected Strategy producer': 'Select Strategy only if its proposal is needed; otherwise choose a compatible actual user_brief/user_proposal input.',
    'A creative draft input requires a selected Creative producer': 'Review a real supplied user_proposal or select the necessary Creative draft producer.',
    'User facts must have unique names': 'Return each user fact name once with the current actual user/context value.',
}
