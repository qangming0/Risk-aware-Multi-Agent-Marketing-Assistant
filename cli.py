import argparse, json
from marketing_team.engine import Engine
from marketing_team.providers import create_provider, MockProvider

def main():
    p=argparse.ArgumentParser(description='CS311 Marketing Team baseline')
    p.add_argument('query',nargs='?',help='Vietnamese marketing question')
    p.add_argument('--live',action='store_true');p.add_argument('--recommended',action='store_true');p.add_argument('--json',action='store_true')
    p.add_argument('--coordinator-interface',choices=['supervisor-v2','guided-v2','historical'],default='supervisor-v2')
    p.add_argument('--max-llm-calls',type=int,default=32)
    p.add_argument('--max-provider-requests',type=int,default=48)
    p.add_argument('--max-completion-tokens',type=int,default=4000)
    p.add_argument('--max-search-calls',type=int,default=5)
    p.add_argument('--min-request-interval-seconds',type=float,default=0)
    p.add_argument('--deadline-seconds',type=float,default=180)
    args=p.parse_args()
    try:
        engine=Engine(create_provider() if args.live else MockProvider(),include_recommended=args.recommended,
            coordinator_prompt=args.coordinator_interface,
            limits={'llm':args.max_llm_calls,'search':args.max_search_calls},
            controls={'max_provider_requests':args.max_provider_requests,'max_completion_tokens':args.max_completion_tokens,
                      'min_request_interval_seconds':args.min_request_interval_seconds,'deadline_seconds':args.deadline_seconds})
    except ValueError:
        p.error('Invalid resource controls')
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
