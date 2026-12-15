from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from marketing_team.models import AgentResult, Analysis
from marketing_team.runtime import ExecutionContext


class Closed(BaseModel):
    model_config=ConfigDict(extra='forbid')


class ExperimentBudget(Closed):
    # No live defaults: a complete, explicit resource decision is required.
    max_requests: int = Field(ge=0, strict=True)
    max_logical_calls: int = Field(ge=0, strict=True)
    max_repairs: int = Field(ge=0, strict=True)
    max_completion_tokens: int = Field(gt=0, strict=True)
    max_input_tokens_per_request: int = Field(gt=0, strict=True)
    max_total_tokens: int | None = Field(ge=0, strict=True)
    requests_per_minute: int = Field(gt=0, strict=True)
    tokens_per_minute: int | None = Field(gt=0, strict=True)
    requests_per_day: int | None = Field(gt=0, strict=True)
    min_interval_seconds: float = Field(ge=0, allow_inf_nan=False)
    max_search_requests: int = Field(ge=0, strict=True)
    max_image_requests: int = Field(ge=0, strict=True)
    max_case_seconds: float = Field(gt=0, allow_inf_nan=False)
    max_experiment_seconds: float = Field(gt=0, allow_inf_nan=False)
    max_consecutive_failures: int = Field(gt=0, strict=True)
    max_transport_retries: int = Field(ge=0, le=3, strict=True)
    max_backoff_seconds: float = Field(ge=0, allow_inf_nan=False)


class GenerationSettings(Closed):
    temperature: float | None = Field(default=None, ge=0, le=2, allow_inf_nan=False)
    seed: int | None = Field(default=None, strict=True)


class LiveCase(Closed):
    id: str
    split: Literal['dev','held_out']
    agent: Literal['coordinator','research','strategy','risk_cost','creative']
    query: str
    context: ExecutionContext = Field(default_factory=ExecutionContext)
    history: list[dict[str,str]] = Field(default_factory=list)
    previous_analysis: Analysis | None = None
    upstream: dict[str,AgentResult] = Field(default_factory=dict)
    feedback: str = ''
    expected: dict = Field(default_factory=dict)
    rubric: list[str] = Field(default_factory=list)

    def runtime_input(self):
        return self.model_dump(mode='json',exclude={'id','split','agent','expected','rubric'})


class RunSettings(Closed):
    suite: Literal['coordinator','research','strategy','risk_cost','creative','specialists','system']
    provider: Literal['mock','groq','openai','gemini'] = 'mock'
    model: str = 'offline-script'
    interface_version: Literal['legacy','role-decision-v1','supervisor-v2'] = 'legacy'
    research_plan_schema_mode: Literal['strict','best-effort'] = 'strict'
    groq_compatibility: Literal['strict','shared-best-effort'] = 'strict'
    strategy_prompt: Literal['baseline','contract-v2'] = 'baseline'
    risk_cost_prompt: Literal['baseline','context-v2'] = 'baseline'
    creative_prompt: Literal['baseline','contract-v2','contract-v3'] = 'baseline'
    configurations: list[Literal['single','static','agentic']] = Field(default_factory=lambda:['agentic'])
    protocol: Literal['matched','natural'] = 'matched'
    ablations: list[Literal['research_refinement','cross_agent_feedback','dynamic_support']] = Field(default_factory=list)
    repetitions: int = Field(default=1, ge=1, le=100, strict=True)
    generation: GenerationSettings = Field(default_factory=GenerationSettings)
    allow_external_search: bool = False
    allow_external_images: bool = False
    image_model: str = 'gpt-image-1'
    quota_scope: str = 'local-default'
    per_case_requests: int | None = Field(default=None, gt=0, strict=True)
    per_case_logical_calls: int | None = Field(default=None, gt=0, strict=True)

    @property
    def resolved_schema_modes(self):
        shared=self.groq_compatibility=='shared-best-effort'
        modes = {'Analysis':'strict',
                'ResearchPlan':'best-effort' if shared else self.research_plan_schema_mode,
                'ResearchReport':'strict','AgentResult':'best-effort' if shared else 'strict',
                'other_schemas':'strict'}
        if self.interface_version == 'supervisor-v2':
            modes['CoordinatorDecisionV2']='strict'
        if self.interface_version in ('role-decision-v1','supervisor-v2'):
            modes.update({name:'best-effort' if shared else 'strict' for name in
                          ('StrategyDecisionV1','RiskDecisionV1','CreativeDecisionV1')})
        if self.provider == 'gemini':
            return dict.fromkeys(modes, 'json-object-local-validation')
        return modes

    @model_validator(mode='after')
    def unique_experimental_conditions(self):
        if self.interface_version == 'supervisor-v2' and self.suite != 'system':
            raise ValueError('Supervisor interface requires the system lifecycle; use historical isolated suites explicitly')
        if self.interface_version in ('role-decision-v1','supervisor-v2'):
            if self.provider == 'mock' or self.suite not in ('strategy','risk_cost','creative','specialists','system'):
                raise ValueError('Role decisions require a production specialist-capable boundary')
            if any(v != 'baseline' for v in (self.strategy_prompt,self.risk_cost_prompt,self.creative_prompt)):
                raise ValueError('Legacy prompt candidates cannot be mixed with role-decision-v1')
        if self.creative_prompt!='baseline' and (self.provider=='mock' or self.suite not in ('creative','specialists','system')):
            raise ValueError('Creative prompt candidate requires a live Creative-capable evaluation')
        if self.risk_cost_prompt!='baseline' and (self.provider=='mock' or self.suite not in ('risk_cost','specialists','system')):
            raise ValueError('Risk & Cost prompt candidate requires a live review-capable evaluation')
        if self.strategy_prompt!='baseline' and (self.provider=='mock' or self.suite not in ('strategy','specialists','system')):
            raise ValueError('Strategy prompt candidate requires a live Strategy-capable evaluation')
        if self.groq_compatibility=='shared-best-effort' and self.provider!='groq':
            raise ValueError('Shared Groq compatibility requires Groq')
        if self.groq_compatibility=='strict' and self.research_plan_schema_mode == 'best-effort' and (self.provider != 'groq' or self.suite != 'research'):
            raise ValueError('ResearchPlan best-effort candidate requires isolated Groq Research evaluation')
        if len(self.configurations)!=len(set(self.configurations)) or len(self.ablations)!=len(set(self.ablations)):
            raise ValueError('Duplicate experimental conditions')
        return self
