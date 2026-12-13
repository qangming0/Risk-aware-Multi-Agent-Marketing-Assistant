"""Compare two independent human annotation files without inventing ratings."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.live.review import DIMENSIONS


def load_annotations(path):
    rows = {}
    reviewers = set()
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get('review_type') == 'AI_ASSISTED' or row.get('reviewer') == 'AI-Codex':
            raise ValueError('AI reviews cannot be counted as independent human ratings')
        key = row.get('output_id')
        if not isinstance(key, str) or not key or key in rows:
            raise ValueError('Missing or duplicate output_id')
        if not isinstance(row.get('reviewer'), str) or not row['reviewer'].strip():
            raise ValueError('Actual reviewer identity required')
        reviewers.add(row['reviewer'].strip())
        ratings = row.get('ratings')
        if not isinstance(ratings, dict) or set(ratings) != set(DIMENSIONS):
            raise ValueError('Provide all rubric dimensions, using null for missing scores')
        if any(value is not None and (type(value) is not int or value not in (0, 1, 2))
               for value in ratings.values()):
            raise ValueError('Scores must be integer 0, 1, 2 or null')
        if not isinstance(row.get('notes'), str) or not row['notes'].strip():
            raise ValueError('Review notes required, including reasons for null')
        rows[key] = row
    if len(reviewers) != 1:
        raise ValueError('Each file must contain exactly one independent reviewer')
    return rows, reviewers.pop()


def agreement(first, second):
    left, a = load_annotations(first)
    right, b = load_annotations(second)
    if a == b:
        raise ValueError('Independent reviewers must have different identities')
    overlap = sorted(left.keys() & right.keys())
    result = {'reviewers': [a, b], 'shared_outputs': len(overlap),
              'only_first': len(left.keys() - right.keys()), 'only_second': len(right.keys() - left.keys()),
              'dimensions': {}, 'disagreements': []}
    for dimension in DIMENSIONS:
        pairs = [(key, left[key]['ratings'][dimension], right[key]['ratings'][dimension]) for key in overlap]
        observed = [(key, x, y) for key, x, y in pairs if x is not None and y is not None]
        n = len(observed)
        result['dimensions'][dimension] = {'paired_n': n, 'missing_pairs': len(pairs) - n,
            'exact_agreement': sum(x == y for _, x, y in observed) / n if n else None,
            'mean_absolute_difference': sum(abs(x - y) for _, x, y in observed) / n if n else None}
        result['disagreements'] += [{'output_id': key, 'dimension': dimension, 'first': x, 'second': y}
                                    for key, x, y in observed if x != y]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = agreement(args.first, args.second)
    with args.output.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
