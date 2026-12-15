import argparse
import json
from pathlib import Path
from .models import SystemEvaluationConfig
from .runner import load_cases, write_run
from marketing_team.runtime import ExecutionPolicy


def main():
    import sys
    if '--live-evaluation' in sys.argv:
        from evaluation.live.__main__ import main as live_main
        return live_main(['--suite','system',*[a for a in sys.argv[1:] if a!='--live-evaluation']])
    p=argparse.ArgumentParser(description='Offline-only system comparison; no live provider option')
    p.add_argument('--configuration',choices=['single','static','agentic'],default='agentic')
    p.add_argument('--coordinator-interface',choices=['guided-v2','supervisor-v2'],default='guided-v2')
    p.add_argument('--provider',choices=['mock'],default='mock')
    p.add_argument('--split',choices=['dev','held_out','all'],default='dev')
    p.add_argument('--case',action='append',default=[])
    p.add_argument('--ablation',action='append',choices=['research_refinement','cross_agent_feedback','dynamic_support'],default=[])
    p.add_argument('--protocol',choices=['matched','natural'],default='matched')
    p.add_argument('--limit',action='append',default=[],help='Engine limit KEY=INTEGER')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--max-provider-requests',type=int,default=48)
    p.add_argument('--max-completion-tokens',type=int,default=4000)
    p.add_argument('--deadline-seconds',type=float,default=180)
    p.add_argument('--dataset',type=Path,default=Path(__file__).with_name('cases.vi.json'))
    a=p.parse_args()
    limits={'llm':32,'search':5,'image':2,'agent':8} if a.protocol=='matched' else {}
    for entry in a.limit:
        try:key,value=entry.split('=');limits[key]=int(value)
        except ValueError:p.error('Use --limit KEY=INTEGER')
    if any(v<0 for v in limits.values()):p.error('Limits must be nonnegative')
    config=SystemEvaluationConfig(architecture=a.configuration,protocol=a.protocol,
             coordinator_interface=a.coordinator_interface,
             limits=limits,policy=ExecutionPolicy(**{k:False for k in a.ablation}),
             controls={'max_provider_requests':a.max_provider_requests,'max_completion_tokens':a.max_completion_tokens,
                       'deadline_seconds':a.deadline_seconds})
    cases=[c for c in load_cases(a.dataset) if (a.split=='all' or c.split==a.split) and (not a.case or c.id in a.case)]
    if not cases:p.error('No cases selected')
    metrics=write_run(cases,config,a.output,a.dataset)
    print(json.dumps(metrics,ensure_ascii=False))
    return 0 if metrics['fixture_expectations_passed']==metrics['cases'] else 1


if __name__=='__main__':raise SystemExit(main())
