"""Explicitly gated Tavily-only diagnostic. No LLM, image, retries or automatic resume.

Dry-run never constructs a transport or opens a writable usage ledger. The caller
must separately obtain approval for the exact source, plan, budget, ledger and ID.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from marketing_team.external_tools import TavilySearch, public_query
from marketing_team.providers import ProviderError
from .models import ExperimentBudget
from .quota import UsageLedger, QuotaController, QuotaStop
from .security import ROOT, digest, sanitize
from .runner import _acquire_run_lock, _release_run_lock


def raw_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_files():
    paths=[*sorted((ROOT/'marketing_team').glob('*.py')),
           *sorted((ROOT/'marketing_team/prompts').glob('*.txt')),
           *sorted((ROOT/'evaluation/live').glob('*.py'))]
    return {p.relative_to(ROOT).as_posix():raw_hash(p) for p in paths}


class SearchQuery(BaseModel):
    model_config=ConfigDict(extra='forbid', frozen=True)
    id: str = Field(pattern=r'^[a-z][a-z0-9-]{0,39}$')
    query: str
    purpose: str = Field(min_length=10, max_length=500)

    @model_validator(mode='after')
    def public_only(self):
        if public_query(self.query)!=self.query:
            raise ValueError('Use an already normalized public query')
        return self


class SearchPlan(BaseModel):
    model_config=ConfigDict(extra='forbid', frozen=True)
    version: Literal['phase-05b-search-v1']
    provider: Literal['tavily']
    source_commit: str = Field(pattern=r'^[a-f0-9]{40}$')
    source_sha256: dict[str,str]
    budget: ExperimentBudget
    queries: list[SearchQuery] = Field(min_length=1,max_length=2)
    second_query_policy: Literal['only_if_first_returns_no_valid_sources']
    authorization_id: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9._-]{0,79}$')
    ledger_path: str
    ledger_sha256_before: str | None
    quota_scope: str = Field(min_length=1,max_length=80)
    output_dir: str
    max_results: int = Field(ge=1,le=4,strict=True)

    @model_validator(mode='after')
    def search_only(self):
        b=self.budget
        if (b.max_requests>2 or b.max_search_requests>2 or b.max_search_requests>b.max_requests or
                any((b.max_logical_calls,b.max_repairs,b.max_image_requests,b.max_transport_retries)) or
                b.max_total_tokens!=0):
            raise ValueError('Search-only pilot allows at most two HTTP searches and no LLM/images/repairs/retries')
        if len({q.id for q in self.queries})!=len(self.queries) or len({q.query for q in self.queries})!=len(self.queries):
            raise ValueError('Queries must have distinct identities and purposes')
        for path in (self.ledger_path,self.output_dir):
            if not Path(path).is_absolute():raise ValueError('Ledger and output must be explicit absolute paths')
        if sanitize(self.quota_scope)!=self.quota_scope:
            raise ValueError('Use a public local quota scope')
        if not self.source_sha256 or any(not re.fullmatch(r'[a-f0-9]{64}',v) for v in self.source_sha256.values()):
            raise ValueError('Pin actual raw source and prompt hashes')
        return self


def source_status(plan, require_clean):
    head=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    status=subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain=v1','--untracked-files=all'],text=True)
    if head!=plan.source_commit or source_files()!=plan.source_sha256:
        raise ValueError('Approved source identity mismatch')
    if require_clean and status.strip():raise ValueError('Approved live source must be clean')
    return {'git_head':head,'dirty':bool(status.strip()),'source_sha256':plan.source_sha256}


def dry_plan(plan):
    identity=source_status(plan,require_clean=False)
    return {'mode':'DRY_RUN','external_requests':0,'ledger_mutations':0,
            'plan_sha256':digest(plan.model_dump(mode='json')),
            'budget_sha256':digest(plan.budget.model_dump(mode='json')),
            'source':identity,'plan':plan.model_dump(mode='json'),
            'live_ready_source':not identity['dirty'],
            'credential_present':bool(os.getenv('TAVILY_API_KEY','').strip()),
            'credential_access_verified':False,'account_wide_quota':'UNKNOWN',
            'billing_cost':None,'note':'Exact plan still requires explicit user approval; dry-run is not authorization.'}


def write_new(path,data):
    with Path(path).open('x',encoding='utf-8') as f:
        f.write(json.dumps(sanitize(data),ensure_ascii=False,indent=2)+'\n')


def execute(plan, *, approval_plan_sha, approval_budget_sha, authorization_id, opt_in, output):
    if not opt_in or authorization_id!=plan.authorization_id:
        raise ValueError('Explicit search authorization and exact public authorization ID required')
    if approval_plan_sha!=digest(plan.model_dump(mode='json')) or approval_budget_sha!=digest(plan.budget.model_dump(mode='json')):
        raise ValueError('Approved plan/budget identity mismatch')
    source_status(plan,require_clean=True)
    key=os.getenv('TAVILY_API_KEY','').strip()
    if not key:raise ValueError('Missing TAVILY_API_KEY; credential presence is not provider access')
    ledger_path=Path(plan.ledger_path)
    observed=raw_hash(ledger_path) if ledger_path.is_file() else None
    if observed!=plan.ledger_sha256_before:raise ValueError('Ledger changed since plan approval; review accounting, never reset it')
    output=Path(output).resolve()
    if str(output)!=str(Path(plan.output_dir).resolve()):raise ValueError('Output differs from the approved execution identity')
    output.mkdir(parents=True,exist_ok=False)
    lock=(output/'run.lock').open('a+b');_acquire_run_lock(lock)
    ledger=None;controller=None;results=[];stop='not_started';experiment=uuid.uuid4().hex
    try:
        ledger=UsageLedger(ledger_path)
        controller=QuotaController(ledger,experiment,plan.budget,'tavily',None,plan.quota_scope)
        ledger.register(experiment,digest(plan.model_dump(mode='json')),controller.clock())
        ledger.bind_authorization(experiment,digest(authorization_id))
        write_new(output/'experiment.json',{'experiment_id':experiment,'authorization_id':authorization_id,
            'plan_sha256':approval_plan_sha,'budget_sha256':approval_budget_sha,'plan':plan.model_dump(mode='json'),
            'source':source_status(plan,True),'ledger_path':str(ledger_path),'created_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
        search=TavilySearch(key)
        for query in plan.queries:
            source_status(plan,True)
            controller.case_context(query.id,query.id);controller.agent='search-only-probe'
            try:request=controller.reserve(kind='search')
            except QuotaStop:
                stop='resource_stop_before_transport';break
            start=time.perf_counter();record={'outcome':'interrupted','response_received':False,'diagnostic':{'category':'interrupted'}}
            rows=[];failed=False
            try:
                rows=search.search_limited(query.query,plan.max_results)
                record={'outcome':'valid','response_received':True}
            except ProviderError as exc:
                failed=True;record={'outcome':'provider_error','response_received':search.last_response_received,'diagnostic':exc.diagnostic()}
                stop='tool_failure:'+exc.category
            except Exception:
                failed=True;record={'outcome':'internal_error','response_received':search.last_response_received,'diagnostic':{'category':'internal'}}
                stop='internal_error_no_retry'
            finally:
                record['latency_ms']=round((time.perf_counter()-start)*1000,3)
                controller.finish(request,record)
                # Publish an attempt before considering any further request.
                item={'query':query.model_dump(),'request_id':request,'record':record,'metadata':search.metadata,
                      'results':rows,'evidence_scope':'Actual adapter response if authorized; no LLM semantic judgment'}
                results.append(item);write_new(output/(query.id+'.json'),item)
                ledger.export(experiment,output/'attempts.jsonl')
            if failed:break  # No automatic retry, including transient errors.
            if rows:
                stop='source_structure_observed_optional_query_not_needed';break
            stop='no_valid_sources'
        status='BLOCKED_BY_RESOURCE' if stop=='resource_stop_before_transport' else 'SEARCH_OBSERVED' if any(r['results'] for r in results) else 'INCONCLUSIVE' if all(r['record']['outcome']=='valid' for r in results) and results else 'BLOCKED_OR_FAILED'
        attempts=ledger.rows(experiment)
        now=controller.clock();day_start=now-now%86400
        daily_used=ledger.db.execute('SELECT count(*) FROM attempts WHERE provider=? AND quota_scope=? AND timestamp>=?',
                                    ('tavily',plan.quota_scope,day_start)).fetchone()[0]
        unused=max(0,plan.budget.max_requests-len(attempts))
        local_remaining=min(unused,max(0,plan.budget.max_search_requests-len(attempts)),
                            max(0,plan.budget.requests_per_day-daily_used) if plan.budget.requests_per_day is not None else unused)
        if status=='BLOCKED_BY_RESOURCE' or 'failure' in stop or stop=='internal_error_no_retry':local_remaining=0
        report={'status':status,'stop_reason':stop,'experiment_id':experiment,'authorization_id':authorization_id,
            'actual_http_requests':len(attempts),'successful_tool_responses':sum(r['status']=='valid' for r in attempts),
            'failed_tool_responses':sum(r['status']!='valid' for r in attempts),'logical_llm_calls':0,'llm_requests':0,
            'repair_requests':0,'image_requests':0,'reserved_llm_tokens':0,'provider_reported_tokens':None,
            'billing_cost':None,'remaining_local_request_allowance':local_remaining,'unused_experiment_request_slots':unused,
            'local_allowance_note':'Upper bound before pacing/deadlines; unused slots do not authorize retries or another execution.',
            'account_wide_usage':'UNKNOWN','ledger_path':str(ledger_path),'quota_scope':plan.quota_scope,
            'plan_sha256':approval_plan_sha,'budget_sha256':approval_budget_sha,'source':source_status(plan,True),
            'queries_attempted':[r['query']['id'] for r in results],
            'limitations':['No LLM decisions, semantic support/credibility or actual image capability verified.',
                           'Missing publication metadata remains unknown. Retrieval date is not publication date.',
                           'Only bounded sanitized results preserved; no source page is fetched.']}
        ledger.db.execute('UPDATE experiments SET stop_reason=? WHERE id=?',(stop,experiment))
        write_new(output/'results.json',report)
        return report
    finally:
        if ledger is not None:
            if controller is not None:ledger.export(experiment,output/'attempts.jsonl')
            ledger.db.close()
        _release_run_lock(lock);lock.close()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true');parser.add_argument('--authorize-search',action='store_true')
    parser.add_argument('--authorization-id',default='');parser.add_argument('--approval-plan-sha256',default='')
    parser.add_argument('--approval-budget-sha256',default='')
    args=parser.parse_args(argv);plan=SearchPlan.model_validate_json(args.plan.read_text())
    if args.dry_run:
        if args.authorize_search:raise ValueError('Dry-run and execution authorization are distinct modes')
        data=dry_plan(plan);args.output.mkdir(parents=True,exist_ok=False);write_new(args.output/'dry-run.json',data)
    else:
        data=execute(plan,approval_plan_sha=args.approval_plan_sha256,approval_budget_sha=args.approval_budget_sha256,
                     authorization_id=args.authorization_id,opt_in=args.authorize_search,output=args.output)
    print(json.dumps({k:data[k] for k in ('mode','status','external_requests','actual_http_requests','stop_reason') if k in data}))
    return 0 if args.dry_run or data['status']=='SEARCH_OBSERVED' else 2


if __name__=='__main__':raise SystemExit(main())
