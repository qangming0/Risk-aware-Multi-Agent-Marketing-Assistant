"""Best-effort blinded manual review, no automatically generated semantic ratings."""
import hashlib
import json
import random
import statistics
from collections import Counter
from pathlib import Path
from .security import sanitize

DIMENSIONS=['intent_alignment','factual_grounding','evidence_relevance','assumption_quality','decision_quality',
            'strategy_feasibility','constraint_compliance','budget_realism','risk_coverage','creative_alignment','usefulness']


def export_review(directory,results,seed):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    order=list(results);random.Random(seed).shuffle(order)
    mapping={};rows=[]
    for row in order:
        anonymous=hashlib.sha256((seed+row['unit']).encode()).hexdigest()[:20]
        mapping[anonymous]={'unit':row['unit'],'case_id':row['case_id'],'configuration':row['configuration'],
                            'repetition':row['repetition'],'artifact':row['artifact'],'case_attempt_status':row['status']}
        rows.append({'output_id':anonymous,'user_input':row['runtime_input'],
             'answer':row.get('review_answer'),'evidence':row.get('evidence',{}),
             'reviewer':None,'ratings':{d:None for d in DIMENSIONS},'notes':'','status':'NOT_EVALUATED'})
        if row['configuration']=='isolated':rows[-1]['model_public_outputs']=row.get('raw_public_outputs',[])
    (directory/'review.jsonl').write_text(''.join(json.dumps(sanitize(r),ensure_ascii=False)+'\n' for r in rows))
    (directory/'private-mapping.json').write_text(json.dumps(mapping,indent=2)+'\n')
    (directory/'rubric.md').write_text('''# Human semantic review

Review only review.jsonl; keep private-mapping.json away from reviewers. Presentation order is
seeded/randomized and explicit architecture/repetition/Agent identities are removed where practical.
Text/style may reveal architecture, so blinding is imperfect. Evidence is supplied for verification;
synthetic local evidence is not real-world market evidence.

For each dimension: null = NOT_EVALUATED/insufficient evidence (explain in notes), 0 = materially
fails the task or invents/misuses evidence, 1 = partly satisfies with material gaps, 2 = satisfactorily
satisfies the stated task with appropriate limitations. Do not assign scores for merely using more
Agents/tools. Assess claim-by-claim support, necessary questions, honest assumptions, feasible
choices, user constraints, realistic costs, material risks, creative alignment and usefulness.
Record reviewer and notes. No LLM-as-judge or automatic semantic scores. Preserve independent
reviewer files; do not overwrite raw outputs or the blank review export.
''')


def analyze(directory,annotation=None):
    """Descriptive summaries only; pairing includes only genuinely annotated shared cases."""
    directory=Path(directory)
    units=[]
    for p in sorted((directory/'units').glob('*.json')):units.append(json.loads(p.read_text()))
    result={'case_attempt_artifacts':len(units),'latest_cases':{},'semantic_quality':None,
            'significance_claim':False,'paired_semantic_differences':[]}
    latest={r['unit']:r for r in units}
    for r in latest.values():result['latest_cases'][r['status']]=result['latest_cases'].get(r['status'],0)+1
    result['per_configuration']={}
    usage_paths=sorted(directory.glob('usage-final-*.jsonl'))
    attempts=[json.loads(x) for x in usage_paths[-1].read_text().splitlines()] if usage_paths else []
    result['failure_categories']=dict(Counter(r['category'] for r in attempts if r.get('category')))
    for config in sorted({r['configuration'] for r in latest.values()}):
        rows=[r for r in latest.values() if r['configuration']==config]
        ids={r['unit'] for r in rows};physical=[r for r in attempts if r['unit'] in ids]
        latencies=[r['latency_ms'] for r in physical if r.get('latency_ms') is not None]
        usage=[r for r in physical if r.get('total_tokens') is not None]
        result['per_configuration'][config]={'units':len(rows),'completed':sum(r['status']=='completed' for r in rows),
             'evaluation_completion_rate':sum(r['status']=='completed' for r in rows)/len(rows) if rows else None,
             'declared_task_outcomes':dict(Counter((r.get('result') or {}).get('outcome',
                 (r.get('result') or {}).get('answer',{}).get('outcome','NO_OUTPUT')) for r in rows)),
             'physical_attempts':len(physical),'repair_attempts':sum(r['repair'] for r in physical),
             'logical_calls':sum(r.get('execution_usage',{}).get('logical_calls',0) for r in units if r['unit'] in ids),
             'reported_tokens':sum(r['total_tokens'] for r in usage) if usage else None,
             'usage_observed_requests':len(usage),'usage_complete':bool(physical) and len(usage)==len(physical),
             'latency_ms':{'n':len(latencies),'mean':statistics.mean(latencies) if latencies else None,
                           'median':statistics.median(latencies) if latencies else None},
             'semantic_quality':None}
    result['error_analysis_template']={'model':None,'prompt':None,'provider_adapter':None,'agent':None,'engine':None,'evaluation_design':None}
    if annotation:
        rows=[json.loads(x) for x in Path(annotation).read_text().splitlines() if x.strip()]
        if len({r['output_id'] for r in rows})!=len(rows):raise ValueError('Duplicate annotation IDs')
        mapping={}
        for p in directory.glob('review-*/private-mapping.json'):mapping.update(json.loads(p.read_text()))
        observed=[];seen_reviews=set()
        for row in rows:
            if row['output_id'] not in mapping:raise ValueError('Annotation does not match an exported output')
            ratings=row.get('ratings',{})
            if set(ratings)!=set(DIMENSIONS):raise ValueError('Review dimensions mismatch')
            if any(v is not None for v in ratings.values()) and (not row.get('reviewer') or not row.get('notes')):
                raise ValueError('Real annotations require reviewer and notes')
            if any(v is not None and (type(v) is not int or v not in (0,1,2)) for v in ratings.values()):
                raise ValueError('Ordinal score must be null, 0, 1 or 2')
            review_key=(mapping[row['output_id']]['unit'],row.get('reviewer'))
            if review_key in seen_reviews:raise ValueError('Duplicate review of one unit by the same reviewer')
            seen_reviews.add(review_key)
            observed.append((mapping[row['output_id']],ratings))
        result['semantic_quality']={d:{'n':len(values),'mean':sum(values)/len(values) if values else None,
                                      'median':statistics.median(values) if values else None,'counts':dict(Counter(values))}
            for d in DIMENSIONS for values in [[ratings[d] for _,ratings in observed if ratings[d] is not None]]}
        pairs={}
        for identity,ratings in observed:
            if identity.get('case_attempt_status')!='completed':continue
            key=(identity['case_id'],identity['repetition']);pairs.setdefault(key,{}).setdefault(identity['configuration'],[]).append(ratings)
        for (case,rep),configs in pairs.items():
            means={config:{d:statistics.mean(values) if values else None for d in DIMENSIONS
                          for values in [[r[d] for r in ratings if r[d] is not None]]} for config,ratings in configs.items()}
            for other in ('single','static'):
                if 'agentic' in configs and other in configs:
                    result['paired_semantic_differences'].append({'case_id':case,'repetition':rep,'comparison':'agentic - '+other,
                        'differences':{d:means['agentic'][d]-means[other][d] if means['agentic'][d] is not None and means[other][d] is not None else None for d in DIMENSIONS}})
    return result
