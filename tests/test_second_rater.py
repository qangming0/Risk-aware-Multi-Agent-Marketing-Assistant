"""The second marking: blind, drawn without the first marks, and without effect on the official files."""
import json

import pytest

from evaluation import second_rater as again
from evaluation.threeway import run

ROWS = run.schedule(run.load_cases()['cases'])
ITEMS = ('Dữ kiện', 'Rủi ro')


@pytest.fixture
def folder(tmp_path):
    # As in the real runs: C gave no answer in any run of T5 and in one run of T7.
    runs = [dict(r, attempt=1, infrastructure='', answered=not (r['arm'] == 'C' and (r['case'] == 'T5' or (r['case'], r['repeat']) == ('T7', 2)))) for r in ROWS]
    items = [dict(code=r['code'], title=r['case'], answer='Trả lời </script>', ask='Hỏi', asks=[dict(name=i, rule='luật') for i in ITEMS])
             for r in runs if r['answered']]
    (tmp_path / 'runs.json').write_text(json.dumps(runs), encoding='utf-8')
    (tmp_path / 'phieu-cham.html').write_text('const DATA=' + json.dumps({'id': 'one', 'items': items}).replace('<', '\\u003c') + ',KEY=1', encoding='utf-8')
    (tmp_path / 'cham-diem.json').write_text(json.dumps({'id': 'one', 'marks': {i['code']: dict.fromkeys(ITEMS, 0) for i in items}}), encoding='utf-8')
    return tmp_path


def test_twelve_answers_cover_every_case_and_hide_setup_and_old_code(folder):
    items = again.make_form(folder)
    page, key = (folder / 'cham-lai/phieu-cham-lai.html').read_text(encoding='utf-8'), again.read(folder / 'cham-lai/ma.json')
    arm = {r['code']: r['arm'] for r in ROWS}
    assert sorted(arm[c] for c in key['codes'].values()) == ['A'] * 6 + ['C'] * 6
    assert {i['title'] for i in items} == {r['case'] for r in ROWS} and len(items) == 12
    assert '"arm"' not in page and not any(r['code'] in page for r in ROWS) and "a.download='cham-lai.json'" in page
    with pytest.raises(SystemExit):
        again.make_form(folder)


def test_draw_does_not_depend_on_marks_or_run_order(folder):
    runs = again.read(folder / 'runs.json')
    assert again.draw(runs) == again.draw(list(reversed(runs)))


def test_agreement_is_counted_and_official_files_stay(folder):
    names = [i['code'] for i in again.make_form(folder)]
    before = {p.name: p.read_bytes() for p in folder.glob('*.*')}
    marks = {n: dict.fromkeys(ITEMS, 0) for n in names}
    marks['B01'].update({'Rủi ro': 1, 'level': {'Rủi ro': 'nặng'}})
    given = {'id': again.read(folder / 'cham-lai/ma.json')['id'], 'marks': marks}
    (folder / 'cham-lai/cham-lai.json').write_text(json.dumps(given), encoding='utf-8')
    table, differ = again.make_result(folder, folder / 'cham-lai/cham-lai.json')
    assert (table[0]['same'], table[0]['marks']) == (23, 24) and [(d['name'], d['item']) for d in differ] == [('B01', 'Rủi ro')]
    assert before == {p.name: p.read_bytes() for p in folder.glob('*.*')}
    levels = again.read(folder / 'cham-lai/do-khop.json')['levels']
    assert levels[differ[0]['arm']] == {'nhẹ': 0, 'nặng': 1} and sum(sum(v.values()) for v in levels.values()) == 1
    assert 'thêm sau khi đã có kết quả chính thức' in (folder / 'cham-lai/DO_KHOP.md').read_text(encoding='utf-8')
    del marks['B01']['level']
    (folder / 'cham-lai/cham-lai.json').write_text(json.dumps(given), encoding='utf-8')
    with pytest.raises(SystemExit, match='B01 chưa chấm mức'):
        again.make_result(folder, folder / 'cham-lai/cham-lai.json')
    marks['B01']['level'] = {'Rủi ro': 'nặng'}
    del marks['B02']['Dữ kiện']
    (folder / 'cham-lai/cham-lai.json').write_text(json.dumps(given), encoding='utf-8')
    with pytest.raises(SystemExit, match='B02 chưa chấm'):
        again.make_result(folder, folder / 'cham-lai/cham-lai.json')


def test_kappa():
    assert again.kappa([(1, 1), (0, 0)]) == 1 and again.kappa([(1, 0), (0, 1)]) == -1 and again.kappa([(0, 0), (0, 0)]) is None
    assert again.kappa([(1, 1), (1, 0), (0, 0), (0, 0)]) == pytest.approx(0.5)
