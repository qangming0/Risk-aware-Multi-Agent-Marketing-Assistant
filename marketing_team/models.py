from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator


def meaningful(text):
    return (any(char.isalnum() for char in text) and
            text.casefold().strip() not in {'n/a', 'na', 'none', 'null', 'ok', 'unknown'})


def actionable_question(text):
    """Syntactic clarification gate, not a semantic judge of information necessity."""
    normalized = ' '.join(''.join(c if c.isalnum() else ' ' for c in text.casefold()).split())
    if not meaningful(normalized) or normalized in {
            'n a', 'không có', 'khong co', 'không có câu hỏi', 'nothing', 'no question',
            'not applicable', 'bạn cần gì', 'bạn muốn gì', 'please clarify', 'cần thêm thông tin'}:
        return False
    return '?' in text or any(term in text.casefold() for term in (
        'vui lòng', 'cho biết', 'cung cấp', 'please ', 'provide ', 'specify ', 'could you ', 'can you ',
        'input needed', 'information needed'))


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, revalidate_instances='always')

    @model_validator(mode='before')
    @classmethod
    def explicit_wire_fields(cls, data, info: ValidationInfo):
        # Local constructors retain convenient defaults. LLM JSON may not silently use them.
        if info.context and info.context.get('llm') and isinstance(data, dict):
            missing = set(cls.model_fields) - data.keys()
            if missing:
                raise ValueError('Missing output fields: ' + ', '.join(sorted(missing)))
        return data

class Need(str, Enum):
    REQUIRED = 'REQUIRED'
    RECOMMENDED = 'RECOMMENDED'
    NOT_NEEDED = 'NOT_NEEDED'
    UNDETERMINED = 'UNDETERMINED'

class Box(str, Enum):
    RESEARCH='research'; STRATEGY='strategy'; CONTENT='content'; IMAGE='image'
    RISK='risk'; COST='cost'; CLARIFICATION='clarification'; DIRECT='direct_response'

AGENTS = {Box.RESEARCH:'research', Box.STRATEGY:'strategy', Box.CONTENT:'creative',
          Box.IMAGE:'creative', Box.RISK:'risk_cost', Box.COST:'risk_cost',
          Box.CLARIFICATION:'coordinator', Box.DIRECT:'coordinator'}

class Requirement(Contract):
    box: Box
    necessity: Need = Need.NOT_NEEDED
    origin: Literal['EXPLICIT','IMPLICIT','POLICY','NONE'] = 'NONE'
    objective: str = ''
    reason: str = ''
    dependencies: list[Box] = Field(default_factory=list)
    affects_conclusion: bool = True

    @model_validator(mode='after')
    def valid_requirement(self):
        if self.necessity != Need.NOT_NEEDED and (not meaningful(self.objective) or not meaningful(self.reason)):
            raise ValueError('Active or uncertain requirement needs an objective and reason')
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError('Duplicate dependencies')
        if self.box in self.dependencies or any(b in (Box.DIRECT, Box.CLARIFICATION) for b in self.dependencies):
            raise ValueError('Invalid dependency')
        return self

class Information(Contract):
    name: str = Field(min_length=1)
    value: str = ''
    origin: Literal['USER','EXTERNAL','INFERRED','ASSUMED','UNKNOWN'] = 'UNKNOWN'
    importance: Literal['CRITICAL','NECESSARY','SUPPORTING','OPTIONAL','IRRELEVANT'] = 'OPTIONAL'
    verification: Literal['USER_STATED','VERIFIED','UNVERIFIED','UNKNOWN','CONFLICTING'] = 'UNKNOWN'
    reason: str = ''
    affected_boxes: list[Box] = Field(default_factory=list)
    decision_impact: Literal['BLOCKING','CONDITIONAL','NONESSENTIAL'] | None = None
    question: str = ''

    @model_validator(mode='after')
    def valid_impact(self):
        if not meaningful(self.name):
            raise ValueError('Information needs a meaningful name')
        if self.decision_impact == 'BLOCKING' and self.importance not in ('CRITICAL','NECESSARY'):
            raise ValueError('Supporting or optional information cannot block execution')
        if self.decision_impact in ('BLOCKING','CONDITIONAL') and not self.reason:
            raise ValueError('Decision impact needs a task-specific reason')
        if self.importance == 'CRITICAL' and self.decision_impact == 'NONESSENTIAL' and not self.reason:
            raise ValueError('Deferring critical information needs an explanation')
        if self.origin in ('ASSUMED','INFERRED','UNKNOWN') and self.verification == 'VERIFIED':
            raise ValueError('An unverified origin cannot be a verified fact')
        if self.verification == 'USER_STATED' and self.origin != 'USER':
            raise ValueError('User-stated information needs USER origin')
        return self

class Analysis(Contract):
    goal: str = Field(min_length=1)
    scope: Literal['IN_SCOPE','OUT_OF_SCOPE','MIXED'] = 'IN_SCOPE'
    constraints: list[str] = Field(default_factory=list)
    information: list[Information] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    boxes: list[Requirement]
    blocking_question: str = ''
    budget_vnd: int | None = Field(default=None, ge=0, strict=True)
    material_risk: bool = False

    @model_validator(mode='after')
    def valid_analysis(self):
        if not meaningful(self.goal):
            raise ValueError('Analysis needs a meaningful goal')
        by = {r.box: r for r in self.boxes}
        if len(self.boxes) != len(Box) or set(by) != set(Box):
            raise ValueError('Expected exactly eight unique boxes')
        def visit(box, stack, done):
            if box in stack:
                raise ValueError('Cyclic dependency')
            if box in done:
                return
            for dependency in by[box].dependencies:
                visit(dependency, stack | {box}, done)
            done.add(box)
        done = set()
        for box in Box:
            visit(box, set(), done)
        if by[Box.CLARIFICATION].necessity == Need.REQUIRED and not self.blocking_question:
            raise ValueError('Required clarification needs a blocking question')
        if self.blocking_question and not actionable_question(self.blocking_question):
            raise ValueError('Coordinator needs an actionable clarification')
        return self

class Status(str, Enum):
    PENDING='PENDING'; RUNNING='RUNNING'; COMPLETED='COMPLETED'; WAITING='WAITING'
    SKIPPED='SKIPPED'; FAILED='FAILED'; BLOCKED='BLOCKED'; PARTIAL='PARTIAL'

class Feedback(str, Enum):
    COMPLETED='COMPLETED'; NEED_SUPPORT='NEED_SUPPORT'; NEED_INFORMATION='NEED_INFORMATION'
    NEED_REVISION='NEED_REVISION'; PARTIAL='PARTIAL'; FAILED='FAILED'; BLOCKED='BLOCKED'

class Risk(Contract):
    level: Literal['LOW','MEDIUM','HIGH','UNKNOWN']
    issue: str = Field(min_length=1)
    mitigation: str = ''

    @model_validator(mode='after')
    def valid_issue(self):
        if not meaningful(self.issue):
            raise ValueError('Risk needs a meaningful issue')
        return self

class Cost(Contract):
    item: str = Field(min_length=1)
    amount_vnd: int | None = Field(default=None, ge=0, strict=True)
    basis: Literal['USER_STATED','ESTIMATE','UNKNOWN'] = 'UNKNOWN'
    necessity: Literal['REQUIRED','RECOMMENDED','OPTIONAL','UNNECESSARY'] = 'OPTIONAL'

    @model_validator(mode='after')
    def valid_basis(self):
        if not meaningful(self.item):
            raise ValueError('Cost needs a meaningful item')
        if self.amount_vnd is None and self.basis != 'UNKNOWN':
            raise ValueError('A priced basis needs an amount; missing costs use UNKNOWN')
        return self


class SupportRequest(Contract):
    box: Box
    objective: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    affected_task: Box
    context: str = ''

    @model_validator(mode='after')
    def valid_target(self):
        if not meaningful(self.objective) or not meaningful(self.reason):
            raise ValueError('Support needs an actionable objective and reason')
        if self.box in (Box.DIRECT, Box.CLARIFICATION) or self.box == self.affected_task:
            raise ValueError('Invalid support target')
        return self

class ResearchQuery(Contract):
    need_id: str = Field(min_length=1, max_length=80)
    query: str = Field(min_length=3, max_length=240)
    reason: str = Field(min_length=3)


class ResearchInformationNeed(Contract):
    id: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=3)
    priority: Literal['HIGH', 'MEDIUM', 'LOW']
    external_required: bool


class ResearchPlan(Contract):
    objective: str = Field(min_length=3)
    user_facts: list[str] = Field(default_factory=list)
    relevant_context: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(min_length=1)
    needs: list[ResearchInformationNeed] = Field(min_length=1, max_length=12)
    search_needed: bool
    search_reason: str = Field(min_length=3)
    queries: list[ResearchQuery] = Field(default_factory=list, max_length=8)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def valid_plan(self):
        ids = {n.id for n in self.needs}
        if len(ids) != len(self.needs) or any(q.need_id not in ids for q in self.queries):
            raise ValueError('Research queries require unique existing information needs')
        if self.queries and not self.search_needed:
            raise ValueError('No-search plan cannot request searches')
        if self.search_needed and not self.queries:
            raise ValueError('Search decision needs actionable queries')
        return self


class ResearchEvidence(Contract):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: str | None = None
    excerpt: str = Field(min_length=1)
    query: str | None = None
    published_at: str | None = None
    retrieved_at: str | None = None
    relevance: Literal['UNASSESSED', 'RELEVANT', 'WEAK', 'IRRELEVANT', 'CONFLICTING'] = 'UNASSESSED'
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def public_url(self):
        from urllib.parse import urlsplit
        if self.url:
            parsed = urlsplit(self.url)
            if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError('Evidence URL must be a credential-free HTTP URL')
        return self


class ResearchFinding(Contract):
    claim: str = Field(min_length=3)
    kind: Literal['EXTERNAL', 'USER_FACT', 'BACKGROUND', 'HYPOTHESIS', 'RECOMMENDATION']
    need_ids: list[str] = Field(min_length=1)
    evidence_refs: list[str] = Field(default_factory=list)
    qualification: str = Field(min_length=3)

    @model_validator(mode='after')
    def cited_external_claim(self):
        if self.kind == 'EXTERNAL' and not self.evidence_refs:
            raise ValueError('External findings require evidence')
        return self


class ResearchEvidenceAssessment(Contract):
    evidence_id: str = Field(min_length=1)
    relevance: Literal['RELEVANT', 'WEAK', 'IRRELEVANT', 'CONFLICTING']
    reason: str = Field(min_length=3)
    limitations: list[str] = Field(default_factory=list)


class ResearchReport(Contract):
    objective: str = Field(min_length=3)
    findings: list[ResearchFinding] = Field(default_factory=list)
    evidence_assessments: list[ResearchEvidenceAssessment] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    completion: Literal['COMPLETE', 'PARTIAL', 'BLOCKED']
    confidence: Literal['LOW', 'MODERATE', 'HIGH']
    additional_research_justified: bool
    next_queries: list[ResearchQuery] = Field(default_factory=list, max_length=8)
    downstream_may_proceed: bool
    handoff: str = Field(min_length=3)

    @model_validator(mode='after')
    def honest_completion(self):
        if self.completion == 'COMPLETE' and (self.unknowns or self.unsupported_claims or not self.findings):
            raise ValueError('Complete research cannot have unresolved gaps or unsupported claims')
        if self.next_queries and not self.additional_research_justified:
            raise ValueError('Query refinement needs justification')
        if self.completion == 'BLOCKED' and self.downstream_may_proceed:
            raise ValueError('Blocked research cannot authorize handoff')
        if self.completion != 'COMPLETE' and not (self.unknowns or self.limitations):
            raise ValueError('Incomplete research needs an explanation')
        return self


class StrategyOption(Contract):
    id: str = Field(min_length=1)
    approach: str = Field(min_length=3)
    tradeoffs: list[str] = Field(min_length=1)
    requirements: list[str] = Field(default_factory=list)
    costs: list[Cost] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    feasibility: Literal['FEASIBLE', 'CONDITIONAL', 'INFEASIBLE']
    limitations: list[str] = Field(default_factory=list)


class StrategyPlan(Contract):
    objective: str = Field(min_length=3)
    options: list[StrategyOption] = Field(default_factory=list, max_length=4)
    constraints: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)


class StrategyDecision(Contract):
    selected_option_id: str | None = None
    rationale: str = Field(min_length=3)
    affected_decision: str = Field(min_length=3)


class StrategyAssessment(Contract):
    sufficiency: Literal['SUFFICIENT', 'CONDITIONAL', 'BLOCKING']
    confidence: Literal['LOW', 'MODERATE', 'HIGH']
    issues: list[str] = Field(default_factory=list)
    refinement_justified: bool
    refinement_reason: str = ''
    termination_reason: str = Field(min_length=3)

    @model_validator(mode='after')
    def justified_refinement(self):
        if self.refinement_justified and not meaningful(self.refinement_reason):
            raise ValueError('Refinement requires an actionable reason')
        return self


class StrategySupport(Contract):
    objective: str = Field(min_length=3)
    missing_information: str = Field(min_length=3)
    justification: str = Field(min_length=3)
    affected_decision: str = Field(min_length=3)
    expected_output: str = Field(min_length=3)


class StrategyReport(Contract):
    plan: StrategyPlan
    decision: StrategyDecision
    assessment: StrategyAssessment
    support: list[StrategySupport] = Field(default_factory=list, max_length=1)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    revision_reason: str = ''

    @model_validator(mode='after')
    def selected_option_exists(self):
        ids = [o.id for o in self.plan.options]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate option IDs')
        selected = self.decision.selected_option_id
        if selected is not None:
            option = next((o for o in self.plan.options if o.id == selected), None)
            if option is None or option.feasibility == 'INFEASIBLE':
                raise ValueError('Select an available, non-infeasible option')
        if self.assessment.sufficiency == 'SUFFICIENT' and (selected is None or self.plan.unknowns or self.assessment.issues):
            raise ValueError('Sufficient strategy needs a selection without unresolved gaps')
        if self.support and self.assessment.sufficiency == 'SUFFICIENT':
            raise ValueError('Support request contradicts sufficiency')
        return self


class ReviewIssue(Contract):
    id: str = Field(min_length=1)
    category: Literal['FINANCIAL', 'OPERATIONAL', 'BRAND', 'EVIDENCE', 'CONSTRAINT']
    severity: Literal['LOW', 'MEDIUM', 'HIGH']
    likelihood: Literal['UNKNOWN', 'LOW', 'MODERATE', 'HIGH']
    impact: str = Field(min_length=3)
    affected_agent: Box
    proposal_element: str = Field(min_length=3)
    supporting_facts: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    correction: str = Field(min_length=3)
    constraints: list[str] = Field(default_factory=list)
    blocking: bool


class ConstraintAssessment(Contract):
    constraint: str = Field(min_length=3)
    status: Literal['PASS', 'FAIL', 'UNKNOWN']
    explanation: str = Field(min_length=3)


class CostAssessment(Contract):
    currency: Literal['VND'] = 'VND'
    items: list[Cost] = Field(default_factory=list)
    known_total_vnd: int = Field(ge=0, strict=True)
    unknown_items: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    feasibility: Literal['WITHIN_CAP', 'OVER_CAP', 'UNKNOWN']


class RevisionRequest(Contract):
    target: Box
    issue_ids: list[str] = Field(min_length=1)
    required_correction: str = Field(min_length=3)

    @model_validator(mode='after')
    def specialist_target(self):
        if self.target in (Box.DIRECT, Box.CLARIFICATION):
            raise ValueError('Revision must target a specialist proposal')
        return self


class ReviewReport(Contract):
    proposal_id: str = Field(min_length=3)
    issues: list[ReviewIssue] = Field(default_factory=list)
    costs: CostAssessment
    constraints: list[ConstraintAssessment] = Field(default_factory=list)
    verdict: Literal['ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS', 'REVISION_REQUIRED', 'INSUFFICIENT_INFORMATION', 'NOT_RECOMMENDED']
    revision: RevisionRequest | None = None
    missing_information: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    addressed_issue_ids: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def actionable_review(self):
        ids=[i.id for i in self.issues]
        if len(ids)!=len(set(ids)):
            raise ValueError('Duplicate review issues')
        if self.verdict=='REVISION_REQUIRED':
            if self.revision is None or not set(self.revision.issue_ids)<=set(ids):
                raise ValueError('Revision needs existing issues and actionable correction')
            if not any(i.severity in ('HIGH','MEDIUM') for i in self.issues if i.id in self.revision.issue_ids):
                raise ValueError('Revision requires a material issue')
            if any(i.affected_agent != self.revision.target for i in self.issues if i.id in self.revision.issue_ids):
                raise ValueError('Revision target must match affected proposal')
        elif self.revision is not None:
            raise ValueError('Revision contradicts verdict')
        if self.verdict=='ACCEPTABLE' and (self.missing_information or self.unsupported_claims or
                any(i.blocking for i in self.issues) or self.costs.feasibility!='WITHIN_CAP'):
            raise ValueError('Unconditional acceptance contradicts unresolved constraints')
        return self


class CreativeClaim(Contract):
    text: str = Field(min_length=3)
    kind: Literal['USER_FACT', 'EXTERNAL', 'HYPOTHESIS', 'PLACEHOLDER']
    fact_name: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    qualification: str = Field(min_length=3)

    @model_validator(mode='after')
    def grounded_claim(self):
        if self.kind=='EXTERNAL' and not self.evidence_refs:
            raise ValueError('External creative claims require evidence')
        if self.kind=='USER_FACT' and not self.fact_name:
            raise ValueError('User fact requires provenance')
        return self


class CreativePlan(Contract):
    objective: str = Field(min_length=3)
    audience: str = Field(min_length=3)
    communication_objective: str = Field(min_length=3)
    tone: str = Field(min_length=3)
    format: str = Field(min_length=3)
    constraints: list[str] = Field(default_factory=list)
    strategy_id: str | None = None
    review_id: str | None = None
    prohibited_claims: list[str] = Field(default_factory=list)


class CreativeDraft(Contract):
    text: str = ''
    image_prompt: str = ''
    claims: list[CreativeClaim] = Field(default_factory=list)
    placeholders: list[str] = Field(default_factory=list)


class CreativeAssessment(Contract):
    aligned: bool
    issues: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    refinement_justified: bool
    refinement_reason: str = ''
    termination_reason: str = Field(min_length=3)

    @model_validator(mode='after')
    def justified_refinement(self):
        if self.refinement_justified and not meaningful(self.refinement_reason):
            raise ValueError('Creative refinement requires reason')
        return self


class CreativeReport(Contract):
    plan: CreativePlan
    draft: CreativeDraft
    assessment: CreativeAssessment
    assumptions: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    revision_reason: str = ''


class AgentResult(Contract):
    status: Feedback = Feedback.COMPLETED
    text: str = ''
    assumptions: list[str] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    costs: list[Cost] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    requested_boxes: list[Box] = Field(default_factory=list)
    revision_target: Box | None = None
    feedback: str = ''
    material_risk: bool = False
    assessment: Literal['ACCEPTABLE','ACCEPTABLE_WITH_CONDITIONS','REVISION_REQUIRED','INSUFFICIENT_INFORMATION','NOT_RECOMMENDED'] | None = None
    image_prompt: str = ''
    artifact_path: str = ''
    support_requests: list[SupportRequest] = Field(default_factory=list)
    reassessment_required: bool = False
    research: ResearchReport | None = None
    strategy: StrategyReport | None = None
    review: ReviewReport | None = None
    creative: CreativeReport | None = None

    @model_validator(mode='after')
    def valid_feedback(self):
        if self.research:
            expected = {'COMPLETE': Feedback.COMPLETED, 'PARTIAL': Feedback.PARTIAL, 'BLOCKED': Feedback.BLOCKED}
            if self.status != expected[self.research.completion]:
                raise ValueError('Agent status contradicts research completion')
            cited = {ref for finding in self.research.findings for ref in finding.evidence_refs}
            if set(self.evidence_refs) != cited:
                raise ValueError('Research handoff references must match finding citations')
        if len({cost.item.casefold() for cost in self.costs}) != len(self.costs):
            raise ValueError('Cost items in one result need distinct names')
        if len(set(self.requested_boxes)) != len(self.requested_boxes):
            raise ValueError('Duplicate requested boxes')
        if len({request.box for request in self.support_requests}) != len(self.support_requests):
            raise ValueError('Duplicate support targets')
        if self.reassessment_required and (self.requested_boxes or self.support_requests):
            raise ValueError('Use concrete support or semantic reassessment, not both')
        if any(b in (Box.DIRECT, Box.CLARIFICATION) for b in self.requested_boxes):
            raise ValueError('Support cannot dispatch direct response or clarification')
        if self.status == Feedback.COMPLETED:
            if not (meaningful(self.text) or self.risks or self.costs or self.assessment or meaningful(self.image_prompt)):
                raise ValueError('Completed result has no deliverable')
            if self.assessment in ('REVISION_REQUIRED','INSUFFICIENT_INFORMATION'):
                raise ValueError('Completed result contradicts assessment')
        if self.assessment and not (meaningful(self.text) or self.risks or self.costs or meaningful(self.feedback)):
            raise ValueError('Assessment needs an explanation or structured findings')
        if self.assessment == 'ACCEPTABLE' and self.status != Feedback.COMPLETED:
            raise ValueError('Unconditional acceptance requires completed assessment')
        if self.status in (Feedback.FAILED, Feedback.BLOCKED) and self.assessment in ('ACCEPTABLE','ACCEPTABLE_WITH_CONDITIONS'):
            raise ValueError('Failure contradicts an acceptable assessment')
        if self.status == Feedback.NEED_SUPPORT:
            if not meaningful(self.feedback) or not (self.requested_boxes or self.support_requests or self.reassessment_required):
                raise ValueError('Support feedback needs a reason and requested work or reassessment')
        elif self.requested_boxes or self.support_requests or self.reassessment_required:
            raise ValueError('Support fields require NEED_SUPPORT')
        if self.status == Feedback.NEED_REVISION:
            if not meaningful(self.feedback) or self.revision_target is None:
                raise ValueError('Revision needs target and actionable feedback')
            if self.revision_target in (Box.DIRECT, Box.CLARIFICATION):
                raise ValueError('Invalid revision target')
            if self.assessment not in (None,'REVISION_REQUIRED'):
                raise ValueError('Revision contradicts assessment')
        elif self.revision_target is not None or self.assessment == 'REVISION_REQUIRED':
            raise ValueError('Revision fields require NEED_REVISION')
        if self.status == Feedback.NEED_INFORMATION and not meaningful(self.feedback):
            raise ValueError('Missing-information feedback needs a question')
        if self.status in (Feedback.FAILED, Feedback.BLOCKED) and not (meaningful(self.text) or meaningful(self.feedback)):
            raise ValueError('Failed or blocked result needs an explanation')
        return self


class BudgetAssessment(Contract):
    cap_vnd: int | None = None
    known_total_vnd: int = 0
    user_stated_total_vnd: int = 0
    estimated_total_vnd: int = 0
    unknown_items: list[str] = Field(default_factory=list)
    feasibility: Literal['WITHIN_CAP','OVER_CAP','UNKNOWN'] = 'UNKNOWN'


class FeedbackRecord(Contract):
    requester: str
    affected_boxes: list[Box]
    result: AgentResult

class Event(BaseModel):
    step: int
    kind: str
    agent: str = 'system'
    detail: str = ''

class State(BaseModel):
    session_id: str
    query: str
    analysis: Analysis | None = None
    statuses: dict[Box, Status] = Field(default_factory=dict)
    results: dict[Box, AgentResult] = Field(default_factory=dict)
    evidence: dict[str, dict[str, str]] = Field(default_factory=dict)
    research_evidence: dict[str, ResearchEvidence] = Field(default_factory=dict)
    research_plans: list[ResearchPlan] = Field(default_factory=list)
    events: list[Event] = Field(default_factory=list)
    history: list[dict[str,str]] = Field(default_factory=list)
    counters: dict[str,int] = Field(default_factory=dict)
    response: str = ''
    outcome: Literal['RUNNING','COMPLETE','PARTIAL','WAITING','BLOCKED'] = 'RUNNING'
    mode: str = 'mock'
    conditional_reasons: list[str] = Field(default_factory=list)
    financial: BudgetAssessment | None = None
    feedback_records: list[FeedbackRecord] = Field(default_factory=list)
    support_context: dict[Box, list[dict[str,str]]] = Field(default_factory=dict)
    revision_context: dict[Box, list[dict]] = Field(default_factory=dict)
    evidence_provenance: dict[str, str] = Field(default_factory=dict)
    telemetry: dict = Field(default_factory=dict)
    termination_reason: str = ''
    supervisor_mode: bool = False
    coordinator_decision: dict | None = None
    canonical_plan: dict | None = None
    supervisor_inputs: dict[str, str] = Field(default_factory=dict)
    evidence_required: list[str] = Field(default_factory=list)
    review_target: str = ''
    unreviewed_targets: list[str] = Field(default_factory=list)
    user_proposal: AgentResult | None = None
    support_previous: dict[Box, AgentResult] = Field(default_factory=dict)
    # CaféCrew product rules only (Engine(product_rules=True)); empty otherwise.
    product: dict = Field(default_factory=dict)


class SpecialistContext(Contract):
    goal: str
    tasks: list[Requirement]
    constraints: list[str] = Field(default_factory=list)
    information: list[Information] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    budget_vnd: int | None = Field(default=None, ge=0, strict=True)
    prior_results: dict[str, AgentResult] = Field(default_factory=dict)
    evidence: dict[str, dict[str, str]] = Field(default_factory=dict)
    feedback: str = ''
    conditions: list[str] = Field(default_factory=list)
    financial_context: BudgetAssessment | None = None
    support_context: list[dict[str, str]] = Field(default_factory=list)
    revision_context: list[dict] = Field(default_factory=list)
    proposal_id: str | None = None
    strategy_id: str | None = None
    review_id: str | None = None


class StrategyContext(SpecialistContext):
    pass


class ReviewContext(SpecialistContext):
    pass


class CreativeContext(SpecialistContext):
    pass
