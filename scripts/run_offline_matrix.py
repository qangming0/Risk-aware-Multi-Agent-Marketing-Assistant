"""Run the complete offline validation matrix into a NEW directory; never overwrite reports."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    jobs=[('pytest',['pytest','-q'])]
    for split in ('dev','held_out'):
        jobs.append(('research-'+split,['module','evaluation.research','--split',split,'--output',str(output/('research-'+split))]))
    for split,prompt in (('dev','baseline'),('dev','current'),('held_out','current')):
        name='coordinator-'+split+'-'+prompt
        jobs.append((name,['module','evaluation.coordinator','--provider','mock','--split',split,'--prompt',prompt,'--output',str(output/name)]))
    for agent in ('strategy','risk_cost','creative'):
        for split in ('dev','held_out'):
            name=agent+'-'+split
            jobs.append((name,['module','evaluation.agents','--agent',agent,'--split',split,'--output',str(output/name)]))
    for protocol in ('matched','natural'):
        for architecture in ('single','static','agentic'):
            name='system-'+protocol+'-'+architecture
            jobs.append((name,['module','evaluation.system','--configuration',architecture,'--protocol',protocol,'--split','all','--output',str(output/name)]))
    for ablation in ('research_refinement','cross_agent_feedback','dynamic_support'):
        name='ablation-'+ablation
        jobs.append((name,['module','evaluation.system','--configuration','agentic','--split','all','--ablation',ablation,'--output',str(output/name)]))
    jobs.append(('cli-mock',['module','cli','Nghiên cứu thị trường và lập kế hoạch ngân sách 5 triệu','--json']))
    records=[]
    for name,arguments in jobs:
        command=[sys.executable,str(ROOT/'scripts/offline_validate.py'),*arguments]
        result=subprocess.run(command,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (output/(name+'.log')).write_text(result.stdout)
        guard=None
        for line in reversed(result.stdout.splitlines()):
            try:
                data=json.loads(line)
                if isinstance(data,dict) and 'offline_guard' in data:guard=data;break
            except json.JSONDecodeError:pass
        row={'job':name,'command':command,'exit_code':result.returncode,'guard':guard}
        records.append(row)
        (output/'validation.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        print(name, 'PASS' if result.returncode==0 else 'FAIL',flush=True)
        if result.returncode or not guard or guard['external_network_attempts']:
            print(result.stdout[-4000:]);return 1
    diff=subprocess.run(['git','diff','--check'],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (output/'git-diff-check.log').write_text(diff.stdout)
    print('git diff --check',diff.returncode)
    print('External network attempts:',sum(r['guard']['external_network_attempts'] for r in records))
    return diff.returncode


if __name__=='__main__':raise SystemExit(main())
