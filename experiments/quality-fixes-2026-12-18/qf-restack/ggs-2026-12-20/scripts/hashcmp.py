"""qf-restack: the desktop's new master against P by SHA-256, and the cutoff lines of its render.log.

    python -I hashcmp.py <run folder> <P master>
"""
import hashlib
import pathlib
import sys


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


run = pathlib.Path(sys.argv[1])
a, b = sha(run / 'master.tiff'), sha(sys.argv[2])
print('desktop master', run / 'master.tiff', (run / 'master.tiff').stat().st_size, a)
print('P master      ', sys.argv[2], b)
print('EQUAL' if a == b else 'DIFFERENT')
for line in (run / 'render.log').read_text(encoding='utf-8', errors='replace').splitlines():
    if 'event=optical-restore' in line or 'cutoffs R/G/B' in line or 'pinned hue' in line.lower():
        print('log:', line.strip()[:300])
for p in sorted(run.iterdir()):
    print('  %-32s %12d' % (p.name, p.stat().st_size))
