"""qf-step34: check that every RAW archive copied into a subset folder is byte-identical to a source archive
(the receipts' sha256 is of the decoded RAW, not of the stored `.straw` archive, so the copies are compared
with the source files themselves), and that the source capture's listing (name, size, mtime) is unchanged
against a listing taken before the copy.

    python -I verify-subset.py <source dir> <listing-before.json> <subset dir> [<subset dir> ...]
"""
import hashlib
import json
import os
import pathlib
import sys


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


src = pathlib.Path(sys.argv[1])
before = json.load(open(sys.argv[2], encoding='utf-8'))
src_hash = {sha(p): p.name for p in sorted(src.glob('frame-*.ARW.straw'))}
print('source archives', len(src_hash))
for sub in map(pathlib.Path, sys.argv[3:]):
    copies = sorted(sub.glob('frame-*.ARW.straw'))
    missing = [p.name for p in copies if sha(p) not in src_hash]
    print(sub.name, 'copies', len(copies), 'not byte-identical to any source archive', len(missing), missing[:3])
d = str(src)
now = [[x, os.stat(os.path.join(d, x)).st_size, os.stat(os.path.join(d, x)).st_mtime_ns] for x in sorted(os.listdir(d))]
print('source listing unchanged:', now == before, len(now))
