import hashlib

from evaluation.hash_utils import sha256_text_file
from scripts.offline_validate import matches_integrity_hash


def test_text_hash_matches_lf_reference_for_crlf_file(tmp_path):
    path = tmp_path / 'asset.txt'
    path.write_bytes(b'line one\r\nline two\r\n')
    expected = hashlib.sha256(b'line one\nline two\n').hexdigest()

    assert sha256_text_file(path) == expected


def test_text_hash_preserves_raw_hash_when_already_matching(tmp_path):
    path = tmp_path / 'asset.txt'
    path.write_bytes(b'line one\r\nline two\r\n')
    expected = hashlib.sha256(path.read_bytes()).hexdigest()

    assert matches_integrity_hash(path, expected)
