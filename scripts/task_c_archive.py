"""Create a local evidence bundle after the supervisor run. Do not distribute to reviewers."""
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

from task_c_fixed_summary import collect, DATA, ROOT, read


def archive(output):
    plan_dir = DATA.with_name('supervisor-v2')
    plan = read(plan_dir / 'candidate.json')
    _, blocks = collect(plan_dir)
    if blocks != read(plan_dir / 'results/metrics.json'):
        raise ValueError('Regenerate comparison in a fresh directory first')
    files = {}
    for name, expected in plan['source_sha256'].items():
        raw = (ROOT/name).read_bytes().replace(b'\r\n', b'\n')
        if sha256(raw).hexdigest() != expected:
            raise ValueError('Source differs from plan: ' + name)
        files['source/'+name] = raw
    dataset = (ROOT/plan['dataset']).read_bytes().replace(b'\r\n', b'\n')
    if sha256(dataset).hexdigest() != plan['dataset_sha256']:
        raise ValueError('Dataset changed')
    files[plan['dataset']] = dataset
    for item in ('candidate.json', 'results/metrics.json', 'results/comparison.csv'):
        files[item] = (plan_dir/item).read_bytes()
    for case in blocks:
        path = ROOT / 'artifacts' / ('supervisor-v2-' + case)
        manifest = read(path/'experiment.json')
        manifest.pop('ledger_path', None)
        manifest['original_identity_sha256'] = manifest.pop('identity_sha256')
        manifest['identity']['dataset_path'] = plan['dataset']
        manifest['portable_identity_sha256'] = plan['blocks'][case]['identity_sha256']
        files[case+'/portable-manifest.json'] = json.dumps(manifest, indent=2).encode()
        for pattern in ('units/*.json', 'usage-*.jsonl', 'summary-*.json', 'cases.jsonl'):
            for f in path.glob(pattern):
                files[case+'/'+f.relative_to(path).as_posix()] = f.read_bytes()
    secrets = []
    if (ROOT/'.env').exists():
        for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
            name, _, val = line.partition('=')
            val = val.strip().strip(chr(34)+chr(39))
            if name.strip().endswith(('_KEY', '_TOKEN', '_SECRET')) and len(val) >= 10:
                secrets.append(val.encode())
    for name, raw in files.items():
        if any(v in raw for v in secrets) or re.search(rb'(?i)C:[/\\]+Users|(?:bearer |AIza|gsk_|AQ\.|ghp_)[\w.-]{20,}', raw):
            raise ValueError('Sensitive data check failed in ' + name)
    checks = {k: sha256(b).hexdigest() for k, b in files.items()}
    with ZipFile(output, 'x', compression=ZIP_DEFLATED) as bundle:
        for name, raw in files.items():
            bundle.writestr(name, raw)
        bundle.writestr('sha256.json', json.dumps(checks, indent=2))
    with ZipFile(output) as bundle:
        if any(sha256(bundle.read(k)).hexdigest() != v for k, v in checks.items()):
            raise ValueError('Archive verification failed')
    print(len(checks), 'verified files')


if __name__ == '__main__':
    archive(ROOT/'artifacts/CS311-supervisor-v2.zip')
