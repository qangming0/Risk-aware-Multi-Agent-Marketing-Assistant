from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field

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

class Requirement(BaseModel):
    box: Box
    necessity: Need = Need.NOT_NEEDED
    origin: Literal['EXPLICIT','IMPLICIT','POLICY','NONE'] = 'NONE'
    objective: str = ''
    reason: str = ''
    dependencies: list[Box] = Field(default_factory=list)

class Information(BaseModel):
    name: str
    value: str = ''
    origin: Literal['USER','EXTERNAL','INFERRED','ASSUMED','UNKNOWN'] = 'UNKNOWN'
    importance: Literal['CRITICAL','NECESSARY','SUPPORTING','OPTIONAL','IRRELEVANT'] = 'OPTIONAL'
    verification: Literal['USER_STATED','VERIFIED','UNVERIFIED','UNKNOWN','CONFLICTING'] = 'UNKNOWN'
    reason: str = ''

class Analysis(BaseModel):
    goal: str
    scope: Literal['IN_SCOPE','OUT_OF_SCOPE','MIXED'] = 'IN_SCOPE'
    constraints: list[str] = Field(default_factory=list)
    information: list[Information] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    boxes: list[Requirement]
    blocking_question: str = ''
    budget_vnd: int | None = Field(default=None, ge=0)
    material_risk: bool = False

class Status(str, Enum):
    PENDING='PENDING'; RUNNING='RUNNING'; COMPLETED='COMPLETED'; WAITING='WAITING'
    SKIPPED='SKIPPED'; FAILED='FAILED'; BLOCKED='BLOCKED'; PARTIAL='PARTIAL'

class Feedback(str, Enum):
    COMPLETED='COMPLETED'; NEED_SUPPORT='NEED_SUPPORT'; NEED_INFORMATION='NEED_INFORMATION'
    NEED_REVISION='NEED_REVISION'; PARTIAL='PARTIAL'; FAILED='FAILED'; BLOCKED='BLOCKED'

class Risk(BaseModel):
    level: Literal['LOW','MEDIUM','HIGH','UNKNOWN']
    issue: str
    mitigation: str = ''

class Cost(BaseModel):
    item: str
    amount_vnd: int | None = Field(default=None, ge=0)
    basis: Literal['USER_STATED','ESTIMATE','UNKNOWN'] = 'UNKNOWN'
    necessity: Literal['REQUIRED','RECOMMENDED','OPTIONAL','UNNECESSARY'] = 'OPTIONAL'

class AgentResult(BaseModel):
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
