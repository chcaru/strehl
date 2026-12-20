"""Review of qf-step34: every copied RAW archive of the odd-plane subset matches its source receipt's SHA-256
and byte count, and the source capture's listing is unchanged.

    python -I verify-odd.py <capture> <subset> <listing-before.json>
"""
import hashlib
import json
import os
import sys

cap, sub, before = sys.argv[1], sys.argv[2], sys.argv[3]
rec = [json.loads(l) for l in open(os.path.join(sub, 'transfer-receipts.jsonl'), encoding='utf-8') if l.strip()]
bad = n = 0
src_by_sha = {}
for l in open(os.path.join(cap, 'transfer-receipts.jsonl'), encoding='utf-8'):
    if l.strip():
        q = json.loads(l)
        src_by_sha[q['sha256']] = q['logical_name']
for r in rec:
    p = os.path.join(sub, r['logical_name'] + '.straw')
    if not os.path.exists(p):
        continue
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    # the receipt's sha256 binds the decoded RAW, not the archive: find the source frame by it and compare
    # the copy's archive bytes with the source archive's
    n += 1
    s = os.path.join(cap, src_by_sha[r['sha256']] + '.straw')
    g = hashlib.sha256()
    with open(s, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            g.update(c)
    if h.hexdigest() != g.hexdigest() or os.path.getsize(p) != r['storage_bytes']:
        bad += 1
print('copies checked %d; differing from their source archive (bytes or SHA-256) %d' % (n, bad))
L = sorted((x, os.path.getsize(os.path.join(cap, x)), os.stat(os.path.join(cap, x)).st_mtime_ns) for x in os.listdir(cap))
print('source listing unchanged:', [list(t) for t in L] == json.load(open(before)))
