"""Build an offline, self-contained human review form from the blind review pack."""
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parents[1] / 'evaluation/task_c/gemini-v1/review'


def build():
    rubric = [line.strip('|').split('|') for line in
              (BASE / 'rubric.md').read_text(encoding='utf8').splitlines() if line.startswith('|')][2:]
    rubric = [[s.strip() for s in row] for row in rubric]
    cases = []
    for block in (BASE / 'README.md').read_text(encoding='utf8').split('\n## ')[1:]:
        header, context, middle, details, _ = block.split('~~~~')
        key, _, query, _ = header.strip().split('\n\n')
        assert re.fullmatch('[0-9a-f]{20}', key)
        cases.append(dict(id=key, query=query, context=json.loads(context.removeprefix('json')),
                          answer=middle.strip().split('\n\n', 1)[1], details=json.loads(details.removeprefix('json'))))
    assert len(cases) == 18 and len(rubric) == 11
    for reviewer in 'AB':
        blank = [json.loads(line) for line in (BASE / f'reviewer-{reviewer}.jsonl').read_text().splitlines()]
        assert [c['id'] for c in cases] == [r['output_id'] for r in blank]
        assert all(list(r['ratings']) == [d[0] for d in rubric] for r in blank)
    template = Path(__file__).with_name('task_c_form.html').read_text(encoding='utf8')
    data = json.dumps([cases, rubric], ensure_ascii=False).replace('<', r'\u003c')
    (BASE / 'cham-diem.html').write_text(template.replace('/*DATA*/null', data), encoding='utf8', newline='\n')


if __name__ == '__main__':
    build()
