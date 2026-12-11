"""Offline only. No provider selection, credentials, search API or LLM API calls."""
import argparse
import json
import time
from pathlib import Path

from marketing_team.engine import Engine
from marketing_team.models import Box
from .fixtures import ScenarioProvider, scenario_state

DATASET = Path(__file__).with_name('scenarios.vi.json')


def evaluate(case):
    provider=ScenarioProvider(case['fixture'], case['query'])
    limits={'research_queries':1} if case['fixture']=='budget' else {}
    engine=Engine(provider, limits=limits)
    state=scenario_state(case)
    start=time.perf_counter()
    result=None
    error=None
    try:
        result=engine.execute(state, 'research', [Box.RESEARCH], '')
    except ValueError:
        error='contract_or_reference_rejected'
    completion=result.research.completion if result else 'REJECTED'
    report=result.research if result else None
    plan=state.research_plans[-1] if state.research_plans else None
    cited={ref for f in report.findings for ref in f.evidence_refs} if report else set()
    covered={need for f in report.findings for need in f.need_ids} if report else set()
    checks={'expected_completion':completion==case['expected_completion'],
            'expected_search_attempts':len(provider.searches)==case['expected_search_attempts'],
            'budget_compliance':len(provider.searches)<=engine.limits['research_queries'] and
                len(provider.calls)<=engine.limits['research_llm_requests'],
            'reference_validity':cited<=set(state.research_evidence) if report else None,
            'structured_output_valid':result is not None,
            'handoff_present':bool(report and report.handoff),
            'search_decision_matches_fixture':bool(plan.search_needed)==bool(case['expected_search_attempts']) if plan else None}
    return {'id':case['id'], 'split':case['split'], 'completion':completion, 'error':error,
            'fixture_expectations_pass':all(checks[k] for k in ('expected_completion','expected_search_attempts','budget_compliance')),
            'checks':checks, 'information_need_coverage_proxy':len(covered)/len(plan.needs) if plan else None,
            'evidence_relevance_human':None, 'unsupported_claim_rate_human':None,
            'missing_information_human':None, 'stopping_appropriateness_human':None,
            'handoff_completeness_human':None, 'token_usage':None,
            'local_latency_ms':round((time.perf_counter()-start)*1000,3),
            'search_attempts':len(provider.searches), 'structured_calls':len(provider.calls),
            'result':result.model_dump(mode='json') if result else None,
            'plan':plan.model_dump(mode='json') if plan else None,
            'evidence':{k:v.model_dump(mode='json') for k,v in state.research_evidence.items()},
            'events':[e.model_dump() for e in state.events]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=['dev','held_out'], default='dev')
    parser.add_argument('--output', type=Path, required=True, help='New directory; existing reports are never overwritten')
    args=parser.parse_args()
    # Reserve new destination before doing work. No clobbering old evaluation reports.
    args.output.mkdir(parents=True, exist_ok=False)
    cases=[c for c in json.loads(DATASET.read_text()) if c['split']==args.split]
    results=[evaluate(c) for c in cases]
    data={'mode':'offline scripted fixtures — not evidence of LLM intelligence', 'split':args.split,
          'cases':len(results), 'fixture_expectations_passed':sum(r['fixture_expectations_pass'] for r in results),
          'live_calls':0, 'results':results}
    (args.output/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    lines=['# Research offline contract evaluation', '', data['mode'], '',
           f"Fixture expectations: {data['fixture_expectations_passed']}/{len(results)}. Live API calls: 0.", '',
           'Semantic metrics remain unmeasured. Rejected-output scenarios deliberately exercise validation.', '',
           '| Case | Completion | Search attempts | Fixture expectations |', '|---|---|---|---|']
    lines.extend(f"| {r['id']} | {r['completion']} | {r['search_attempts']} | {r['fixture_expectations_pass']} |" for r in results)
    (args.output/'report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k!='results'},ensure_ascii=False))
    return 0 if all(r['fixture_expectations_pass'] for r in results) else 1


if __name__=='__main__':
    raise SystemExit(main())
