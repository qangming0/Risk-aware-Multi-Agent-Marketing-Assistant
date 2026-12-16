"""Summarize one or two actual C03 sheets against the locally held blind mapping."""
import argparse
import json
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.task_c_agreement import DIMENSIONS, agreement, load_annotations
from scripts.task_c_review_server import ROOT, PROPOSAL, responses


def mapping():
    ids = {item['id'] for item in responses()}
    key = {}
    for case in json.loads(PROPOSAL.read_bytes())['blocks']:
        path = ROOT / 'artifacts' / ('supervisor-v2-' + case) / 'review-0001/private-mapping.json'
        if not path.exists():
            continue
        for output, row in json.loads(path.read_bytes()).items():
            if output not in ids:
                continue
            if row['case_id'] != case or output in key:
                raise ValueError('Invalid review mapping')
            key[output] = (case, row['configuration'])
    if set(key) != ids or len(set(key.values())) != len(key):
        raise ValueError('Incomplete or duplicate mapping')
    return key


def summarize(sheets, key):
    if not 1 <= len(sheets) <= 2:
        raise ValueError('Expected one or two human sheets')
    result = {'available_outputs': len(key), 'sheets': [], 'agreement': None}
    configs = ('single', 'static', 'agentic')
    submissions = []
    for sheet in sheets:
        rows, _ = load_annotations(sheet)
        submissions.append(rows)
        if not rows.keys() <= key.keys():
            raise ValueError('Unknown IDs. Use only the current Supervisor v2 form.')
        if not any(v is not None for row in rows.values() for v in row['ratings'].values()):
            raise ValueError('No scored dimensions')
        stats = {}
        for dim in DIMENSIONS:
            scores = {key[k]: row['ratings'][dim] for k, row in rows.items() if row['ratings'][dim] is not None}
            shared = sorted(c for c, cfg in scores if cfg == 'single' and all((c, t) in scores for t in configs))
            stats[dim] = {'observed': len(scores), 'na': len(rows)-len(scores),
                          'matched_cases': shared,
                          'matched_means': {t: mean(scores[c,t] for c in shared) if shared else None
                                            for t in configs}}
        result['sheets'].append({'submitted': len(rows), 'missing': len(key)-len(rows), 'dimensions': stats})
    if len(sheets) == 2:
        paired = agreement(*sheets)
        paired.pop('reviewers')
        result['agreement'] = paired
        left, right = submissions
        common = left.keys() & right.keys()
        values = [v for rows in submissions for row in rows.values() for v in row['ratings'].values()]
        result['score_counts'] = {str(v) if v is not None else 'NA': values.count(v) for v in (0, 1, 2, None)}
        result['paired_scores'] = sum(d['paired_n'] for d in paired['dimensions'].values())
        result['equal_pairs'] = result['paired_scores'] - len(paired['disagreements'])
        result['both_reviewers'] = {}
        for dim in DIMENSIONS:
            scores = {key[k]: (left[k]['ratings'][dim], right[k]['ratings'][dim]) for k in common}
            shared = sorted(c for c, cfg in scores if cfg == 'single' and
                            all((c,t) in scores and None not in scores[c,t] for t in configs))
            result['both_reviewers'][dim] = {
                'matched_cases': shared,
                'means': {t: mean(v for c in shared for v in scores[c,t]) if shared else None for t in configs}}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sheets', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.sheets, mapping())
    with args.output.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
