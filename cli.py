import argparse, json
from marketing_team.engine import Engine
from marketing_team.providers import LiveProvider, MockProvider

def main():
    p=argparse.ArgumentParser(description='CS311 Marketing Team baseline')
    p.add_argument('query',nargs='?',help='Vietnamese marketing question')
    p.add_argument('--live',action='store_true');p.add_argument('--recommended',action='store_true');p.add_argument('--json',action='store_true')
    args=p.parse_args();engine=Engine(LiveProvider() if args.live else MockProvider(),include_recommended=args.recommended)
    previous=None
    while True:
        q=args.query if args.query is not None else input('Bạn (exit để thoát): ').strip()
        if q.lower() in ('exit','quit'): break
        if not q:continue
        previous=engine.run(q,previous)
        if args.json: print(previous.model_dump_json(indent=2))
        else:
            print(f'\nMODE={previous.mode} | {previous.outcome}')
            if previous.analysis:
                for b in previous.analysis.boxes:print(f'{b.box.value:16} {b.necessity.value:15} {previous.statuses.get(b.box, "-")}')
            for e in previous.events:print(f'{e.step:02} {e.agent:12} {e.kind:20} {e.detail}')
            print('\n'+previous.response)
            for r in previous.results.values():
                if r.artifact_path:print('Draft image:',r.artifact_path)
        if args.query is not None:break
if __name__=='__main__': main()
