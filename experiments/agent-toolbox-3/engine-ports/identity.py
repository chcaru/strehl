"""The control of the whole port: each neutral program's whole render beside the render without a program.

    python -B identity.py
Equal means the same bytes in the file. Where two differ: how many values, and by how much. `c2-broken` has a fault put
back on purpose and must differ. Prints a table row per arm, with the chunks and accumulators the log itself states.
"""
import hashlib
import pathlib
import re
import numpy as np
import tifffile

G = pathlib.Path('G:/strehl-work/tb3-engine-ports')
ARMS = [('c2-three', 'c2-none', 'equal'), ('c2-share', 'c2-none', 'equal'), ('c2-light-vote', 'c2-none', 'equal'),
        ('c2-broken', 'c2-none', 'differ'), ('c1-three', 'c1-none', 'equal'), ('r-light-vote', 'r-none', 'equal'),
        ('r-none', 'off', 'equal'), ('c2-none', 'plain', 'equal'), ('c1-none', 'c2-none', 'either')]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def said(tag):
    p = G / 'work' / tag / 'stack.log'
    if not p.exists():
        return 'log gone'
    t = p.read_text(encoding='utf-8', errors='replace')
    chunks = re.findall(r'(\d+) canonical chunks', t)
    hand = re.findall(r'hand +: \S*?([\w-]+\.wgsl) \(([^;]*)', t)
    return 'chunks %s; program %s' % (chunks[-1] if chunks else '?', ' '.join(hand[-1]) if hand else 'none')


bad = 0
for a, b, want in ARMS:
    pa, pb = (G / 'out' / x / 'master.tiff' for x in (a, b))
    if not (pa.exists() and pb.exists()):
        print('%-14s %-8s not run' % (a, b))
        bad += 1
        continue
    same = sha(pa) == sha(pb)
    line = 'EQUAL' if same else 'DIFFERS'
    if not same:
        x, y = (tifffile.memmap(p, mode='r') for p in (pa, pb))
        n, worst, rel = 0, 0.0, []
        for r in range(0, x.shape[0], 256):
            u, v = np.asarray(x[r:r + 256], 'f8'), np.asarray(y[r:r + 256], 'f8')
            d = np.abs(u - v)
            n += np.count_nonzero(d)
            worst = max(worst, d.max())
            rel.append((d.sum(2) / np.maximum(np.abs(v).sum(2), 1e-6))[::8, ::8].ravel())
        rel = np.concatenate(rel)
        line += ' in %.1f %% of the values; median %.2g %%, 99th %.2g %% of the light; largest %.3g' % (
            100 * n / x.size, 100 * np.median(rel), 100 * np.percentile(rel, 99), worst)
    ok = want == 'either' or same == (want == 'equal')
    bad += not ok
    print('%-14s against %-8s %s [%s] %s | %s' % (a, b, 'as it must be' if ok else 'NOT AS IT MUST BE', want, line, said(a)))
print('failed or not run: %d of %d' % (bad, len(ARMS)))
