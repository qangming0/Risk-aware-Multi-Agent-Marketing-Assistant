from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from marketing_team.models import Cost, Information
from marketing_team.runtime import ExecutionContext, ExecutionPolicy, ExecutionControls


class Record(BaseModel):
    model_config = ConfigDict(extra='forbid')


class SystemEvaluationCase(Record):
    id: str
    split: Literal['dev', 'held_out']
    user_input: str
    history: list[dict[str, str]] = Field(default_factory=list)
    context: ExecutionContext = Field(default_factory=ExecutionContext)
    # These fields are evaluator-only; runtime_input() is the only prompt boundary.
    fixture: str
    expected: dict = Field(default_factory=dict)
    rubric: list[str] = Field(default_factory=list)
    resource_limits: dict[str, int] = Field(default_factory=dict)

    def runtime_input(self):
        return {'query':self.user_input, 'history':self.history, 'context':self.context.model_dump(mode='json')}


class SystemEvaluationConfig(Record):
    architecture: Literal['single', 'static', 'agentic'] = 'agentic'
    protocol: Literal['matched', 'natural'] = 'matched'
    provider: Literal['mock','groq','openai','gemini'] = 'mock'
    coordinator_interface: Literal['guided-v2','supervisor-v2'] = 'guided-v2'
    policy: ExecutionPolicy = Field(default_factory=ExecutionPolicy)
    limits: dict[str, int] = Field(default_factory=dict)
    controls: ExecutionControls = Field(default_factory=ExecutionControls)


class SemanticReview(Record):
    reviewer: str | None = None
    intent_alignment: int | None = Field(default=None, ge=0, le=2)
    factual_grounding: int | None = Field(default=None, ge=0, le=2)
    evidence_relevance: int | None = Field(default=None, ge=0, le=2)
    decision_quality: int | None = Field(default=None, ge=0, le=2)
    strategy_feasibility: int | None = Field(default=None, ge=0, le=2)
    assumption_quality: int | None = Field(default=None, ge=0, le=2)
    budget_realism: int | None = Field(default=None, ge=0, le=2)
    risk_coverage: int | None = Field(default=None, ge=0, le=2)
    creative_alignment: int | None = Field(default=None, ge=0, le=2)
    usefulness: int | None = Field(default=None, ge=0, le=2)
    notes: str = ''


class SystemAnswer(Record):
    outcome: Literal['COMPLETE', 'PARTIAL', 'WAITING', 'BLOCKED']
    text: str
    assumptions: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    costs: list[Cost] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class SingleDecision(Record):
    answer: SystemAnswer
    search_queries: list[str] = Field(default_factory=list, max_length=3)
    image_prompt: str = ''


class ExecutionTelemetry(Record):
    logical_llm_invocations: int = 0
    provider_attempts: int | None = None
    repairs: int | None = None
    search_attempts: int = 0
    image_attempts: int = 0
    agent_invocations: int = 0
    delegations: int = 0
    support_reroutes: int = 0
    research_refinements: int = 0
    revisions: int = 0
    duration_ms: float = 0
    tokens: dict | None = None
    termination_reason: str = ''
    failures: int = 0


class EvaluationMetrics(Record):
    common: dict[str, bool | None] = Field(default_factory=dict)
    mechanisms: dict[str, int | bool] = Field(default_factory=dict)


class SystemEvaluationResult(Record):
    case_id: str
    config: SystemEvaluationConfig
    answer: SystemAnswer
    metrics: EvaluationMetrics
    telemetry: ExecutionTelemetry
    semantic_review: SemanticReview = Field(default_factory=SemanticReview)
    events: list[dict] = Field(default_factory=list)
