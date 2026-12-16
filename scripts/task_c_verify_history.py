"""Verify the local sanitized Gemini v1 archive without extracting or uploading it."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.live.security import digest


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(path):
    data = ROOT / 'evaluation/task_c/gemini-v1'
    metrics = json.loads((data / 'results/metrics.json').read_bytes())
    locks = json.loads((data / 'lock.json').read_bytes())
    require(set(metrics) == set(locks), 'Missing cases')
    report = {}
    with ZipFile(path) as archive:
        files = json.loads(archive.read('verification.json'))['sha256']
        require(len(archive.namelist()) == len(files)+1, 'Unexpected files')
        for name, expected in files.items():
            require(sha256(archive.read(name)).hexdigest() == expected, name)
        for case, block in metrics.items():
            manifest = json.loads(archive.read(f'{case}/portable-manifest.json'))
            identity = manifest['identity']
            require(digest(identity) == locks[case], case)
            require(manifest['original_identity_sha256'] == block['identity_sha256'], case)
            for name, expected in identity['source_sha256'].items():
                require(sha256(archive.read('source/'+name)).hexdigest() == expected, name)
            dataset = archive.read(identity['dataset_path']).replace(b'\r\n', b'\n')
            require(sha256(dataset).hexdigest() == identity['dataset_sha256'], 'Dataset mismatch')
            units = [archive.read(name) for name in files if name.startswith(case+'/units/')]
            require(sorted(sha256(u).hexdigest() for u in units) ==
                    sorted(a['artifact_sha256'] for a in block['attempts']), 'Output mismatch')
            usage = [json.loads(line) for line in archive.read(f'{case}/usage-final-0001.jsonl').splitlines()]
            ids = [key for u in units for key in json.loads(u)['request_ids']]
            require(len(set(ids)) == len(ids) == block['requests'], 'Request count mismatch')
            require(sorted(ids) == sorted(r['id'] for r in usage), 'Request references mismatch')
            require(all(r['experiment'] == manifest['experiment_id'] for r in usage), 'Mixed runs')
            require(sum(r['total_tokens'] for r in usage) == block['observed_tokens'], 'Usage mismatch')
            report[case] = dict(units=len(units), requests=len(ids), tokens=block['observed_tokens'],
                                matching_source_files=len(identity['source_sha256']))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    print(json.dumps(verify(parser.parse_args().archive), indent=2))
