"""Export blinded reading material and two independent, empty annotation sheets."""
import argparse
import json
from pathlib import Path
import random
import shutil

from task_c_fixed_summary import DATA, ROOT, collect


def build(output):
    data = DATA.with_name('gemini-v1')
    _, blocks = collect(data)
    records = []
    for case in blocks:
        folder = ROOT / 'artifacts' / (data.name + '-' + case)
        review = max(folder.glob('review-*/review.jsonl'))
        for line in review.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            if row['answer']:
                records.append(row)
    if not records or len({r['output_id'] for r in records}) != len(records):
        raise ValueError('Missing or duplicate review outputs')
    random.Random(311).shuffle(records)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(ROOT / 'docs/report/HUMAN_EVALUATION.md', output / 'rubric.md')
    pages = ['# CS311 · Chấm độc lập', '',
             'Đọc rubric.md trước khi chấm. Mỗi người chỉ điền một tệp JSONL riêng.',
             'Điền reviewer, ratings và notes cho từng mã. Giữ nguyên output_id.',
             'Ghi lý do cho điểm hoặc để null. Tất cả nguồn dưới đây là giả lập.', '']
    sheets = []
    for row in records:
        answer = row['answer']
        query = row['user_input']
        context = {k:v for k,v in query.items() if k != 'query'}
        details = {k:v for k,v in answer.items() if k != 'text'}
        pages.extend(['## ' + row['output_id'], '', '**Yêu cầu**', '', query['query'],
                      '', '**Ngữ cảnh và bằng chứng**', '', '~~~~json',
                      json.dumps(dict(context, evidence=row['evidence']), ensure_ascii=False, indent=2),
                      '~~~~', '', '**Phản hồi**', '', answer.get('text') or '', '',
                      '~~~~json', json.dumps(details, ensure_ascii=False, indent=2), '~~~~', ''])
        sheets.append(json.dumps({k:row[k] for k in ('output_id', 'reviewer', 'ratings', 'notes')}))
    (output / 'README.md').write_text('\n'.join(pages), encoding='utf-8')
    for name in ('A', 'B'):
        (output / f'reviewer-{name}.jsonl').write_text('\n'.join(sheets)+'\n', encoding='utf-8')
    print(len(records), 'outputs for independent review')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    build(parser.parse_args().output)
