"""SHA-256 of files, read in 16 MiB chunks (low memory).

    python -I sha.py <file> [...]
"""
import hashlib
import sys

for p in sys.argv[1:]:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    print(h.hexdigest(), p)
