"""Explicit opt-in experiment policy; defaults preserve normal bounded-agentic routing."""
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .models import Information


class ExecutionPolicy(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    research_refinement: bool = True
    cross_agent_feedback: bool = True
    dynamic_support: bool = True


class ExecutionContext(BaseModel):
    model_config = ConfigDict(extra='forbid')
    facts: list[Information] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    budget_vnd: int | None = Field(default=None, ge=0, strict=True)
    evidence: dict[str, dict[str, str]] = Field(default_factory=dict)

    @model_validator(mode='after')
    def public_evidence(self):
        from urllib.parse import urlsplit
        from .policy import redact
        for row in self.evidence.values():
            url=row.get('url','')
            if url:
                parsed=urlsplit(url)
                if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or redact(url)!=url:
                    raise ValueError('Context evidence must use credential-free public source locators')
        return self


class ExecutionControls(BaseModel):
    """Per-turn caps. Deadline is cooperative; an in-flight transport cannot be cancelled."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    max_provider_requests: int = Field(default=48, ge=0, strict=True)
    max_completion_tokens: int = Field(default=4000, gt=0, strict=True)
    min_request_interval_seconds: float = Field(default=0, ge=0, allow_inf_nan=False, strict=True)
    deadline_seconds: float = Field(default=180, ge=0, allow_inf_nan=False, strict=True)
    max_context_chars: int = Field(default=48000, gt=0, strict=True)
    carry_evidence_records: int = Field(default=6, ge=0, le=12, strict=True)
    carry_evidence_chars: int = Field(default=6000, ge=0, strict=True)
