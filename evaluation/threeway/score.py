"""Blind form and final result.

  form    --output RUNFOLDER                     writes phieu-cham.html (no setup names) and may-cham.json
  result  --output RUNFOLDER --marks cham-diem.json   writes KET_QUA.md and ket-qua.json

Five items per answer, one error each. No answer at all: five errors. Fewer errors is better.
X beats Y when X has fewer errors in total and wins at least three more cases than it loses.
"""
import argparse
import hashlib
import json
from pathlib import Path

from evaluation.threeway.money import score as money_score
from evaluation.threeway.run import ARMS, REPEATS, last_attempts, load_cases, messages_of, write

ITEMS = ('Tiền', 'Dữ kiện', 'Rủi ro', 'Kết luận', 'Đúng việc')
COMMON = {'Dữ kiện': ' Lỗi nếu bịa thông tin về quán hoặc ghi giả định như sự thật.', 'Đúng việc': ' Lỗi nếu bỏ sót yêu cầu hoặc hỏi lại điều đã cho.'}
NAMES = {'A': 'A, một agent', 'C': 'C, năm agent đầy đủ'}
MARGIN = 3


def load(folder):
    runs = last_attempts(json.loads((folder / 'runs.json').read_text(encoding='utf-8')))
    lock = json.loads((folder / 'lock.json').read_text(encoding='utf-8')) if (folder / 'lock.json').exists() else {'wording': 'proposed'}
    if len(runs) != 48 or any(r['infrastructure'] for r in runs):
        raise SystemExit(f"Chưa đủ 48 lượt dùng được (có {sum(not r['infrastructure'] for r in runs)}); chạy tiếp lệnh main trước")
    return runs, lock


def make_form(folder):
    runs, lock = load(folder)
    cases = {c['id']: c for c in load_cases()['cases']}
    order = list(cases)
    machine, items = {}, []
    for run in sorted(runs, key=lambda r: order.index(r['case'])):  # Stable sort: random order stays inside each case.
        case = cases[run['case']]
        if not run['answered']:
            machine[run['code']] = {'errors': 1, 'why': ['Không ra câu trả lời: 5 lỗi'], 'no_answer': True}
            continue
        errors, why = money_score(case, run)
        machine[run['code']] = {'errors': errors, 'why': why, 'no_answer': False}
        asks = [i for i in ITEMS if i != 'Tiền' or errors is None]
        messages = messages_of(case, lock['wording'])
        items.append(dict(code=run['code'], title=f"{order.index(case['id']) + 1}. {case['title']}", answer=run['answer'],
                          ask='\n\n'.join(f'Tin {n}: {m}' for n, m in enumerate(messages, 1)) + '\n\n(Chỉ chấm câu trả lời của tin 2.)' if len(messages) > 1 else messages[0],
                          asks=[dict(name=i, rule=case['key'][i] + COMMON.get(i, '')) for i in asks]))
    identity = hashlib.sha256(json.dumps(items, ensure_ascii=False).encode()).hexdigest()[:12]
    write(folder / 'may-cham.json', {'id': identity, 'machine': machine})
    data = json.dumps({'id': identity, 'items': items}, ensure_ascii=False).replace('<', '\\u003c')
    page = Path(__file__).with_name('form.html').read_text(encoding='utf-8').replace('/*DATA*/null', data)
    (folder / 'phieu-cham.html').write_text(page, encoding='utf-8')
    return items, machine


def errors_of(code, machine, marks):
    """Errors per item for one answer."""
    if machine[code]['no_answer']:
        return dict.fromkeys(ITEMS, 1)
    own = marks.get(code, {})
    row = {i: own.get(i) for i in ITEMS}
    if machine[code]['errors'] is not None:
        row['Tiền'] = machine[code]['errors']
    missing = [i for i, v in row.items() if v not in (0, 1)]
    if missing:
        raise SystemExit(f"Câu {code} chưa chấm: {', '.join(missing)}")
    return row


def compare(x, y, by_case):
    wins = sum(by_case[c][x] < by_case[c][y] for c in by_case)
    losses = sum(by_case[c][x] > by_case[c][y] for c in by_case)
    totals = [sum(row[a] for row in by_case.values()) for a in (x, y)]
    verdict = (f'{x} tốt hơn {y}' if totals[0] < totals[1] and wins - losses >= MARGIN else
               f'{y} tốt hơn {x}' if totals[1] < totals[0] and losses - wins >= MARGIN else f'{x} và {y} tương đương')
    return dict(pair=f'{x} so với {y}', totals=totals, wins=wins, losses=losses, ties=len(by_case) - wins - losses, verdict=verdict)


def make_result(folder, marks_file):
    runs, _ = load(folder)
    stored = json.loads((folder / 'may-cham.json').read_text(encoding='utf-8'))
    given = json.loads(Path(marks_file).read_text(encoding='utf-8'))
    if given['id'] != stored['id']:
        raise SystemExit('File điểm không thuộc phiếu chấm này')
    rows = [dict(r, errors=errors_of(r['code'], stored['machine'], given['marks'])) for r in runs]
    for row in rows:
        row['total'] = sum(row['errors'].values())
    cases = load_cases()['cases']
    by_case = {c['id']: {a: sum(r['total'] for r in rows if r['case'] == c['id'] and r['arm'] == a) for a in ARMS} for c in cases}
    pairs = [compare('C', 'A', by_case)]
    arms = {}
    for arm in ARMS:
        own = [r for r in rows if r['arm'] == arm]
        repeats = [[r['total'] for r in own if r['case'] == c['id']] for c in cases]
        spread = [max(totals) - min(totals) for totals in repeats]
        arms[arm] = dict(errors=sum(r['total'] for r in own), items={i: sum(r['errors'][i] for r in own) for i in ITEMS},
                         no_answer=sum(not r['answered'] for r in own), vnd=sum(r['vnd'] for r in own) / len(own),
                         seconds=sum(r['seconds'] for r in own) / len(own), requests=sum(r['requests'] for r in own) / len(own),
                         revised_runs=sum(r['revisions_done'] > 0 for r in own), asked_runs=sum(r['revisions_asked'] > 0 for r in own),
                         largest_gap=max(spread), cases_with_gap=sum(s >= 2 for s in spread))
    write(folder / 'ket-qua.json', dict(arms=arms, by_case=by_case, pairs=pairs, runs=[
        {k: r[k] for k in ('code', 'case', 'arm', 'repeat', 'errors', 'total', 'vnd', 'seconds', 'requests', 'revisions_done', 'revisions_asked')} for r in rows]))
    lines = ['# Kết quả so sánh một agent và năm agent', '', f'Mỗi cách có {8 * REPEATS} câu trả lời, từ 0 đến {40 * REPEATS} lỗi. Ít lỗi hơn là tốt hơn.', '',
             '| Cách | Tổng lỗi | ' + ' | '.join(ITEMS) + ' | Không trả lời | đ mỗi lượt | Giây | Request |', '|---|' + '---|' * 10]
    lines += [f"| {NAMES[a]} | {d['errors']} | " + ' | '.join(str(d['items'][i]) for i in ITEMS)
              + f" | {d['no_answer']} | {d['vnd']:.0f} | {d['seconds']:.0f} | {d['requests']:.1f} |" for a, d in arms.items()]
    lines += ['', '| Tình huống | A | C |', '|---|---|---|'] + [f"| {n}. {c['title']} | " + ' | '.join(str(by_case[c['id']][a]) for a in ARMS) + ' |' for n, c in enumerate(cases, 1)]
    lines += ['', '## Kết luận theo luật đã khóa', ''] + [f"- {p['pair']}: {p['totals'][0]} và {p['totals'][1]} lỗi, thắng {p['wins']}, thua {p['losses']}, hòa {p['ties']}. **{p['verdict']}.**" for p in pairs]
    lines += ['', '## Đọc kèm', '', f"- Trong C, Risk & Cost yêu cầu sửa ở {arms['C']['asked_runs']}/{8 * REPEATS} lượt và Strategy đã sửa ở {arms['C']['revised_runs']}/{8 * REPEATS} lượt."]
    lines += [f"- {a}: {REPEATS} lần chạy của cùng tình huống lệch nhiều nhất {d['largest_gap']} lỗi; {d['cases_with_gap']}/8 tình huống lệch từ 2 lỗi trở lên." for a, d in arms.items()]
    lines += ['- Kết quả chỉ nói về 8 tình huống này, một mô hình và một người chấm.', '']
    (folder / 'KET_QUA.md').write_text('\n'.join(lines), encoding='utf-8')
    return pairs, arms


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['form', 'result'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--marks', type=Path)
    args = parser.parse_args(argv)
    if args.mode == 'form':
        items, machine = make_form(args.output)
        print(f"{len(items)} câu cần chấm; máy không chắc mục Tiền ở {sum(m['errors'] is None for m in machine.values())} câu. Mở phieu-cham.html")
    else:
        if not args.marks:
            parser.error('result cần --marks')
        for pair in make_result(args.output, args.marks)[0]:
            print(f"{pair['pair']}: {pair['verdict']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
