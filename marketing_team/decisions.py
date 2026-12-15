"""Versioned semantic wire contracts and pure, fail-closed canonical adapters."""
from copy import deepcopy
from types import SimpleNamespace
from typing import Literal

from pydantic import Field, model_validator

from .models import (Contract, AgentResult, Box, Feedback, Cost, CostAssessment,
    StrategyPlan, StrategyDecision, StrategyAssessment, StrategyReport, StrategySupport,
    SupportRequest, ReviewIssue, ConstraintAssessment, RevisionRequest, ReviewReport,
    CreativeDraft, CreativeAssessment, CreativePlan, CreativeReport, Risk, meaningful)

INTERFACE_VERSION = 'role-decision-v1'
ADAPTER_VERSION = 'role-decision-v1.1'


class ResearchSupportV1(Contract):
    target: Literal['research']
    objective: str = Field(min_length=3)
    reason: str = Field(min_length=3)
    required_information: str = Field(min_length=3)
    affected_decision: str = Field(min_length=3)
    expected_output: str = Field(min_length=3)

    @model_validator(mode='after')
    def actionable(self):
        if not all(meaningful(getattr(self,k)) for k in
                   ('objective','reason','required_information','affected_decision','expected_output')):
            raise ValueError('Research support requires meaningful decision-specific work')
        return self


class ActionV1(Contract):
    """Only one actionable intent; support reason lives in its request, once."""
    kind: Literal['DELIVER', 'PARTIAL', 'ASK_USER', 'SUPPORT', 'REASSESS']
    message: str = ''
    requests: list[SupportRequest] = Field(default_factory=list)

    @model_validator(mode='after')
    def coherent(self):
        if self.kind == 'SUPPORT':
            if not self.requests or self.message:
                raise ValueError('Support needs explicit requests and no duplicate message')
        elif self.requests:
            raise ValueError('Requests require support intent')
        if self.kind in ('ASK_USER', 'REASSESS') and not meaningful(self.message):
            raise ValueError('Question or reassessment requires an actionable message')
        return self


class StrategyDecisionV1(Contract):
    intent: Literal['DELIVER', 'PARTIAL', 'ASK_USER', 'RESEARCH_SUPPORT', 'REASSESS']
    message: str = ''
    research_support: ResearchSupportV1 | None = None
    handoff: str = Field(min_length=3)
    plan: StrategyPlan
    decision: StrategyDecision
    assessment: StrategyAssessment
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    revision_reason: str = ''
    risks: list[Risk] = Field(default_factory=list)
    material_risk: bool

    @model_validator(mode='after')
    def coherent(self):
        if (self.intent == 'RESEARCH_SUPPORT') != (self.research_support is not None):
            raise ValueError('Research support and intent must agree')
        if self.research_support and self.message:
            raise ValueError('Support reason must have one authoritative source')
        if self.intent in ('ASK_USER', 'REASSESS') and not meaningful(self.message):
            raise ValueError('Question or reassessment requires an actionable message')
        # Reuse canonical semantic invariants, never choose or repair a selection.
        report = strategy_report(self)
        if self.intent == 'DELIVER' and (self.decision.selected_option_id is None or
                                         report.assessment.sufficiency == 'BLOCKING'):
            raise ValueError('Delivery requires a selected non-blocking strategy')
        return self


def revision_owners(state):
    if state.supervisor_mode:
        if state.review_target == 'user_proposal':
            return set()
        if state.review_target == 'creative_draft':
            return set(state.results) & {Box.CONTENT,Box.IMAGE}
    if Box.STRATEGY in state.results:
        return {Box.STRATEGY}
    return set(state.results) & {Box.CONTENT, Box.IMAGE}


class RiskDecisionV1(Contract):
    verdict: Literal['ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS', 'REVISION_REQUIRED',
                     'INSUFFICIENT_INFORMATION', 'NOT_RECOMMENDED']
    incomplete_action: ActionV1 | None = None
    revision: RevisionRequest | None = None
    handoff: str = Field(min_length=3)
    issues: list[ReviewIssue] = Field(default_factory=list)
    constraints: list[ConstraintAssessment] = Field(default_factory=list)
    new_cost_items: list[Cost] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    addressed_issue_ids: list[str] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    material_risk: bool

    @model_validator(mode='after')
    def coherent(self):
        if (self.verdict == 'REVISION_REQUIRED') != (self.revision is not None):
            raise ValueError('Revision and verdict must agree')
        if (self.verdict == 'INSUFFICIENT_INFORMATION') != (self.incomplete_action is not None):
            raise ValueError('Insufficient review needs an explicit incomplete action')
        if self.incomplete_action and self.incomplete_action.kind == 'DELIVER':
            raise ValueError('Insufficient review cannot deliver a completed result')
        if self.verdict in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS') and (
                self.missing_information or self.unsupported_claims or
                any(i.blocking for i in self.issues) or any(c.status == 'FAIL' for c in self.constraints)):
            raise ValueError('Acceptance contradicts unresolved review findings')
        return self


class CreativeBriefV1(Contract):
    objective: str = Field(min_length=3)
    audience: str = Field(min_length=3)
    communication_objective: str = Field(min_length=3)
    tone: str = Field(min_length=3)
    format: str = Field(min_length=3)
    constraints: list[str] = Field(default_factory=list)
    prohibited_claims: list[str] = Field(default_factory=list)


class CreativeDecisionV1(Contract):
    action: ActionV1
    plan: CreativeBriefV1
    draft: CreativeDraft
    assessment: CreativeAssessment
    assumptions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    revision_reason: str = ''
    risks: list[Risk] = Field(default_factory=list)
    costs: list[Cost] = Field(default_factory=list)
    material_risk: bool

    @model_validator(mode='after')
    def coherent(self):
        if self.action.kind == 'DELIVER' and (not self.assessment.aligned or
                self.assessment.issues or self.assessment.unsupported_claims):
            raise ValueError('Delivery contradicts unresolved creative assessment')
        return self


ROLE_SCHEMAS = {'strategy': StrategyDecisionV1, 'risk_cost': RiskDecisionV1,
                'creative': CreativeDecisionV1}


def specialist_role(schema, payload):
    from .models import AGENTS
    if schema is not AgentResult or not payload.get('tasks'):
        return None
    roles = {AGENTS[Box(task['box'])] for task in payload['tasks']}
    if len(roles) != 1 or next(iter(roles)) not in ROLE_SCHEMAS:
        raise ValueError('Unambiguous specialist role required')
    return roles.pop()


def strategy_report(d):
    support = []
    if d.research_support:
        r = d.research_support
        support = [StrategySupport(objective=r.objective, missing_information=r.required_information,
            justification=r.reason, affected_decision=r.affected_decision, expected_output=r.expected_output)]
    return StrategyReport(plan=d.plan, decision=d.decision, assessment=d.assessment, support=support,
        assumptions=d.assumptions, limitations=d.limitations, revision_reason=d.revision_reason)


def action_fields(action):
    return dict(status={'DELIVER': Feedback.COMPLETED, 'PARTIAL': Feedback.PARTIAL,
        'ASK_USER': Feedback.NEED_INFORMATION, 'SUPPORT': Feedback.NEED_SUPPORT,
        'REASSESS': Feedback.NEED_SUPPORT}[action.kind],
        feedback='\n'.join(r.reason for r in action.requests) if action.kind == 'SUPPORT' else action.message,
        support_requests=deepcopy(action.requests), reassessment_required=action.kind == 'REASSESS')


def adapt_decision(decision, payload, *, state=None, group=None):
    """No transport, retry, state mutation or semantic correction. Runtime binding only."""
    from .engine import Engine
    d = type(decision).model_validate(decision.model_dump(mode='json'))
    tasks = {Box(t['box']) for t in payload['tasks']}
    if group is not None and tasks != set(group):
        raise ValueError('Adapter invocation binding differs from task group')
    common = dict(risks=deepcopy(d.risks), material_risk=d.material_risk)
    if isinstance(d, StrategyDecisionV1):
        if tasks != {Box.STRATEGY}:
            raise ValueError('Strategy binding required')
        report = strategy_report(d)
        if d.research_support:
            r = d.research_support
            request = SupportRequest(box=Box.RESEARCH, objective=r.objective, reason=r.reason,
                affected_task=Box.STRATEGY, context=report.support[0].model_dump_json())
            action = ActionV1(kind='SUPPORT', requests=[request])
        else:
            action = ActionV1(kind=d.intent, message=d.message)
        selected = next((o for o in report.plan.options if o.id == report.decision.selected_option_id), None)
        result = AgentResult(**common, **action_fields(action), text=d.handoff, strategy=report,
            assumptions=d.assumptions, costs=deepcopy(selected.costs) if selected else [],
            evidence_refs=deepcopy(selected.evidence_refs) if selected else [])
    elif isinstance(d, RiskDecisionV1):
        if not tasks <= {Box.RISK, Box.COST} or state is None:
            raise ValueError('Trusted financial invocation state required')
        from .review import review_identity
        if payload.get('proposal_id') != review_identity(state):
            raise ValueError('Stale review invocation binding')
        if d.revision:
            if d.revision.target not in revision_owners(state):
                raise ValueError('Revision target does not own the bound proposal')
        # Do not let a reviewer invent user-stated prices or upgrade an estimate.
        user_costs = {(c.item, c.amount_vnd, c.basis) for r in state.results.values() for c in r.costs}
        for cost in d.new_cost_items:
            if cost.basis == 'USER_STATED' and (cost.item, cost.amount_vnd, cost.basis) not in user_costs:
                raise ValueError('Reviewer cost has no user-stated provenance')
        snapshot = state.model_copy(deep=True)
        for box in tasks:
            snapshot.results[box] = AgentResult(text=d.handoff, costs=deepcopy(d.new_cost_items))
        # Reuse existing arithmetic verbatim through its stateless dependency.
        view = SimpleNamespace(cost_items=Engine.cost_items)
        financial = Engine.financial_assessment(view, snapshot)
        costs = CostAssessment(items=Engine.cost_items(snapshot),
            known_total_vnd=financial.known_total_vnd if financial else 0,
            unknown_items=financial.unknown_items if financial else [],
            feasibility=financial.feasibility if financial else 'UNKNOWN')
        if d.verdict in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS') and financial and (
                financial.feasibility == 'OVER_CAP' or financial.unknown_items):
            raise ValueError('Acceptance contradicts financial guard')
        report = ReviewReport(proposal_id=payload['proposal_id'], costs=costs,
            **{k:deepcopy(getattr(d,k)) for k in ('issues','constraints','verdict','revision',
                'missing_information','unsupported_claims','limitations','addressed_issue_ids')})
        fields = (action_fields(d.incomplete_action) if d.incomplete_action else
                  dict(status=Feedback.NEED_REVISION, revision_target=d.revision.target,
                       feedback=d.revision.required_correction) if d.revision else dict(status=Feedback.COMPLETED))
        result = AgentResult(**common, **fields, text=d.handoff, review=report, assessment=d.verdict,
            costs=d.new_cost_items, evidence_refs=list(dict.fromkeys(ref for i in d.issues for ref in i.evidence_refs)))
    elif isinstance(d, CreativeDecisionV1):
        if not tasks <= {Box.CONTENT, Box.IMAGE}:
            raise ValueError('Creative binding required')
        if d.draft.image_prompt and Box.IMAGE not in tasks:
            raise ValueError('Unauthorized image request')
        plan = CreativePlan(**d.plan.model_dump(), strategy_id=payload.get('strategy_id'), review_id=payload.get('review_id'))
        report = CreativeReport(plan=plan, **{k:deepcopy(getattr(d,k)) for k in
            ('draft','assessment','assumptions','unknowns','limitations','revision_reason')})
        result = AgentResult(**common, **action_fields(d.action), creative=report,
            text=d.draft.text, image_prompt=d.draft.image_prompt, assumptions=d.assumptions, costs=d.costs,
            evidence_refs=list(dict.fromkeys(ref for c in d.draft.claims for ref in c.evidence_refs)))
    else:
        raise ValueError('Unsupported decision interface')
    for request in result.support_requests:
        if request.affected_task not in tasks or request.box in tasks:
            raise ValueError('Support must target additional work and an assigned affected task')
    # Require the complete canonical object and all existing canonical invariants.
    return AgentResult.model_validate(result.model_dump(mode='json'), context={'llm': True})
