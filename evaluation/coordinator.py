"""Run isolated raw Coordinator analysis; no engine execution or specialist calls.

python -m evaluation.coordinator --provider mock --split dev --output evaluation/results/dev-mock
"""
import argparse
import csv
import hashlib
import json
import time
import math
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ValidationError
from marketing_team import __version__
from marketing_team.agents import ANALYZE, mock_analysis
from marketing_team.models import Analysis
from marketing_team.policy import clean
from marketing_team.providers import CallBudgetExceeded, ProviderStopped, create_provider, MockProvider, ProviderError
from .hash_utils import sha256_text_file
from .dataset import DEFAULT_DATASET, load_dataset
from .scoring import aggregate, score_case

BASELINE_PROMPT = Path(__file__).with_name('prompts') / 'coordinator_v040.txt'


def prompt_text(name):
    if name == 'guided-v2':
        from marketing_team.coordinator import coordinator_instructions
        return coordinator_instructions('guided-v2').strip()
    return BASELINE_PROMPT.read_text(encoding='utf-8').strip() if name == 'baseline' else ANALYZE.strip()


def evaluate_case(case, provider, instructions):
    start = time.perf_counter()
    records_before = len(getattr(provider, 'call_records', []))
    analysis = None
    status, error, attempted = 'valid', None, True
    diagnostic = None
    try:
        if provider.mode == 'mock':
            result = mock_analysis(case.query, case.history)
        else:
            result = provider.structured(instructions, clean({'query':case.query,'history':case.history,
                'previous_analysis':case.previous_analysis.model_dump(mode='json') if case.previous_analysis else None}), Analysis)
        data = result.model_dump(mode='json') if isinstance(result, BaseModel) else result
        analysis = Analysis.model_validate(clean(data), context=None if isinstance(result, BaseModel) else {'llm':True})
    except ProviderStopped as exc:
        attempted = False
        status, error = 'skipped_provider', 'ProviderStopped'
        diagnostic = exc.diagnostic()
    except CallBudgetExceeded:
        attempted = len(getattr(provider, 'call_records', [])) > records_before
        status, error = 'incomplete_budget' if attempted else 'skipped_budget', 'CallBudgetExceeded'
    except ValidationError:
        status, error = 'invalid_output', 'ValidationError'
    except ProviderError as exc:
        diagnostic = exc.diagnostic()
        records = getattr(provider, 'call_records', [])[records_before:]
        status = 'invalid_output' if any(record['outcome'] == 'invalid_output' for record in records) else 'provider_failure'
        error = 'ProviderError'
    except Exception as exc:
        # Never persist raw exception text: custom adapters may include credentials.
        status, error = 'provider_failure', type(exc).__name__
    records = getattr(provider, 'call_records', [])[records_before:]
    initial_validation = records[0].get('validation') if records else None
    repair_attempted = any(record['attempt'] == 2 for record in records)
    repair_rate_limited = any(record['attempt'] == 2 and
        (record.get('diagnostic') or {}).get('http_status') == 429 for record in records)
    score = score_case(case, analysis) if attempted else None
    if score is not None and status != 'valid':
        category = 'structured_output' if status in ('invalid_output','incomplete_budget') else 'provider_failure'
        score['failure_categories'] = sorted(set(score['failure_categories']) | {category})
        score['rubric_pass'] = False
    return {'id':case.id,'split':case.split,'categories':case.categories,'query':clean(case.query),
            'attempted':attempted,'status':status,'structured_valid':analysis is not None,'error_type':error,
            'diagnostic':diagnostic,'provider':getattr(provider,'name',provider.mode),
            'model':clean(getattr(provider,'model',None)),
            'latency_ms':round((time.perf_counter() - start) * 1000, 3) if attempted else None,
            'request_processing_latency_ms':round(sum(record['latency_ms'] or 0 for record in records), 3) if records else None,
            'pacing_wait_ms':round(sum(record.get('pacing_wait_ms', 0) for record in records), 3),
            'initial_validation':initial_validation, 'repair_attempted':repair_attempted,
            'repair_rate_limited':repair_rate_limited,
            'final_validation_outcome':'valid' if analysis is not None else
                'invalid' if any(record.get('validation', {}).get('outcome') == 'invalid' for record in records) else 'not_observed',
            'api_records':records,'analysis':analysis.model_dump(mode='json') if analysis else None,
            'score':score}


def run_evaluation(cases, provider, instructions, metadata=None):
    start = time.perf_counter()
    rows = [evaluate_case(case, provider, instructions) for case in cases]
    records = [record for row in rows for record in row['api_records']]
    metrics = aggregate(rows, cases, provider.mode)
    metadata = dict(metadata or {}, provider=getattr(provider,'name',provider.mode),
                    model=clean(getattr(provider,'model',None)),
                    min_request_interval_seconds=(metadata or {}).get('min_request_interval_seconds',getattr(provider,'min_request_interval_seconds',0)),
                    incomplete_experiment=any(row['status'] != 'valid' for row in rows),
                    end_to_end_duration_ms=round((time.perf_counter() - start) * 1000, 3),
                    pacing_wait_ms=round(sum(row['pacing_wait_ms'] for row in rows), 3),
                    request_processing_latency_ms=round(sum(record['latency_ms'] or 0 for record in records), 3) if records else None,
                    rate_limit_observations=[{'case_id':row['id'], 'attempt':record['attempt'],
                        'headers':record['rate_limit_headers']} for row in rows for record in row['api_records']
                        if record.get('rate_limit_headers')])
    if any(row['status'] in ('incomplete_budget','skipped_budget') for row in rows):
        metadata['run_status'] = 'partial_api_budget'
    elif metadata['incomplete_experiment']:
        metadata['run_status'] = 'partial_provider_failure'
    return {'metadata':metadata,'provider_mode':provider.mode,
            'metrics':metrics,'cases':rows}


METRIC_NOTES = """- Primary macro F1 accepts any annotated label. For a valid alternative, the scored truth is that prediction; otherwise it is the first (canonical) label. Canonical F1 is also reported. Classes without actual/predicted support are excluded from the macro average.
- Required recall includes only boxes whose sole acceptable label is REQUIRED. Alternative paths have separate per-case checks.
- Unnecessary activation means REQUIRED/RECOMMENDED predicted where neither is allowed, divided by annotated negative box opportunities. These are classification labels, not executed agent calls.
- Invalid attempted analyses contribute missing predictions to classification/clarification/context scores; skipped budget/no-key cases are excluded. Successful-analysis rate includes provider failures; structured-output validity excludes failures with no model output. Initial validity and repair rate are live-only.
- Clarification uses blocking questions/requirements and task-relevant information metadata. Risk recall counts a material-risk flag or an active Risk box.
- Context, information and goal checks use explicit fields and annotated aliases. They are lexical/structured proxies, not proof of semantic correctness. Assumption policy and open-ended reasoning still require human review.
- Context fixtures are authored inputs, not model-generated rollouts. Token totals include only observed provider usage, including repair calls. Missing usage stays null; partial usage is not a full cost estimate.
"""


def markdown_report(result):
    metadata, metrics = result['metadata'], result['metrics']
    mode = result['provider_mode']
    lines = ['# Coordinator evaluation', '', f"Run status: {metadata.get('run_status', 'completed')}",
             f"Provider: **{metadata.get('provider',mode)}** ({mode}); model: {metadata.get('model')}. Boundary: raw Coordinator analysis; no policy normalization, scheduler, research, strategy, creative or risk/cost execution.",
             'Mock measures keyword/fixture behavior and ignores prompt changes. It is not evidence of LLM intelligence.' if mode == 'mock' else
             'Live scores describe only the selected model, prompt and small sample. No model-quality inference is made for skipped cases.',
             '', f"Split: {metadata.get('split')}. Selected: {len(result['cases'])}. Attempted: {metrics['attempted_cases']}.",
             f"Prompt SHA256: `{metadata.get('prompt_sha256')}`. Dataset SHA256: `{metadata.get('dataset_sha256')}`.",
             '', '| Metric | Value |', '|---|---|']
    if metadata.get('incomplete_experiment'):
        lines[2:2] = ['**INCOMPLETE EXPERIMENT: do not compare these scores directly with another experiment.**', '']
    names = ['requirement_macro_f1','canonical_macro_f1','required_box_recall','unnecessary_activation_rate',
             'clarification_accuracy','risk_detection_recall','context_preservation','scope_accuracy',
             'information_rubric_accuracy','structured_output_validity','initial_output_validity','repair_rate',
             'successful_analysis_rate','case_rubric_pass_rate','api_calls','mean_latency_ms']
    for name in names:
        value = metrics[name]
        lines.append(f"| {name} | {'N/A' if value is None else f'{value:.4f}' if isinstance(value, float) else value} |")
    lines += ['', f"Reported tokens: `{json.dumps(metrics['reported_tokens'])}`; usage coverage: {metrics['usage_observed_calls']}/{metrics['api_calls']} calls.",
              'Latency is local fixture computation only.' if mode == 'mock' else 'Existing mean_latency_ms remains end-to-end case time, including validation, repair and pacing.',
              f"Minimum request interval: {metadata.get('min_request_interval_seconds',0)} seconds.",
              f"Intentional pacing wait: {metadata.get('pacing_wait_ms',0)} ms; observed request processing/transport latency: {metadata.get('request_processing_latency_ms')} ms; end-to-end evaluation duration: {metadata.get('end_to_end_duration_ms')} ms.",
              'Request latency includes network and JSON decoding; pure model processing time is not separately measured. Evaluation duration excludes report serialization.',
              f"Sanitized rate-limit observations: `{json.dumps(metadata.get('rate_limit_observations',[]))}`",
              '', '## Failure categories', '']
    for category, count in sorted(metrics['failure_categories'].items(), key=lambda pair:(-pair[1],pair[0])):
        lines.append(f'- {category}: {count} cases')
    lines += ['', '## Per-case failures', '']
    for row in result['cases']:
        if row.get('api_records'):
            for record in row['api_records']:
                detail = {key:record.get(key) for key in ('attempt','phase','response_received','finish_reason','validation','diagnostic','rate_limit_headers','latency_ms','pacing_wait_ms')}
                lines.append(f"- **{row['id']}** request: `{json.dumps(detail)}`")
            lines.append(f"- **{row['id']}** final validation: {row.get('final_validation_outcome')}; repair attempted: {row.get('repair_attempted')}; repair rate-limited: {row.get('repair_rate_limited')}.")
        if row.get('diagnostic'):
            lines.append(f"- **{row['id']}** diagnostic: `{json.dumps(row['diagnostic'])}`")
        if not row['attempted']:
            lines.append(f"- **{row['id']}**: {row['status']}; not scored.")
        elif row['status'] != 'valid' or row['score']['failure_details']:
            lines.append(f"- **{row['id']}** ({row['status']}): " + '; '.join(row['score']['failure_details'] or [row['error_type'] or 'not run']))
    lines += ['', '## Scoring and limits', '', METRIC_NOTES,
              'Labels are provisional human-authored rubrics, not an independently adjudicated benchmark. Held-out cases are frozen before prompt edits; developers who authored them are not blind to their contents.',
              'No raw provider errors, API keys or unvalidated model outputs are stored. Validated analysis is retained for human review.', '']
    return '\n'.join(lines)


def write_results(result, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (output / 'report.md').write_text(markdown_report(result), encoding='utf-8')
    with (output / 'cases.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['id','split','provider','model','status','structured_valid','latency_ms','failure_categories','error_category','http_status','retry_after_seconds',
            'initial_validation_category','final_validation_outcome','repair_attempted','repair_rate_limited','pacing_wait_ms','request_processing_latency_ms','api_diagnostics'])
        writer.writeheader()
        for row in result['cases']:
            writer.writerow({key:row[key] for key in ['id','split','status','structured_valid','latency_ms']} |
                            {'provider':row.get('provider', result['metadata'].get('provider')),
                             'model':row.get('model', result['metadata'].get('model')),
                             'failure_categories':';'.join(row['score']['failure_categories']) if row['score'] else '',
                             'error_category':(row.get('diagnostic') or {}).get('category'),
                             'initial_validation_category':(row.get('initial_validation') or {}).get('category'),
                             **{key:row.get(key) for key in ('final_validation_outcome','repair_attempted','repair_rate_limited','pacing_wait_ms','request_processing_latency_ms')},
                             'api_diagnostics':json.dumps([{key:record.get(key) for key in ('attempt','response_received','finish_reason','validation','diagnostic','rate_limit_headers')} for record in row['api_records']]),
                             **{key:(row.get('diagnostic') or {}).get(key) for key in ('http_status','retry_after_seconds')}})


def positive(value):
    integer = int(value)
    if integer <= 0:
        raise argparse.ArgumentTypeError('must be positive')
    return integer


def nonnegative_seconds(value):
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0:
        raise argparse.ArgumentTypeError('must be finite and nonnegative')
    return seconds


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', choices=['mock','live','openai','groq'], default='mock',
                        help='live uses LLM_PROVIDER (OpenAI by default); explicit names override the environment')
    parser.add_argument('--dataset', type=Path, default=DEFAULT_DATASET)
    parser.add_argument('--split', choices=['dev','held_out','all'], default='dev')
    parser.add_argument('--prompt', choices=['baseline','current','guided-v2'], default='current')
    parser.add_argument('--limit', type=positive)
    parser.add_argument('--max-live-cases', type=positive, default=3)
    parser.add_argument('--max-api-calls', type=positive, default=6)
    parser.add_argument('--max-completion-tokens', type=positive, default=4000)
    parser.add_argument('--min-request-interval-seconds', type=nonnegative_seconds, default=0)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if any((args.output / name).exists() for name in ('results.json','cases.csv','report.md')):
        parser.error('Output contains an existing report; select a new output directory')
    try:
        provider = (create_provider(None if args.provider == 'live' else args.provider,
                    max_api_calls=args.max_api_calls, max_completion_tokens=args.max_completion_tokens,
                    min_request_interval_seconds=args.min_request_interval_seconds))
    except ValueError:
        parser.error('Invalid provider configuration')
    try:
        _, dataset = load_dataset(args.dataset)
    except (ValueError, KeyError, OSError) as exc:
        parser.error('Invalid dataset: ' + type(exc).__name__)
    selected = [case for case in dataset if args.split == 'all' or case.split == args.split]
    eligible = len(selected)
    limit = args.limit or len(selected)
    if provider.mode == 'live':
        limit = min(limit, args.max_live_cases)
    selected = selected[:limit]
    if not selected:
        parser.error('No cases selected')
    instructions = prompt_text(args.prompt)
    metadata = {'code_version':__version__,'timestamp_utc':datetime.now(timezone.utc).isoformat(),
                'split':args.split,'prompt':args.prompt,'prompt_used':provider.mode == 'live',
                'provider':provider.name,
                'prompt_sha256':hashlib.sha256(instructions.encode()).hexdigest(),
                'dataset_sha256':sha256_text_file(args.dataset),
                'eligible_cases':eligible,'selected_cases':len(selected),'model':clean(getattr(provider,'model',None)),
                'max_live_cases':args.max_live_cases,'max_api_calls':args.max_api_calls,
                'max_completion_tokens':args.max_completion_tokens,'run_status':'completed',
                'min_request_interval_seconds':args.min_request_interval_seconds,
                'boundary':'raw_coordinator_only_no_policy_or_engine_normalization'}
    if provider.mode == 'live' and not provider.key.strip():
        metadata['run_status'] = 'not_run_missing_credentials'
        metadata.update(incomplete_experiment=True, end_to_end_duration_ms=0,
                        pacing_wait_ms=0, request_processing_latency_ms=None, rate_limit_observations=[])
        rows = [{'id':case.id,'split':case.split,'categories':case.categories,'query':clean(case.query),
                 'attempted':False,'status':'not_run_missing_credentials','structured_valid':False,
                 'error_type':None,'latency_ms':None,'api_records':[],'analysis':None,'score':None} for case in selected]
        result = {'metadata':metadata,'provider_mode':'live','metrics':aggregate(rows,selected,'live'),'cases':rows}
        write_results(result,args.output)
        key_name = 'GROQ_API_KEY' if provider.name == 'groq' else 'OPENAI_API_KEY'
        print(f'Live evaluation not run: {key_name} is unavailable. No API calls made.')
        return 2
    if provider.mode == 'live':
        print(f'Live evaluation: {len(selected)} cases; at most {args.max_api_calls} API requests, '
              f'{args.max_completion_tokens} completion tokens per request.')
    result = run_evaluation(selected, provider, instructions, metadata)
    if any(row['status'] in ('incomplete_budget','skipped_budget') for row in result['cases']):
        result['metadata']['run_status'] = 'partial_api_budget'
    elif any(row['status'] != 'valid' for row in result['cases']):
        result['metadata']['run_status'] = 'partial_provider_failure'
    write_results(result,args.output)
    metrics = result['metrics']
    print(json.dumps({'provider':provider.name,'model':getattr(provider,'model',None),'selected':len(selected),'attempted':metrics['attempted_cases'],
                      'valid':metrics['valid_cases'],'macro_f1':metrics['requirement_macro_f1'],
                      'api_calls':metrics['api_calls'],'output':str(args.output)}, ensure_ascii=False))
    return 0 if all(row['status'] == 'valid' for row in result['cases']) else 1


if __name__ == '__main__':
    # Keep the legacy programmatic evaluator for compatibility/tests; CLI experiments use
    # the common Stage 3 authorization/budget gate, including abbreviated provider flags.
    import sys
    probe = argparse.ArgumentParser(add_help=False)
    probe.add_argument('--provider', default='mock')
    selected, _ = probe.parse_known_args()
    if selected.provider != 'mock' or '--live-evaluation' in sys.argv:
        from evaluation.live.__main__ import main as live_main
        raise SystemExit(live_main(['--suite', 'coordinator',
                                   *[a for a in sys.argv[1:] if a != '--live-evaluation']]))
    raise SystemExit(main())
