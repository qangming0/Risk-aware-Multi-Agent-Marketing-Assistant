"""Unified per-turn observable accounting, without inventing absent provider usage."""
from contextlib import contextmanager
import json
import time
from .providers import CallBudgetExceeded
from .policy import clean


class ResourceLedger:
    def __init__(self, controls, limits):
        self.controls=controls;self.limits=limits
        self.started=time.monotonic()
        self.logical=0;self.records=[]
        self.physical_observed=False
        self.termination=''

    def check_deadline(self):
        if time.monotonic()-self.started>=self.controls.deadline_seconds:
            self.termination='deadline'
            raise CallBudgetExceeded('Cooperative deadline exhausted')

    def logical_call(self,payload):
        self.check_deadline()
        if self.logical>=self.limits['llm']:
            self.termination='logical_request_budget'
            raise CallBudgetExceeded('Global logical request limit')
        if len(json.dumps(payload,ensure_ascii=False,default=str))>self.controls.max_context_chars:
            self.termination='context_budget'
            raise CallBudgetExceeded('Context too large; constraints are not silently truncated')
        self.logical+=1

    @contextmanager
    def provider_call(self,provider):
        records=getattr(provider,'call_records',None)
        if records is None:
            # No physical transport exists for Mock/script adapters; do not invent its usage.
            yield
            return
        self.physical_observed=True
        remaining=self.controls.max_provider_requests-len(self.records)
        if remaining<=0:
            self.termination='provider_request_budget'
            raise CallBudgetExceeded('Global physical request limit')
        start=len(records)
        old_cap=provider.max_api_calls
        old_tokens=provider.max_completion_tokens
        old_pacing=provider.min_request_interval_seconds
        provider.max_api_calls=min(old_cap,start+remaining) if old_cap is not None else start+remaining
        provider.max_completion_tokens=min(old_tokens,self.controls.max_completion_tokens) if old_tokens else self.controls.max_completion_tokens
        provider.min_request_interval_seconds=max(old_pacing,self.controls.min_request_interval_seconds)
        try:
            yield
        finally:
            self.records.extend(clean(records[start:]))
            provider.max_api_calls=old_cap
            provider.max_completion_tokens=old_tokens
            provider.min_request_interval_seconds=old_pacing

    def snapshot(self,state):
        records=self.records
        usage=[r['usage'] for r in records if r.get('usage')]
        tokens={k:sum(u[k] for u in usage) for k in ('prompt_tokens','completion_tokens','total_tokens')} if usage else None
        kinds=[e.kind for e in state.events]
        return {'logical_llm_invocations':self.logical,
                'provider_attempts':len(records) if self.physical_observed else None,
                'repair_attempts':sum(r.get('attempt',1)>1 for r in records) if self.physical_observed else None,
                'provider_records':records,'reported_tokens':tokens,
                'usage_complete':bool(records) and len(usage)==len(records),
                'api_cost':None,'campaign_costs_separate':True,
                'search_attempts':state.counters.get('search',0),'image_attempts':state.counters.get('image',0),
                'agent_invocations':state.counters.get('agent',0),
                'research_iterations':kinds.count('RESEARCH_EVIDENCE'),
                'strategy_refinement_rounds':sum(e.kind=='SPECIALIST_REFINEMENT' and e.agent=='strategy' for e in state.events),
                'review_rounds':state.counters.get('review',0),
                'creative_refinement_rounds':sum(e.kind=='SPECIALIST_REFINEMENT' and e.agent=='creative' for e in state.events),
                'support_reroutes':kinds.count('REROUTE'),'revision_rounds':kinds.count('REVISION'),
                'failure_events':sum(k.endswith('FAILED') for k in kinds),
                'duration_ms':round((time.monotonic()-self.started)*1000,3),
                'termination_reason':self.termination or state.outcome,
                'controls':self.controls.model_dump(mode='json')}
