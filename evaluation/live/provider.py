"""Observed transport adapter using existing production wire contracts, never fixture decisions."""
import json
import time
from marketing_team.models import AGENTS,Box
from marketing_team.providers import LiveProvider,ProviderError,CallBudgetExceeded
from .quota import QuotaStop
from .security import content_only,ROOT


class ExperimentProvider(LiveProvider):
    def __init__(self,settings,controller,evidence=None):
        if settings.interface_version=='supervisor-v2' and controller.budget.max_transport_retries:
            raise ValueError('Supervisor execution does not permit transport retries')
        super().__init__(provider=settings.provider,max_api_calls=controller.budget.max_requests,
                         max_completion_tokens=controller.budget.max_completion_tokens)
        self.model=settings.model;self.settings=settings;self.controller=controller
        self.interface_version=settings.interface_version
        # Historical legacy experiments retain their original post-provider guards.
        # Modern app LiveProvider binds legacy context; role-decision-v1 is always bound.
        self.bind_legacy_context=False
        self.research_plan_schema_mode=settings.research_plan_schema_mode
        self.schema_modes=settings.resolved_schema_modes
        # Experiments pin strict wire mode; a legacy application environment flag cannot
        # silently change schema conditions between runs/resumes.
        self.schema_enforcement=True
        self.image_model=settings.image_model
        self.local_evidence=evidence or {};self.request_ids={}
        # Search is local fixture-backed unless explicitly authorized as external.
        self.search_key=self.search_key if settings.allow_external_search else 'LOCAL_EVIDENCE_ONLY'

    def structured(self,instructions,payload,schema):
        tasks=payload.get('tasks',[])
        agent=AGENTS.get(Box(tasks[0]['box']),'coordinator') if tasks else (
            'research' if schema.__name__.startswith('Research') else 'single' if schema.__name__=='SingleDecision' else 'coordinator')
        start=len(self.call_records)
        if agent=='strategy' and self.settings.strategy_prompt=='contract-v2':
            instructions += '\n' + (ROOT/'marketing_team/prompts/strategy_contract_v2.txt').read_text()
        if agent=='risk_cost' and self.settings.risk_cost_prompt=='context-v2':
            instructions += '\n' + (ROOT/'marketing_team/prompts/risk_cost_context_v2.txt').read_text()
        if agent=='creative' and self.settings.creative_prompt in ('contract-v2','contract-v3'):
            instructions += '\n' + (ROOT/'marketing_team/prompts/creative_contract_v2.txt').read_text()
            if self.settings.creative_prompt=='contract-v3':
                instructions += '\n' + (ROOT/'marketing_team/prompts/creative_contract_v3.txt').read_text()
        try:
            self.controller.logical(agent)
            return super().structured(instructions,payload,schema)
        except QuotaStop as exc:
            self.stopped=exc
            raise
        finally:
            # Validation occurs after _completion returns; retain that actual final state.
            for index in range(start,len(self.call_records)):
                record=self.call_records[index]
                if index in self.request_ids:
                    self.controller.finish(self.request_ids[index],record,validation_only=True)
            self.controller.structured_result(self.call_records[start:])

    def _completion(self,payload,attempt,schema_name):
        payload={**payload,**self.settings.generation.model_dump(exclude_none=True)}
        retries=0
        while True:
            if self.stopped is not None:raise self.stopped
            if self.max_api_calls is not None and len(self.call_records)>=self.max_api_calls:
                raise CallBudgetExceeded('Per-call/turn provider cap')
            # UTF-8 bytes + framing allowance is a conservative estimate, not tokenizer usage.
            estimate=len(json.dumps(payload,ensure_ascii=False).encode())+512
            request_id=self.controller.reserve(repair=attempt>0,input_estimate=estimate,
                retry_reason='bounded_transport_retry' if retries else 'structured_repair' if attempt else None)
            index=len(self.call_records)
            response=None;error=None
            try:
                response,record=super()._completion(payload,attempt,schema_name)
                self.request_ids[index]=request_id
                return response,record
            except ProviderError as exc:
                error=exc
                self.request_ids[index]=request_id
            finally:
                if len(self.call_records)>index:
                    self.controller.finish(request_id,self.call_records[index],content_only(response) if response else None)
            retryable=error.category in ('rate_limit','network','server')
            if not retryable or retries>=self.controller.budget.max_transport_retries:raise error
            delay=error.retry_after if error.retry_after is not None else min(2**retries,self.controller.budget.max_backoff_seconds)
            # Never shorten Retry-After to squeeze into a run.
            if delay>self.controller.budget.max_backoff_seconds:raise error
            self.controller.pause(delay)
            self.controller.deadlines()
            self.stopped=None
            retries+=1

    def search(self,query):
        return self.search_limited(query,3)

    def search_limited(self,query,max_results):
        self.controller.deadlines()
        if not self.settings.allow_external_search:
            return [{'title':r.get('title','LOCAL FIXTURE'),'url':r.get('url',''),
                     'snippet':r.get('snippet',''),'published_at':r.get('published_at')} for r in self.local_evidence.values()][:max_results]
        request_id=self.controller.reserve(kind='search')
        start=time.perf_counter();record={'outcome':'provider_error','response_received':False}
        try:
            rows=super().search_limited(query,max_results)
            record.update(outcome='valid',response_received=True);return rows
        except ProviderError as exc:
            record['diagnostic']=exc.diagnostic();raise
        finally:
            record['latency_ms']=(time.perf_counter()-start)*1000
            self.controller.finish(request_id,record)

    def image(self,prompt,folder):
        if not self.settings.allow_external_images or self.name!='openai':
            raise ProviderError('External image execution is disabled/unsupported',category='unsupported_capability')
        request_id=self.controller.reserve(kind='image',model_override=self.image_model);start=time.perf_counter()
        record={'outcome':'provider_error','response_received':False}
        try:
            path=super().image(prompt,folder);record.update(outcome='valid',response_received=True);return path
        except ProviderError as exc:
            record['diagnostic']=exc.diagnostic();raise
        finally:
            record['latency_ms']=(time.perf_counter()-start)*1000
            self.controller.finish(request_id,record)
