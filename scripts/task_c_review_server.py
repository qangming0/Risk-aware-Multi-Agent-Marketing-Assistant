"""Serve only blinded Supervisor v2 responses on loopback. Ratings stay in the browser."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.task_c_supervisor_plan import ROOT, DATA, PROPOSAL, digest


def responses():
    cases = []
    for case, block in json.loads(PROPOSAL.read_bytes())['blocks'].items():
        folder = ROOT / 'artifacts' / ('supervisor-v2-' + case)
        review = folder / 'review-0001'
        if not (review / 'rubric.md').exists():
            break
        manifest = json.loads((folder / 'experiment.json').read_bytes())
        identity = manifest['identity']
        if digest(identity) != manifest['identity_sha256']:
            raise ValueError('Invalid manifest')
        identity['dataset_path'] = 'evaluation/task_c/fixed-v2/cases.vi.json'
        if digest(identity) != block['identity_sha256']:
            raise ValueError('Unexpected experiment')
        for line in (review / 'review.jsonl').read_text(encoding='utf8').splitlines():
            row = json.loads(line)
            if not row['answer']:
                continue
            details = row['answer'].copy()
            context = row['user_input'].copy()
            query = context.pop('query')
            context['evidence'] = row['evidence']
            cases.append(dict(id=row['output_id'], query=query, context=context,
                              answer=details.pop('text') or '', details=details))
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate outputs')
    return cases


def page(cases):
    if not cases:
        return ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="10">'
                '<title>C03 · Supervisor v2</title><main style="max-width:620px;margin:15vh auto;'
                'font:18px/1.6 Segoe UI;color:#174b42"><b>CS311 · C03</b><h1>Đang chuẩn bị phiếu đầu tiên</h1>'
                '<p>Trang tự cập nhật mỗi 10 giây sau khi có phản hồi đã ẩn tên cấu hình. '
                'Bạn có thể giữ tab này mở.</p></main>')
    rubric = [[v.strip() for v in line.strip('|').split('|')] for line in
              (DATA/'gemini-v1/review/rubric.md').read_text(encoding='utf8').splitlines() if line.startswith('|')][2:]
    data = json.dumps([cases, rubric, 'supervisor-v2'], ensure_ascii=False).replace('<', r'\u003c')
    template = Path(__file__).with_name('task_c_form.html').read_text(encoding='utf8')
    return template.replace('Chấm độc lập', 'C03 · Supervisor v2').replace('/*DATA*/null', data)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}' or self.path not in ('/', '/responses'):
            self.send_error(404)
            return
        try:
            cases = responses()
            html = self.path == '/'
            content = (page(cases) if html else json.dumps(cases)).encode('utf8')
        except (OSError, ValueError, KeyError):
            self.send_error(503)
            return
        self.send_response(200)
        self.send_header('Content-Type', ('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(content)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path)
    args = parser.parse_args()
    if args.export:
        cases = responses()
        if not cases:
            raise SystemExit('No review outputs yet')
        with args.export.open('x', encoding='utf8', newline='\n') as dest:
            dest.write(page(cases))
    else:
        ThreadingHTTPServer(('127.0.0.1', 8311), Handler).serve_forever()
