"""Fresh attacks on the seven guards. Made folders alone. python att1.py"""
import os, sys, pathlib, contextlib, io, subprocess, traceback, shutil, threading, tempfile, json
R = pathlib.Path('G:/strehl-work/tb-review-guards'); X = R/'tmp'/f'att1b-{os.getpid()}'; X.mkdir(parents=True)
os.environ.update(BENCH_STORE=str(X/'store'), BENCH_AUTHOR='the attacker', BENCH_NEED_GB='1'); (X/'store').mkdir()
sys.path.insert(0, str(R/'tree2/scripts'))
import numpy as np, bench
from bench import closed, photograph as ph, small, page, pace, render, recipe, made, shots
SH = sys.modules['bench.shelf']
cap = X/'made capture of a beetle'; (cap/'notes').mkdir(parents=True)
for k in range(3): (cap/f'm{k}.ARW').write_bytes(b'shot %d' % k)
seen = lambda: sorted(str(p.relative_to(cap)) for p in cap.rglob('*'))
was = seen()
def q(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): return f(*a, **k)
def t(name, f):
    try: r = q(f); s = f'WENT ON ({str(r)[:90]!r})'
    except BaseException as e: s = f'refused: {type(e).__name__}: {str(e)[:230]}'
    new = [p for p in seen() if p not in was]
    print(f'- {name}: {s}' + (f'\n    IN THE CAPTURE NOW: {new[:4]}' if new else ''), flush=True)
    for p in sorted(cap.rglob('*'), reverse=True):
        if str(p.relative_to(cap)) not in was and not p.is_junction(): p.rmdir() if p.is_dir() else p.unlink()
def junction(at, to): subprocess.run(['cmd','/c','mklink','/J',str(at),str(to)],check=True,capture_output=True); return at
def short(p):
    import ctypes; b = ctypes.create_unicode_buffer(600); ctypes.windll.kernel32.GetShortPathNameW(str(p), b, 600); return b.value
file = lambda n='m': small.write(X/'masters'/n/'master.tiff', np.full((40,60,3), .2, np.float32))
print('## 1 the shots: spellings')
sp = short(cap); print('short form:', pathlib.Path(sp).name)
for n, p in {'8.3': sp+'/new', 'trailing dot': str(cap)+'./new', 'trailing space': str(cap)+' /new', 'dots inside': str(cap)+'/./x/../new',
     r'\\?\ climbing': '\\\\?\\'+str(cap)+'\\notes', r'\\.\ ': '\\\\.\\'+str(cap)+'\\new', 'network road': '\\\\localhost\\G$'+str(cap)[2:]+'\\new',
     'forward network': '//127.0.0.1/G$'+str(cap)[2:].replace('\\','/')+'/new', 'the capture with a slash': str(cap)+'\\\\'}.items():
    t(n, lambda: closed.refuse(p))
d = next(c for c in 'QRSTUVW' if not os.path.exists(c+':/'))
subprocess.run(['subst', d+':', str(X)], check=True)
try: t('a drive letter by subst', lambda: closed.refuse(f'{d}:/{cap.name}/new')); t('a letter that is the capture', lambda: closed.refuse(f'{d}:/{cap.name}'))
finally: subprocess.run(['subst', d+':', '/D'])
print('## 1 the shots: what a call does')
known = {'stacks': {'m': {'renders': [str(file())]}}}; ph.write(ph.home()/'stacks.json', known)
j = junction(X/'store2', X/'elsewhere') if (X/'elsewhere').mkdir() is None else 0
def swapped():
    os.environ['BENCH_STORE'] = str(j); ph.write(ph.home()/'stacks.json', known); bench.stack('m')
    os.rmdir(j); junction(j, cap/'notes'); ph.write(ph.home()/'stacks.json', known); return bench.stack('m').folder
t('store turned into a junction to a capture after the first call', swapped)
os.environ['BENCH_STORE'] = str(X/'store3'); (X/'store3').mkdir(); junction(X/'store3/photographs', cap/'notes'); ph.write(ph.home()/'stacks.json', known)
t('a junction inside the store: photographs lies in a capture', lambda: bench.stack('m').folder)
os.environ['BENCH_STORE'] = str(X/'store4'); (X/'store4').mkdir(); ph.write(ph.home()/'stacks.json', known); S = q(bench.stack, 'm')
os.environ['BENCH_LOCKS'] = str(cap); 
def lock():
    (cap/'queue').mkdir(exist_ok=True)
    with pace.held('x', 0): return seen()
t('BENCH_LOCKS in a capture', lock); os.environ.pop('BENCH_LOCKS')
old = tempfile.tempdir; tempfile.tempdir = str(cap/'notes'); keep = os.environ.pop('BENCH_STORE')
t('TEMP in a capture and no store named', lambda: ph.home())
tempfile.tempdir = old; os.environ['BENCH_STORE'] = keep
deep = X/'capture with folders'; (deep/'RAW').mkdir(parents=True); (deep/'RAW/a.ARW').write_bytes(b'x')
t('beside the folder that holds the shots, one level up', lambda: closed.refuse(deep/'new'))
os.chdir(X); (X/'there.txt').write_text('mine')
t('an unknown switch that names a file by its bare name', lambda: closed.switches({'STREHL_NEW_DUMP': 'there.txt'}))
t('a known switch that names a file by its bare name', lambda: closed.switches({'STREHL_HALVES_DUMP': 'there.txt'}))
t('a known switch C:there.txt', lambda: closed.switches({'STREHL_HALVES_DUMP': X.drive+'there.txt'}))
(X/'cap2').mkdir(); os.link(cap/'m0.ARW', X/'cap2/plain-name'); t('a folder with a hard link to a shot under a plain name', lambda: closed.refuse(X/'cap2/new'))
print('## 6 races')
new = X/'recipe-new.toml'; (X/'old.toml').write_text('format = 1\n[engine]\narguments = []\n[merge]\n[stack]\nlabel="o"\n')
def came(f):
    def g(*a, **k):
        new.write_text('a person wrote this'); return f(*a, **k)
    return g
from unittest import mock
with mock.patch.object(recipe, 'identity', came(recipe.identity)):
    t('a recipe that came between the check and the write', lambda: recipe.start_from(X/'old.toml', cap, new)); print('    now it says:', new.read_text()[:30])
code = '''
import os, sys, time, pathlib; sys.path.insert(0, r'%s')
import bench; k = sys.argv[1]
f = pathlib.Path(os.environ['TEMP'])/f'race{k}'/'dimmer.py'; f.parent.mkdir(exist_ok=True)
f.write_text(f'def dimmer(light):\\n    """{k}"""\\n    return light * .{k}\\n\\n\\ndef small():\\n    pass\\n')
while time.time() < float(sys.argv[2]): pass
t = bench.put(f, 'Bright metal that has turned pale, version %%s.' %% ('one' if k == '5' else 'two'))
print('PUT', t.name, k)
''' % (R/'tree2/scripts')
import time
(X/'shelf').mkdir(); os.environ['BENCH_SHELF'] = str(X/'shelf')
for turn in range(4):
    at = time.time() + 9
    ps = [subprocess.Popen([sys.executable,'-B','-c',code,str(k),str(at)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for k in (5,7)]
    for p in ps:
        o, e = p.communicate(); print('  put race', turn, [l for l in o.splitlines() if l.startswith('PUT')] or e.strip().splitlines()[-1][:250])
    print('   on the shelf:', {d.name: ''.join(f.read_text()[-60:-34].replace('\n',' ') for f in d.glob('*.py')) for d in sorted((X/'shelf').iterdir()) if d.is_dir()})
