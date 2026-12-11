"""Runtime construction reads explicit inputs, never fixture selectors or expected answers."""
import json
from pathlib import Path
from marketing_team.models import *
from marketing_team.agents import ANALYZE,ROLES
from marketing_team.engine import Engine
from marketing_team.runtime import ExecutionPolicy
from evaluation.dataset import load_dataset
from evaluation.system.runner import load_cases as system_cases
from .models import LiveCase

ROOT=Path(__file__).resolve().parents[2]
DEFAULT=Path(__file__).with_name('cases.vi.json')


def load(suite,dataset=None):
    if suite=='system':
        path=Path(dataset or ROOT/'evaluation/system/cases.vi.json');return path,system_cases(path)
    if suite=='coordinator' and dataset is None:
        path=ROOT/'evaluation/dataset.vi.json';_,cases=load_dataset(path)
        return path,[LiveCase(id=c.id,split=c.split,agent='coordinator',query=c.query,history=c.history,
                              previous_analysis=c.previous_analysis) for c in cases]
    path=Path(dataset or DEFAULT)
    cases=[LiveCase.model_validate(c) for c in json.loads(path.read_text())]
    selected=[c for c in cases if suite=='specialists' or c.agent==suite]
    if len({c.id for c in cases})!=len(cases):raise ValueError('Duplicate live case IDs')
    return path,selected


def controls(budget):
    return {'max_provider_requests':budget.max_requests,'max_completion_tokens':budget.max_completion_tokens,
            'deadline_seconds':budget.max_case_seconds,'min_request_interval_seconds':0}


def execute_specialist(case,provider,budget):
    runtime=case.runtime_input()
    engine=Engine(provider,limits={'llm':budget.max_logical_calls,'image':budget.max_image_requests,
                  'search':max(1,budget.max_search_requests) if not provider.settings.allow_external_search else budget.max_search_requests},
                  controls=controls(budget))
    if case.agent=='coordinator':
        if provider.mode=='mock':
            from marketing_team.agents import mock_analysis
            result=mock_analysis(case.query,case.history)
        else:
            result=engine.structured(ANALYZE,{'query':runtime['query'],'history':runtime['history'],
                 'previous_analysis':runtime['previous_analysis'],'user_context':runtime['context']},Analysis)
        return {'analysis':result.model_dump(mode='json'),'events':[],
                'evidence':runtime['context']['evidence'],'outcome':'VALID_ANALYSIS'}
    box={'research':Box.RESEARCH,'strategy':Box.STRATEGY,'risk_cost':Box.RISK,'creative':Box.CONTENT}[case.agent]
    a=Analysis(goal=case.query,constraints=case.context.constraints,information=case.context.facts,
               budget_vnd=case.context.budget_vnd,boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==box else Need.NOT_NEEDED,
                    objective=case.query if b==box else '',reason='User task for isolated evaluation' if b==box else '') for b in Box])
    state=State(session_id='isolated-live',query=case.query,analysis=a,mode=provider.mode,evidence=case.context.evidence,
                history=case.history,results={Box(k):v for k,v in case.upstream.items()})
    result=engine.execute(state,case.agent,[box],case.feedback)
    return {'result':result.model_dump(mode='json'),'events':[e.model_dump(mode='json') for e in state.events],
            'evidence':state.evidence,'telemetry':engine.ledger.snapshot(state),'outcome':result.status.value}
