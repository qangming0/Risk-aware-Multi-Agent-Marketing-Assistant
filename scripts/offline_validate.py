"""Credential-free validation with socket guard; runtime artifacts live in a temp cwd.

Usage: .venv/bin/python scripts/offline_validate.py pytest [pytest arguments]
       .venv/bin/python scripts/offline_validate.py module evaluation.system [arguments]
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.hash_utils import sha256_text_file

def matches_integrity_hash(path, expected):
    raw = Path(path).read_bytes()
    return (hashlib.sha256(raw).hexdigest() == expected or
            sha256_text_file(path) == expected)


def verify_integrity():
    baseline = json.loads((ROOT / 'docs/development/v0.5.0-baseline-integrity.json').read_text(encoding='utf-8'))
    for path, digest in {**baseline['protected_hashes'], **baseline['original_tests']}.items():
        if not matches_integrity_hash(ROOT / path, digest):
            raise RuntimeError('Protected asset changed: ' + path)
    tree = ast.parse((ROOT / 'marketing_team/agents.py').read_text(encoding='utf-8'))
    prompt = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == 'ANALYZE' for t in n.targets))
    assert hashlib.sha256(prompt.strip().encode()).hexdigest() == baseline['coordinator_prompt_sha256']


def main():
    verify_integrity()
    for key in list(os.environ):
        if any(part in key.upper() for part in ('API_KEY', 'ACCESS_TOKEN', 'SECRET')) or key in (
                'LLM_PROVIDER', 'OPENAI_MODEL', 'GROQ_MODEL', 'OPENAI_SCHEMA_ENFORCEMENT'):
            os.environ.pop(key, None)
    os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    sys.dont_write_bytecode = True
    attempts = []
    def guard(event, args):
        if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr'):
            if event == 'socket.connect' and len(args) > 1:
                address = args[1]
                if isinstance(address, tuple) and address and address[0] in ('127.0.0.1', '::1'):
                    return
            attempts.append(event)
            raise RuntimeError('Offline validation forbids network operations')
    sys.addaudithook(guard)
    work = Path(tempfile.mkdtemp(prefix='cs311-offline-'))
    action, *args = sys.argv[1:]
    os.chdir(work)
    code = 0
    if action == 'pytest':
        import pytest
        selected = [str(ROOT / x) if x.startswith('tests') else x for x in args]
        if not any(x.startswith(str(ROOT / 'tests')) for x in selected):
            selected.insert(0, str(ROOT / 'tests'))
        code = pytest.main((selected or [str(ROOT / 'tests'), '-q']) +
                           ['-p', 'no:cacheprovider', '--basetemp', str(work / 'pytest')])
    elif action == 'module':
        module, *args = args
        sys.argv = [module, *args]
        try:
            runpy.run_module(module, run_name='__main__')
        except SystemExit as exc:
            code = exc.code or 0
    else:
        raise ValueError('Use pytest or module')
    verify_integrity()
    print(json.dumps({'offline_guard':True, 'external_network_attempts':len(attempts),
                      'protected_assets_verified':True, 'exit_code':code, 'runtime_directory':str(work)}))
    return code or (1 if attempts else 0)


if __name__ == '__main__':
    raise SystemExit(main())
