"""Offline-only Stage 3 proof: existing regression matrix + gated dry-runs and Mock review export."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    regression=output/'offline-regression'
    first=subprocess.run([sys.executable,str(ROOT/'scripts/run_offline_matrix.py'),'--output',str(regression)],cwd=ROOT,text=True,capture_output=True)
    (output/'regression-matrix.log').write_text(first.stdout+first.stderr)
    if first.returncode:print(first.stdout+first.stderr);return first.returncode
    budget=ROOT/'evaluation/live/proposed-smoke-budget.json'
    base=['--provider','groq','--model','openai/gpt-oss-120b','--budget',str(budget),'--dry-run']
    jobs=[('schemas',['--schema-report'])]
    for suite,case in [('coordinator','dev-01'),('research','LR01'),('strategy','LS02'),('risk_cost','LK01'),('creative','LV02')]:
        name='dry-'+suite
        jobs.append((name,['--suite',suite,'--case',case,*base,'--output',str(output/name)]))
    for protocol in ['matched','natural']:
        name='dry-system-'+protocol
        jobs.append((name,['--suite','system','--case','SYS02','--configuration','single','--configuration','static','--configuration','agentic',
                     '--protocol',protocol,*base,'--output',str(output/name)]))
    for ablation in ['research_refinement','cross_agent_feedback','dynamic_support']:
        name='dry-ablation-'+ablation
        jobs.append((name,['--suite','system','--case','SYS09','--ablation',ablation,*base,'--output',str(output/name)]))
    jobs.append(('mock-review-demo',['--suite','coordinator','--provider','mock','--case','dev-01',
                                    '--output',str(output/'mock-review-demo'),'--ledger',str(output/'mock-demo.sqlite3')]))
    jobs.append(('analysis-demo',['--analyze',str(output/'mock-review-demo'),'--analysis-output',str(output/'analysis-demo')]))
    records=[]
    for name,args in jobs:
        command=[sys.executable,str(ROOT/'scripts/offline_validate.py'),'module','evaluation.live',*args]
        result=subprocess.run(command,cwd=ROOT,text=True,capture_output=True)
        text=result.stdout+result.stderr;(output/(name+'.log')).write_text(text)
        guard=None
        for line in reversed(result.stdout.splitlines()):
            try:
                value=json.loads(line)
                if isinstance(value,dict) and 'offline_guard' in value:guard=value;break
            except json.JSONDecodeError:pass
        records.append({'job':name,'command':command,'exit_code':result.returncode,'guard':guard})
        (output/'validation.json').write_text(json.dumps(records,indent=2)+'\n')
        print(name,'PASS' if result.returncode==0 else 'FAIL',flush=True)
        if result.returncode or not guard or guard['external_network_attempts']:print(text[-3000:]);return 1
    print('Preparation proof complete; no live authorization flags were used.')
    return 0


if __name__=='__main__':raise SystemExit(main())
