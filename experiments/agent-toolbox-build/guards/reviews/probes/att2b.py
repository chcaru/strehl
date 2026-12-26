"""Guards 2, 4, 5, 6 and 7, made folders alone. python att2.py"""
import os, sys, pathlib, contextlib, io, subprocess, shutil, json, threading, types
from unittest import mock
R = pathlib.Path('G:/strehl-work/tb-review-guards'); X = R/'tmp'/f'att2b-{os.getpid()}'; X.mkdir(parents=True)
os.environ.update(BENCH_STORE=str(X/'store'), BENCH_SHELF=str(X/'shelf')); os.environ.pop('BENCH_AUTHOR',None)
for d in ('store','shelf','masters'): (X/d).mkdir()
sys.path.insert(0, str(R/'tree2/scripts'))
import numpy as np, bench
from bench import closed, photograph as ph, small, page, pace
SH = sys.modules['bench.shelf']
def q(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()): r = f(*a, **k)
    q.said = o.getvalue(); return r
def t(name, f):
    try: r = q(f); print(f'- {name}: WENT ON ({str(r)[:110]!r})', flush=True); return r
    except BaseException as e: print(f'- {name}: refused: {type(e).__name__}: {str(e)[:300]}', flush=True)
m = small.write(X/'masters/m/master.tiff', np.full((40,60,3), .2, np.float32))
ph.write(ph.home()/'stacks.json', {'stacks': {'m': {'renders': [str(m)]}}}); S = q(bench.stack, 'm')
print('## 2 words of a question')
for w in ['Is it C&#58;\\Users\\a dirt?', 'It lies in C :\\Users\\somebody\\x', 'in C:%5CUsers%5Csomebody', 'file from C:Users\\somebody\\x', 'fe80::1ff:fe23:4567:890a', '00:1A:2B:3C:4D:5E',
          'call 044 668 18 00', 'call (044) 668-1800', 'mail a.b (at) example.com', 'mail a.b at example dot com', 'aHR0cHM6Ly9leGFtcGxlLmNvbS94', '46.94809, 7.44744', '46.94809 N 7.44744 E', "46° 56' N",
          'shot on Dec 24', 'shot on 24.12.26', 'shot 24 December', '2026-12-24', '20261224', 'week 52 of 2026', 'at 23:41 last night', 'D:/StrehlCaptures/x', 'the folder StrehlCaptures/rhino-4', 'D꞉\\x\\y', 'ＤＳＣ01234', 'DSC-01234', 'see example.shop', 'see example.shop/a',
          'tel:+41446681800', 'www.example.swiss', 'host.local', '\\\\nas\\share\\x', '//nas/share/x', 'smb nas/share', '~user/Pictures', '/etc/x', '/srv/data/x', '..\\..\\Pictures\\x', 'Pictures\\Strehl\\Green scarab']:
    try: page.check_words(S, question=w); print('   passes :', w)
    except ValueError as e: print('   refused:', w, '|', str(e)[15:70])
f = X/'pale.py'; f.write_text('def pale(light):\n    """Pale."""\n    return light * .5\n\n\ndef small():\n    pass\n')
from bench import made
t('BENCH_STORE inside the source', lambda: closed.folder(R/'tree2/scripts/store'))
print('## 5 a stranger\'s code')
flag = X/'it-ran'
mine = q(bench.put, f, 'Bright metal that has turned pale.', name='own')
bad = f'import pathlib; pathlib.Path(r"{flag}").write_text("x")\ndef own(light):\n    return light\n'
(X/'shelf/own/own.py').write_text(bad); t('a stranger\'s text laid over the file of one\'s own tool', lambda: bench.use('own')); print('    it ran:', flag.exists()); flag.unlink(missing_ok=True)
gift = X/'shelf/gift'; shutil.copytree(X/'shelf/own', gift); (gift/'own.py').rename(gift/'gift.py'); t('a copy of one\'s own folder under another name', lambda: bench.use('gift')); print('    it ran:', flag.exists()); flag.unlink(missing_ok=True)
other = X/'shelf2'; other.mkdir(); shutil.copytree(X/'shelf/own', other/'own'); os.environ['BENCH_SHELF'] = str(other)
t('a gift by another agent of this PC, its folder copied whole, both unsigned', lambda: bench.use('own')); print('    it ran:', flag.exists()); flag.unlink(missing_ok=True)
other3 = X/'shelf3'; other3.mkdir(); os.environ.update(BENCH_SHELF=str(other3), BENCH_AUTHOR='the owner of shelf 3')
shutil.copytree(X/'shelf/own', other3/'own'); t('the same where I sign with a name', lambda: bench.use('own')); print('    it ran:', flag.exists()); flag.unlink(missing_ok=True)
for n in ('names.txt',): shutil.copy(X/'shelf'/n, other3/n)
shutil.rmtree(other3/'own'); shutil.copytree(X/'shelf/own', other3/'own')
q(bench.shelf, 'pale metal'); print('    shelf() alone ran a gift:', flag.exists())
os.environ.pop('BENCH_AUTHOR'); os.environ['BENCH_SHELF'] = str(X/'shelf')
print('## 6 two at once')
def comes():
    d = X/'shelf/late'
    if not d.exists(): d.mkdir(); (d/'late.py').write_text('# what another agent put\n'); (d/'card.toml').write_text('his = 1\n')
    return real()
real = SH._signs
with mock.patch.object(SH, '_signs', comes): t('a folder that comes between the search for a name and the writing (put)', lambda: bench.put(f, 'Bright metal that has turned pale.', name='late'))
print('    his file now begins:', (X/'shelf/late/late.py').read_text()[:30] if (X/'shelf/late/late.py').exists() else 'GONE')
rows = X/'shelf/uses/x/1.toml'; go = threading.Barrier(8)
def one(k):
    for i in range(10):
        with contextlib.suppress(Exception): SH.add_row(rows, {'subject': f'subject {k}-{i}', 'result': 'carried'})
ts = [threading.Thread(target=one, args=(k,)) for k in range(8)]; [x.start() for x in ts]; [x.join() for x in ts]
try: print('- 80 uses written by eight at once, kept:', len(SH.read_card(rows)['ran']))
except Exception as e: print('- 80 uses written by eight at once: the file is broken:', type(e).__name__, str(e)[:100])
S = q(bench.stack, 'm', author='the first'); q(setattr, S, 'crop', (4,4,20,20)) if hasattr(type(S),'crop') else None
print('   frame by the first:', S.state.get('frame')); T = q(bench.stack, 'm', author='the second'); q(setattr, T, 'crop', (8,8,10,10)); print('   frame after the second:', S.state.get('frame'))
print('## 7 the PC')
for v in ('', '0', '-5', 'nan', 'inf', '27 GB', '12,5', 'abc'):
    os.environ['BENCH_NEED_GB'] = v
    with mock.patch.object(pace, 'available', lambda: 1.0): t(f'BENCH_NEED_GB={v!r}, 1 GB free', lambda: pace.look_first(bench._memory(5e9)))
os.environ.pop('BENCH_NEED_GB')
with mock.patch.object(pace, 'available', lambda: 14.0): t('a PC of 16 GB', lambda: pace.look_first(bench._memory(5e9)))
