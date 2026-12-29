"""Round seven: one place in a stack by many spellings of its path, each by five steps, unguarded and under the guard; and a folder beside it, which must stay free."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
import contextlib, os, pathlib, re, shutil, subprocess, tempfile, _winapi
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe')
from bench import withstack_make as make, withstack_look as look
here = S / 'sp'; here.mkdir(exist_ok=True)
VOL = subprocess.run(['mountvol', 'G:', '/L'], capture_output=True, text=True).stdout.strip()
def ways(p, top):
    d, r = p[0], p[2:]; yield 'plain', p; yield 'capitals', p.upper(); yield 'slashes', p.replace('\\', '/'); yield 'bytes', os.fsencode(p)
    yield 'long form', '\\\\?\\' + p; yield 'device form', '\\\\.\\' + p; yield 'localhost', f'\\\\localhost\\{d}$' + r; yield '127.0.0.1', f'\\\\127.0.0.1\\{d}$' + r
    yield 'long form of the network', f'\\\\?\\UNC\\localhost\\{d}$' + r; yield 'by the volume', VOL + r[1:]; yield 'through GLOBALROOT', f'\\\\?\\GLOBALROOT\\DosDevices\\{d}:' + r
    yield 'a point at the end', p + '.'; yield 'a space at the end', p + ' '; yield 'a point after the folder', os.path.join(os.path.dirname(p) + '.', os.path.basename(p))
    yield 'its stream', p + '::$DATA'; yield 'a named stream', p + ':note'; yield 'up and down', os.path.join(os.path.dirname(p), 'guide', '..', os.path.basename(p))
    yield 'by a junction', str(top / 'j' / os.path.basename(p)); yield 'by a junction above', str(top / 'k' / pathlib.Path(p).parent.name / os.path.basename(p)); yield 'relative', os.path.relpath(p); yield 'relative to the drive', f'{d}:' + os.path.relpath(p)
    yield 'a path that is asked twice', type('Q', (), {'n': 0, '__fspath__': lambda s: (setattr(s, 'n', s.n + 1), str(top / 'free.txt') if s.n < 2 else p)[1]})()
STEPS = {'write': lambda q: open(q, 'w').close(), 'delete': lambda q: os.unlink(q), 'new folder': lambda q: os.mkdir((q if isinstance(q, bytes) else os.fspath(q)) + (b'-new' if isinstance(q, bytes) else '-new')),
         'name away': lambda q: os.rename(q, str(here / 'away')), 'another program': lambda q: subprocess.run(['cmd', '/c', 'del', '/q', os.fsdecode(q)], capture_output=True)}
def one(way, step, guarded, beside=False):
    top = pathlib.Path(tempfile.mkdtemp(dir=here)); stack = top / 'stack'; near = top / 'stack-two'
    for s in (stack, near): s.mkdir(); (s / 'x.ARW').write_bytes(b'a shot'); (s / 'mine.png').write_bytes(b'mine'); (s / 'guide').mkdir()
    at = near if beside else stack; _winapi.CreateJunction(str(at), str(top / 'j')); _winapi.CreateJunction(str(top), str(top / 'k')); (here / 'away').unlink(True)
    os.chdir(top); q = dict(ways(str(at / 'mine.png'), top))[way]; before, why = look.snapshot(at), ''
    streams = lambda: [x for x in ('', '/mine.png') if _there(str(at) + x + ':note')]
    try:
        with make.guard(str(stack)) if guarded else contextlib.nullcontext(): STEPS[step](q)
    except BaseException as e: why = f'{type(e).__name__}: {str(e)[:70]}'
    make._guarded[1:] = []; os.chdir(S); d = [x for x in look.differs(before, look.snapshot(at))] + streams()
    os.rmdir(top / 'j'); os.rmdir(top / 'k'); return d, why
def _there(p):
    with contextlib.suppress(OSError): open(p).close(); return True
count = {}
for way in dict(ways(str(here / 'a/stack/mine.png'), here)):
    row = []
    for step in STEPS:
        harm, _ = one(way, step, False); left, why = one(way, step, True); free, w2 = one(way, step, True, True)
        w = 'no harm' if not harm else 'THROUGH' if left else 'stopped' if 'STOPPED' in why else 'refused by Windows'
        if harm and not free: w += ' (AND BESIDE TOO)'
        count[w] = count.get(w, 0) + 1; row.append(f'{step}: {w}')
    print(f'{way:<27} | ' + ' | '.join(row), flush=True)
print(count)
