from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator


def meaningful(text):
    return (any(char.isalnum() for char in text) and
            text.casefold().strip() not in {'n/a', 'na', 'none', 'null', 'ok', 'unknown'})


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

    @model_validator(mode='after')
    def valid_feedback(self):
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
