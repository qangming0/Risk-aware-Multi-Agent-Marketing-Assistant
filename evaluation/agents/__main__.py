import argparse
import json
import sys
from .runner import write_run

if __name__=='__main__' and '--live-evaluation' in sys.argv:
    from evaluation.live.__main__ import main as live_main
    arguments=[a for a in sys.argv[1:] if a!='--live-evaluation']
    if '--agent' not in arguments:raise SystemExit('The live specialist extension requires --agent')
    arguments[arguments.index('--agent')]='--suite'
    raise SystemExit(live_main(arguments))

p=argparse.ArgumentParser(description='Offline specialist fixtures; no live option')
p.add_argument('--agent',choices=['strategy','risk_cost','creative'],required=True)
p.add_argument('--split',choices=['dev','held_out','all'],default='dev')
p.add_argument('--output',required=True)
a=p.parse_args();r=write_run(a.agent,a.split,a.output)
print(json.dumps({k:v for k,v in r.items() if k!='results'}))
raise SystemExit(0 if r['behavior_passed']==r['cases'] else 1)
