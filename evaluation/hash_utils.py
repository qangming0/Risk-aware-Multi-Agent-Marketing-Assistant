import hashlib
from pathlib import Path


def sha256_text_file(path):
    content=Path(path).read_bytes().replace(b'\r\n',b'\n')
    return hashlib.sha256(content).hexdigest()
