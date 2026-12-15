"""Experiment journaling: immutable case attempts, budget-pinned resume and no live default."""
import errno
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

if os.name == 'nt':
    import msvcrt
else:
    import fcntl

from marketing_team.providers import MockProvider,ProviderError
from marketing_team.runtime import ExecutionPolicy
from evaluation.system.models import SystemEvaluationConfig
from evaluation.system.runner import evaluate as system_evaluate
from .cases import execute_specialist,controls
from .provider import ExperimentProvider
from .quota import UsageLedger,QuotaController,QuotaStop
from .security import ROOT,authorize,digest,sanitize,source_identity,strategy_prompt_identity,risk_cost_prompt_identity,creative_prompt_identity,interface_identity
from evaluation.hash_utils import sha256_text_file
from .review import export_review,analyze


def _acquire_run_lock(lock):
    if os.name == 'nt':
        lock.seek(0, os.SEEK_END)
        if lock.tell() == 0:
            lock.write(b'\0')
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN) or getattr(exc, 'winerror', None) in (33, 36):
                raise BlockingIOError('Experiment lock is already held') from exc
            raise
    else:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _release_run_lock(lock):
    if os.name == 'nt':
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(lock, fcntl.LOCK_UN)


class LocalMock(MockProvider):
    def __init__(self,settings,evidence):self.settings=settings;self.evidence=evidence
    def search(self,query):
        return [{'title':r.get('title','LOCAL'),'url':r.get('url',''),'snippet':r.get('snippet','')} for r in self.evidence.values()][:3]


def plan(cases,settings,budget,dataset):
    units=len(cases)*settings.repetitions*(len(settings.configurations) if settings.suite=='system' else 1)
    from .schemas import inventory
    schemas=inventory()
    def wire_bytes(case):
        agent=getattr(case,'agent',None)
        if settings.interface_version in ('role-decision-v1','supervisor-v2') and agent in ('strategy','risk_cost','creative'):
            from marketing_team.decisions import ROLE_SCHEMAS
            from marketing_team.providers import strict_schema
            return len(json.dumps(strict_schema(ROLE_SCHEMAS[agent]),ensure_ascii=False).encode())
        if settings.suite=='system':
            # First generation is SingleDecision or Coordinator Analysis, never
            # the unscoped AgentResult used later for direct/synthesis output.
            return max((schemas['SingleDecision' if config=='single' else 'CoordinatorDecisionV2' if settings.interface_version=='supervisor-v2' else 'Analysis']['wire_utf8_bytes']
                        for config in settings.configurations),default=schemas['Analysis']['wire_utf8_bytes'])
        if settings.provider=='groq' and agent in ('strategy','risk_cost','creative'):
            from marketing_team.providers import groq_specialist_schema
            from marketing_team.models import AgentResult
            box={'strategy':'strategy','risk_cost':'risk','creative':'content'}[agent]
            wire=groq_specialist_schema(AgentResult,{'tasks':[{'box':box}]})
            return len(json.dumps(wire,ensure_ascii=False).encode())
        return schemas['Analysis' if agent=='coordinator' else 'ResearchPlan' if agent=='research' else 'AgentResult']['wire_utf8_bytes']
    ranges={'coordinator':(1,1),'research':(2,3),'strategy':(1,3),'risk_cost':(1,1),'creative':(1,2)}
    estimates=[ranges.get(getattr(c,'agent',None),(1,10)) for c in cases]
    multiplier=settings.repetitions*(len(settings.configurations) if settings.suite=='system' else 1)
    estimated_calls=[sum(x[i] for x in estimates)*multiplier for i in (0,1)]
    input_estimates={c.id:wire_bytes(c)+
                     len(json.dumps(c.runtime_input(),ensure_ascii=False).encode())+8192 for c in cases}
    historical_path=ROOT/'evaluation/results/groq-smoke-current-02/results.json'
    historical=json.loads(historical_path.read_text()) if settings.provider!='gemini' and historical_path.exists() else {}
    history={'source':str(historical_path.relative_to(ROOT)),'cases':1,'reported_tokens':historical.get('metrics',{}).get('reported_tokens'),
             'note':'Archived single Coordinator smoke; not a current usage prediction or external authenticity verification.'} if historical else None
    minimum=sum(2 if getattr(c,'agent',None)=='research' else 1 for c in cases)*settings.repetitions
    if settings.suite=='system':minimum=units
    return {'mode':'DRY_RUN','external_requests':0,'case_ids':[c.id for c in cases],'selected_cases':len(cases),
      **interface_identity(settings),
      'configurations':settings.configurations if settings.suite=='system' else ['isolated'],
      'repetitions':settings.repetitions,'execution_units':units,'provider':settings.provider,'model':settings.model,
      'research_plan_schema_mode':settings.resolved_schema_modes['ResearchPlan'],
      'groq_compatibility':settings.groq_compatibility,
      'strategy_prompt':strategy_prompt_identity(settings),
      'risk_cost_prompt':risk_cost_prompt_identity(settings),
      'creative_prompt':creative_prompt_identity(settings),
      'resolved_schema_modes':settings.resolved_schema_modes,
      'schema_modes':(settings.resolved_schema_modes if settings.provider=='gemini' or settings.groq_compatibility=='shared-best-effort' else
                      {'ResearchPlan':settings.research_plan_schema_mode,'other_schemas':'strict'}),
      'budget_sha256':digest(budget.model_dump(mode='json')) if budget else None,
      'exact_configured_maximums':budget.model_dump(mode='json') if budget else None,
      'conservative_maximum_physical_attempts':budget.max_requests if budget else None,
      'estimated_logical_call_range':estimated_calls,
      'estimated_agent_activations':'1 isolated/single; task-dependent for static/agentic (unknown before inference)',
      'token_reservation_per_completion':budget.max_input_tokens_per_request+budget.max_completion_tokens if budget else None,
      'estimated_first_input_byte_allowance':input_estimates,
      'conservative_reservations_at_request_cap':budget.max_requests*(budget.max_input_tokens_per_request+budget.max_completion_tokens) if budget else None,
      'configured_total_token_budget':budget.max_total_tokens if budget else None,
      'per_case_resource_caps':{'physical':settings.per_case_requests,'logical':settings.per_case_logical_calls},
      'pacing_floor_if_request_cap_fully_used_seconds':max(0,budget.max_requests-1)*budget.min_interval_seconds if budget else None,
      'estimated_execution_duration_seconds':None,'historical_observations':history,'api_cost_estimate':None,
      'unknowns':['Actual activations, input/output tokens, latency and semantic quality are unknown.',
        'Input bound is a conservative byte-based reservation, not provider tokenizer enforcement.',
        'Local RPM/RPD/TPM observations cannot see other applications/account-wide quota.'],
      'warnings':(['Selected workload may be underfunded; the controller will stop, never expand budgets.'] if budget and minimum>budget.max_requests else [])+
                 (['Minimum logical workload exceeds the approved logical-call cap.'] if budget and minimum>budget.max_logical_calls else [])+
                 (['Preflight byte allowance exceeds the input bound for at least one case; inspect schema/payload sizes before authorization.'] if budget and max(input_estimates.values(),default=0)>budget.max_input_tokens_per_request else []),
      'dataset_sha256':sha256_text_file(dataset)}


def execute_case(case,configuration,settings,budget,provider):
    if settings.suite!='system':return execute_specialist(case,provider,budget)
    case_controls=controls(budget)
    case_controls['max_provider_requests']=min(budget.max_requests,settings.per_case_requests or (48 if settings.protocol=='natural' else budget.max_requests))
    case_logical=min(budget.max_logical_calls,settings.per_case_logical_calls or (32 if settings.protocol=='natural' else budget.max_logical_calls))
    config=SystemEvaluationConfig(architecture=configuration,protocol=settings.protocol,provider=settings.provider,
      coordinator_interface='supervisor-v2' if settings.interface_version=='supervisor-v2' else 'guided-v2',
      policy=ExecutionPolicy(**{k:False for k in settings.ablations}),
      controls=case_controls,limits={'llm':case_logical,'image':budget.max_image_requests,
      'search':budget.max_search_requests if settings.allow_external_search else 5})
    result,_=system_evaluate(case,config,provider=provider)
    if settings.provider!='mock':
        # Offline fixture-selected failures are not predictions of a live provider's behavior.
        result.metrics.common['completion_expectation']=None
    return result.model_dump(mode='json')


def run(cases,settings,budget,dataset,output,ledger_path,*,opt_in=False,approval_sha='',authorization_id='',
        resume=False,retry_incomplete=False,provider_factory=None,clock=None,sleep=None):
    if settings.provider!='mock':
        authorize(settings,budget,opt_in=opt_in,approval_sha=approval_sha,authorization_id=authorization_id)
    identity=source_identity(dataset,settings,budget,cases);fingerprint=digest(identity)
    output=Path(output).resolve()
    if resume:
        if not Path(ledger_path).is_file():raise ValueError('Original usage ledger is missing; cannot reconstruct spent budget safely')
        manifest=json.loads((output/'experiment.json').read_text())
        if manifest['identity_sha256']!=fingerprint:raise ValueError('Resume model/prompt/dataset/configuration/budget identity mismatch')
        if manifest['ledger_path']!=str(Path(ledger_path).resolve()):raise ValueError('Resume requires the original usage ledger')
    else:
        output.mkdir(parents=True,exist_ok=False)
        manifest={'experiment_id':uuid.uuid4().hex,'identity_sha256':fingerprint,'identity':identity,
                  'ledger_path':str(Path(ledger_path).resolve()),'authorization_id':sanitize(authorization_id),
                  'provider_mode':settings.provider,'created_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
                  'git_head':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()}
        (output/'experiment.json').write_text(json.dumps(sanitize(manifest),ensure_ascii=False,indent=2)+'\n')
    lock=(output/'run.lock').open('a+b')
    try:_acquire_run_lock(lock)
    except BlockingIOError:
        lock.close();raise ValueError('Experiment is already running')
    try:ledger=UsageLedger(ledger_path)
    except BaseException:
        _release_run_lock(lock);lock.close()
        raise
    controller=QuotaController(ledger,manifest['experiment_id'],budget,settings.provider,settings.model,
                               settings.quota_scope,clock=clock,sleep=sleep)
    controller.per_case_requests=settings.per_case_requests
    controller.per_case_logical_calls=settings.per_case_logical_calls
    if resume and ledger.db.execute('SELECT id FROM experiments WHERE id=?',(controller.exp,)).fetchone() is None:
        ledger.db.close();_release_run_lock(lock);lock.close()
        raise ValueError('Original experiment missing from usage ledger')
    try:
        ledger.register(controller.exp,fingerprint,controller.clock())
        if settings.provider!='mock':ledger.bind_authorization(controller.exp,digest(authorization_id))
    except BaseException:
        ledger.db.close();_release_run_lock(lock);lock.close()
        raise
    if resume and retry_incomplete and ledger.experiment(controller.exp)['stop_reason'] in ('authentication','consecutive_failures'):
        ledger.db.execute('UPDATE experiments SET stop_reason=NULL,consecutive_failures=0 WHERE id=?',(controller.exp,))
    units_dir=output/'units';units_dir.mkdir(exist_ok=True)
    stop=None
    try:
        configurations=settings.configurations if settings.suite=='system' else ['isolated']
        for repetition in range(settings.repetitions):
            for case in cases:
                for configuration in configurations:
                    unit=digest({'case':case.id,'configuration':configuration,'repetition':repetition})[:24]
                    existing=sorted(units_dir.glob(unit+'.attempt-*.json'))
                    if existing:
                        last=json.loads(existing[-1].read_text())
                        if last['status']=='completed' or not retry_incomplete:continue
                    elif resume and any(r['unit']==unit for r in ledger.rows(controller.exp)) and not retry_incomplete:
                        # A crash after transport can leave no case artifact. Never spend again silently.
                        continue
                    controller.case_context(case.id,unit)
                    try:controller.deadlines()
                    except QuotaStop as exc:stop=str(exc);break
                    context=case.context
                    if provider_factory:
                        provider=provider_factory(settings,controller,context.evidence)
                    elif settings.provider!='mock':provider=ExperimentProvider(settings,controller,context.evidence)
                    elif settings.suite=='system':
                        from evaluation.system.fixtures import SystemFixtureProvider
                        provider=SystemFixtureProvider(case)
                    else:provider=LocalMock(settings,context.evidence)
                    before=len(ledger.rows(controller.exp));logical_before=ledger.experiment(controller.exp)['logical']
                    result=None;error=None
                    try:
                        result=execute_case(case,configuration,settings,budget,provider)
                        controller.deadlines()
                    except (ProviderError,ValueError) as exc:
                        error={'type':type(exc).__name__,'category':getattr(exc,'category','validation')}
                        if isinstance(exc,QuotaStop):stop=str(exc)
                    observed=ledger.rows(controller.exp)[before:]
                    failures=any(r['status'] in ('provider_error','invalid_output','started','response_pending_validation') for r in observed)
                    events=(result or {}).get('events',[])
                    failures=failures or any(e['kind'] in ('ANALYSIS_FAILED','AGENT_FAILED') for e in events)
                    # Initial invalid output repaired successfully is not a failed case.
                    if observed and observed[-1]['status']=='valid' and not error:
                        failures=any(e['kind'] in ('ANALYSIS_FAILED','AGENT_FAILED') for e in events)
                    state=ledger.experiment(controller.exp)
                    if state['stop_reason']:failures=True
                    status='incomplete' if error or failures else 'completed'
                    artifact=unit+f'.attempt-{len(existing)+1:04}.json'
                    answer=(result or {}).get('answer',(result or {}).get('result',(result or {}).get('analysis')))
                    row={'unit':unit,'case_id':case.id,'configuration':configuration,'repetition':repetition,
                         'status':status,'error':error,'result':result,'review_answer':answer,
                         'runtime_input':case.runtime_input(),'evidence':(result or {}).get('evidence',context.evidence),
                         'artifact':'units/'+artifact,'request_ids':[r['id'] for r in observed]}
                    # The usage ledger remains the quota authority. Persist safe transport
                    # diagnostics separately in each immutable case artifact, including
                    # failures swallowed by an Engine recovery path.
                    row['provider_diagnostics'] = [
                        {'schema':r.get('schema'), 'schema_sha256':r.get('schema_sha256'),
                         'schema_mode':r.get('schema_mode'),
                         'request_stage':r.get('phase'), **r['diagnostic']}
                        for r in getattr(provider,'call_records',[]) if r.get('diagnostic')]
                    row['schema_requests'] = [
                        {'schema':r.get('schema'),'schema_sha256':r.get('schema_sha256'),
                         'schema_mode':r.get('schema_mode'),'request_stage':r.get('phase')}
                        for r in getattr(provider,'call_records',[])]
                    if settings.interface_version in ('role-decision-v1','supervisor-v2'):
                        row['decision_traces'] = [{k:r[k] for k in
                            ('schema','schema_sha256','schema_mode','phase','interface_version',
                             'adapter_version','prompt_sha256','raw_decision','canonical_mapped_output','validation','contextual_validation')
                            if k in r} for r in getattr(provider,'call_records',[]) if r.get('interface_version')]
                    if settings.interface_version=='supervisor-v2':
                        row['coordinator_traces']=[{k:r[k] for k in ('schema','schema_mode','schema_sha256','phase',
                            'coordinator_interface','raw_coordinator_decision','canonical_analysis','prompt_sha256','validation') if k in r}
                            for r in getattr(provider,'call_records',[]) if r.get('schema')=='CoordinatorDecisionV2']
                    row['raw_public_outputs']=[{'content':r['raw_content'],'validation':r['validation']} for r in observed if r.get('raw_content')]
                    known_usage=[r for r in observed if r['total_tokens'] is not None]
                    row['execution_usage']={'physical_attempts':len(observed),'repair_attempts':sum(r['repair'] for r in observed),
                         'logical_calls':state['logical']-logical_before,
                         'reported_tokens':{k:sum(r[k] or 0 for r in known_usage) for k in ('prompt_tokens','completion_tokens','total_tokens')} if known_usage else None,
                         'usage_complete':bool(observed) and len(known_usage)==len(observed),
                         'conservative_charge_tokens':sum(r['charge_tokens'] for r in observed),
                         'request_latency_ms':sum(r['latency_ms'] or 0 for r in observed)}
                    with (units_dir/artifact).open('x') as stream:json.dump(sanitize(row),stream,ensure_ascii=False,indent=2)
                    with (output/'cases.jsonl').open('a') as stream:stream.write(json.dumps(sanitize(row),ensure_ascii=False)+'\n')
                    ledger.export(controller.exp,output/('usage-'+uuid.uuid4().hex[:12]+'.jsonl'))
                    if getattr(provider,'stopped',None) is not None or state['stop_reason']:
                        stop=state['stop_reason'] or str(provider.stopped);break
                if stop:break
            if stop:break
        latest={}
        for p in sorted(units_dir.glob('*.json')):
            row=json.loads(p.read_text());latest[row['unit']]=row
        index=len(list(output.glob('summary-*.json')))+1
        ledger.export(controller.exp,output/f'usage-final-{index:04}.jsonl')
        summary=analyze(output)
        total_units=len(cases)*len(configurations)*settings.repetitions
        summary.update(experiment_id=controller.exp,planned_units=total_units,
                       completed_units=sum(r['status']=='completed' for r in latest.values()),
                       not_completed_units=total_units-sum(r['status']=='completed' for r in latest.values()),
                       stop_reason=stop,local_usage_rows=len(ledger.rows(controller.exp)),provider=settings.provider,
                       semantic_quality=None,real_calls_claim='See persisted transport attempts; Mock has no real requests')
        (output/f'summary-{index:04}.json').write_text(json.dumps(sanitize(summary),ensure_ascii=False,indent=2)+'\n')
        export_review(output/f'review-{index:04}',[r for r in latest.values() if r['result'] is not None],controller.exp+str(index))
        return summary
    finally:
        ledger.db.close();_release_run_lock(lock);lock.close()
