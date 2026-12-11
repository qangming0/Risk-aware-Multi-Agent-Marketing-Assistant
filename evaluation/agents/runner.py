import json
import hashlib
from pathlib import Path
from marketing_team.engine import Engine
from marketing_team.models import Box
from marketing_team.providers import ProviderError
from .fixtures import AgentFixtureProvider,scenario_state


def evaluate(case):
    state,box=scenario_state(case)
    provider=AgentFixtureProvider(case,state)
    engine=Engine(provider,limits=case.get('limits',{}))
    result=None;error=None
    try:
        group=[box] + ([Box.IMAGE] if case.get('image') else [])
        result=engine.execute(state,case['agent'],group,case.get('feedback',''))
        observed=result.status.value
    except (ValueError, ProviderError) as exc:
        observed='REJECTED';error=type(exc).__name__
    return {'id':case['id'],'observed':observed,'expected':case['expected'],
            'behavior_pass':observed==case['expected'],'error':error,
            'calls':len(provider.calls),'events':[e.model_dump(mode='json') for e in state.events],
            'result':result.model_dump(mode='json') if result else None,
            'telemetry':engine.ledger.snapshot(state),
            'semantic_quality':None,'real_api_calls':0}


def load_cases(agent):
    return json.loads(Path(__file__).with_name(f'{agent}.vi.json').read_text())


def write_run(agent,split,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    cases=[c for c in load_cases(agent) if split=='all' or c['split']==split]
    rows=[evaluate(c) for c in cases]
    result={'agent':agent,'split':split,'cases':len(rows),'behavior_passed':sum(r['behavior_pass'] for r in rows),
            'semantic_quality':None,'real_api_calls':0,'results':rows}
    dataset=Path(__file__).with_name(f'{agent}.vi.json')
    result['dataset_sha256']=hashlib.sha256(dataset.read_bytes()).hexdigest()
    root=Path(__file__).resolve().parents[2]
    result['source_sha256']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in [*sorted((root/'marketing_team').glob('*.py')),
                                       *sorted((root/'marketing_team/prompts').glob('*.txt')),
                                       *sorted(Path(__file__).parent.glob('*.py'))]}
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (output/'report.md').write_text(f'# {agent} offline behavioral checks\n\n{result["behavior_passed"]}/{len(rows)} scripted expectations. Semantic quality NOT_EVALUATED.\n')
    return result
