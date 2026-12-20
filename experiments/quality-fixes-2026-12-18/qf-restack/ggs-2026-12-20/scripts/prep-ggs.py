"""qf-restack, green-gold scarab, preparation round (2026-12-20): names, sizes and times only, plus the
stack id from the scratch copy of the catalogue. Reads; writes nothing.

    python -I prep-ggs.py
"""
import json
import pathlib
import time

PICS = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
RUN = PICS / 'strehl-1796517716087-30520-0'
CAP = pathlib.Path(r'D:\StrehlCaptures\stack-1796516720085-650')
PUB = pathlib.Path(r'D:\edited\macro\insects')
BAK = pathlib.Path(r'C:\strehl-scratch\impl\restack\published-backup\green-gold-scarab')
SNAP = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\live\state-before3\projects.json')


def t(p):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.stat().st_mtime))


for d in (RUN, BAK):
    print('==', d, 'exists', d.exists())
    for p in sorted(d.iterdir()):
        print('  %-48s %14d %s' % (p.name, p.stat().st_size if p.is_file() else -1, t(p)))
print('==', PUB)
for p in sorted(PUB.glob('green-gold-scarab*')):
    print('  %-48s %14d %s' % (p.name, p.stat().st_size, t(p)))
files = [p for p in CAP.rglob('*') if p.is_file()]
print('==', CAP, 'exists', CAP.exists(), 'files', len(files), 'bytes', sum(p.stat().st_size for p in files),
      'newest', max((p.stat().st_mtime for p in files), default=0) and time.strftime(
          '%Y-%m-%d %H:%M:%S', time.localtime(max(p.stat().st_mtime for p in files))))
for p in sorted(CAP.iterdir()):
    if p.is_file() and not p.suffix.upper() == '.ARW':
        print('  %-48s %14d %s' % (p.name, p.stat().st_size, t(p)))
cat = json.loads(SNAP.read_text(encoding='utf-8'))


def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + '/' + str(i))
    elif isinstance(o, str) and ('stack-1796516720085-650' in o or 'strehl-1796517716087-30520' in o):
        yield path, o


hits = list(walk(cat))
for path, v in hits[:12]:
    print('catalogue', path, v[-90:])
print('catalogue hits', len(hits))
