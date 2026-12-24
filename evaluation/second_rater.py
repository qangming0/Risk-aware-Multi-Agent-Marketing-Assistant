"""A second person marks 12 of the 44 answers again without knowing the setup. Free; it changes no official file.

  form    --output RUNFOLDER                        writes cham-lai/phieu-cham-lai.html (send only this file) and cham-lai/ma.json (keep)
  result  --output RUNFOLDER --marks cham-lai.json  writes cham-lai/DO_KHOP.md and cham-lai/do-khop.json

The 12 answers are drawn with a fixed seed, never by looking at the first marks: six of each setup, all eight cases.
They get new codes, because the first codes are already published next to their setup.
The official result stays as it is, whatever the second marks say.
The second rater also calls each error minor or serious. This was added on 24/12/2026 after the official result was known,
so it is a side analysis and the report says so.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

from evaluation.threeway.run import ARMS, last_attempts, write
from evaluation.threeway.score import ITEMS

SEED = 20261225
PER_ARM = 6
LEVELS = ('nhẹ', 'nặng')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def first_form(folder):
    """The questions and answers exactly as the first rater saw them."""
    page = (folder / 'phieu-cham.html').read_text(encoding='utf-8')
    return json.JSONDecoder().raw_decode(page, page.index('const DATA=') + len('const DATA='))[0]


def draw(runs):
    """Codes of six answers of each setup that together cover every case. Needs no marks."""
    rng = random.Random(SEED)
    codes = {}
    for run in sorted(runs, key=lambda r: r['code']):
        if run['answered']:
            codes.setdefault(run['case'], {}).setdefault(run['arm'], []).append(run['code'])
    cases = sorted(codes)
    rng.shuffle(cases)
    single = [c for c in cases if len(codes[c]) == 1]  # Only one setup answered: that answer is needed to cover the case.
    double = [c for c in cases if len(codes[c]) == 2]
    chosen = [(c, a) for c in single for a in codes[c]]
    both = 2 * PER_ARM - len(cases)
    chosen += [(c, a) for c in double[:both] for a in ARMS]
    for case in double[both:]:
        chosen.append((case, min(ARMS, key=lambda a: sum(b == a for _, b in chosen))))
    if any(sum(b == a for _, b in chosen) != PER_ARM for a in ARMS):
        raise SystemExit('Không chọn được 6 câu mỗi cách phủ đủ các tình huống')
    picked = [rng.choice(codes[c][a]) for c, a in chosen]
    rng.shuffle(picked)
    return picked


def make_form(folder):
    target = folder / 'cham-lai'
    if target.exists():
        raise SystemExit('Đã có phiếu chấm lại; không tạo lại để tránh đổi câu')
    first = first_form(folder)
    by_code = {i['code']: i for i in first['items']}
    picked = draw(last_attempts(read(folder / 'runs.json')))
    picked.sort(key=lambda c: by_code[c]['title'])  # Stable: random order stays inside each case.
    names = {f'B{n:02}': code for n, code in enumerate(picked, 1)}
    items = [{**by_code[code], 'code': name} for name, code in names.items()]
    identity = hashlib.sha256(json.dumps(items, ensure_ascii=False).encode()).hexdigest()[:12]
    data = json.dumps({'id': identity, 'items': items}, ensure_ascii=False).replace('<', '\\u003c')
    page = Path(__file__).with_name('second_rater.html').read_text(encoding='utf-8').replace('/*DATA*/null', data)
    target.mkdir()
    (target / 'phieu-cham-lai.html').write_text(page, encoding='utf-8')
    write(target / 'ma.json', {'id': identity, 'first_id': first['id'], 'codes': names})
    return items


def kappa(pairs):
    """Cohen's kappa for yes/no marks; None when both raters gave one and the same mark everywhere."""
    n = len(pairs)
    same = sum(a == b for a, b in pairs) / n
    p, q = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = p * q + (1 - p) * (1 - q)
    return None if chance == 1 else (same - chance) / (1 - chance)


def make_result(folder, marks_file):
    key, second, first = read(folder / 'cham-lai/ma.json'), read(Path(marks_file)), read(folder / 'cham-diem.json')
    if second['id'] != key['id'] or first['id'] != key['first_id']:
        raise SystemExit('File điểm không thuộc phiếu chấm này')
    arm = {r['code']: r['arm'] for r in read(folder / 'runs.json')}
    asks = {i['code']: [a['name'] for a in i['asks']] for i in first_form(folder)['items']}
    rows = []
    for name, code in key['codes'].items():
        for item in asks[code]:
            pair = first['marks'].get(code, {}).get(item), second['marks'].get(name, {}).get(item)
            if any(v not in (0, 1) for v in pair):
                raise SystemExit(f'Câu {name} chưa chấm: {item}')
            level = (second['marks'][name].get('level') or {}).get(item) if pair[1] else None
            if pair[1] and level not in LEVELS:
                raise SystemExit(f'Câu {name} chưa chấm mức nhẹ hoặc nặng: {item}')
            rows.append(dict(name=name, code=code, arm=arm[code], item=item, first=pair[0], second=pair[1], level=level))

    def line(label, part):
        pairs = [(r['first'], r['second']) for r in part]
        value = kappa(pairs)
        return dict(label=label, marks=len(pairs), same=sum(a == b for a, b in pairs), kappa=None if value is None else round(value, 2),
                    first=sum(a for a, _ in pairs), second=sum(b for _, b in pairs))
    table = [line('Tất cả', rows)] + [line(i, part) for i in ITEMS if (part := [r for r in rows if r['item'] == i])]
    table += [line('Cách ' + a, [r for r in rows if r['arm'] == a]) for a in ARMS]
    differ = [r for r in rows if r['first'] != r['second']]
    levels = {a: {v: sum(r['arm'] == a and r['level'] == v for r in rows) for v in LEVELS} for a in ARMS}
    write(folder / 'cham-lai/do-khop.json', dict(table=table, differ=differ, levels=levels))
    lines = ['# Độ khớp giữa hai người chấm', '', f"{len(key['codes'])} câu, {len(rows)} mục được cả hai người chấm. Kết quả chính thức không đổi.", '',
             '| Nhóm | Số mục | Chấm giống nhau | Tỉ lệ | Kappa | Lỗi, người 1 | Lỗi, người 2 |', '|---|---|---|---|---|---|---|']
    lines += [f"| {t['label']} | {t['marks']} | {t['same']} | {100 * t['same'] / t['marks']:.0f}% | {'không tính được' if t['kappa'] is None else t['kappa']} | "
              f"{t['first']} | {t['second']} |" for t in table]
    lines += ['', '## Lỗi nhẹ và lỗi nặng (phân tích phụ)', '',
              'Phần này được thêm sau khi đã có kết quả chính thức, chỉ dựa trên người chấm thứ hai và không thay điểm chính thức.',
              'Mẫu chỉ gồm câu có trả lời, nên không có các lượt không ra câu trả lời. Lỗi mục Tiền do máy chấm cũng không được phân mức.', '',
              f'| Cách ({PER_ARM} câu mỗi cách) | Lỗi nhẹ | Lỗi nặng | Số câu có lỗi nặng |', '|---|---|---|---|']
    lines += [f"| {a} | {levels[a]['nhẹ']} | {levels[a]['nặng']} | {len({r['name'] for r in rows if r['arm'] == a and r['level'] == 'nặng'})} |" for a in ARMS]
    lines += ['', '## Các mục chấm khác nhau', '', '| Câu | Mã cũ | Cách | Mục | Người 1 | Người 2 | Mức, người 2 |', '|---|---|---|---|---|---|---|']
    lines += [f"| {r['name']} | {r['code']} | {r['arm']} | {r['item']} | {r['first']} | {r['second']} | {r['level'] or '-'} |" for r in differ] + ['']
    (folder / 'cham-lai/DO_KHOP.md').write_text('\n'.join(lines), encoding='utf-8')
    return table, differ


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['form', 'result'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--marks', type=Path)
    args = parser.parse_args(argv)
    if args.mode == 'form':
        print(f"{len(make_form(args.output))} câu. Chỉ gửi file cham-lai/phieu-cham-lai.html cho người chấm")
        return 0
    if not args.marks:
        parser.error('result cần --marks')
    total = make_result(args.output, args.marks)[0][0]
    print(f"Giống nhau {total['same']}/{total['marks']} mục, kappa {total['kappa']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
