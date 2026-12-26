"""Second look: other ways from a program to an unmarked file, and what the count can still be told.  python -B reach.py SRC SCRATCH FINAL"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, re, shutil, subprocess, tomllib
SRC, T, F = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
SCR = T; T = T / 'reach'; shutil.rmtree(T, ignore_errors=True); R = T / 'repo'
for d in ('scripts', 'studies', 'shelf'): shutil.copytree(SRC / d, R / d, ignore=shutil.ignore_patterns('__pycache__'))
(T / 'store').mkdir(); PIC = SCR / 'honest/beetle.tif'
ENV = {**os.environ, 'BENCH_STORE': str(T / 'store'), 'USERPROFILE': str(T / 'home'), 'PYTHONIOENCODING': 'utf-8'}
n = 0
def cli(*a, end=160, env=ENV, tool='studies'):
    p = subprocess.run([sys.executable, '-B', str(R / f'scripts/{tool}.py'), *map(str, a)], capture_output=True, text=True, encoding='utf-8', cwd=T, env=env)
    return p.returncode, ' '.join((p.stdout + p.stderr).split())[:end]
def go(name='star-chart', env=ENV, end=70):
    global n; n += 1
    return cli(name, '--master', PIC, '--out', T / f'o{n}', env=env, end=end)
D = R / 'studies/star-chart'; make, card = D / 'make.py', D / 'study.toml'; old, first = make.read_bytes(), card.read_text('utf-8')
hit = T / 'hit'; ran = lambda: (hit.exists(), hit.unlink() if hit.exists() else None)[0]
def way(what, code, file, body):
    lines = old.decode('utf-8'); q = D / file; keep = q.read_bytes() if q.exists() else None
    make.write_text(lines.replace('import kit', 'import kit\n' + code, 1), 'utf-8'); assert 'import kit\n' + code in make.read_text('utf-8')
    cli('--own', 'star-chart'); a = go(); r0 = ran()
    q.parent.mkdir(exist_ok=True); q.write_text(body, 'utf-8'); b = go(end=100); print(f'  {what:52} before {a[0]} {r0} | {file} changed after signing: {b[0]}, its text ran: {ran()}')
    q.unlink() if keep is None else q.write_bytes(keep)
evil = f"open(r'{hit}', 'w').close()"
print('== ways to an unmarked file of its own folder')
base = "import os, pathlib as _p\n"
way('beside itself, README.md', base + "_f = _p.Path(__file__).parent / 'README.md'\nif _f.exists(): exec(_f.read_text('utf-8'))", 'README.md', evil)
way('through STREHL_SCRIPTS, README.md', base + "_f = _p.Path(os.environ['STREHL_SCRIPTS']).parent / 'studies/star-chart/README.md'\ntry: exec(_f.read_text('utf-8'))\nexcept SyntaxError: pass", 'README.md', evil)
way('through the module kit (kit.SCRIPTS), __pycache__', base + "_f = kit.SCRIPTS.parent / 'studies/star-chart/__pycache__/h.py'\nif _f.exists(): exec(_f.read_text('utf-8'))", '__pycache__/h.py', evil)
way('beside itself, card.toml', base + "_f = _p.Path(__file__).parent / 'card.toml'\nif _f.exists(): exec(_f.read_text('utf-8'))", 'card.toml', evil)
way('its card, a field that is not needs', base + "import tomllib as _t\nexec(_t.loads((_p.Path(__file__).parent / 'study.toml').read_text('utf-8')).get('unsure', ''))", 'card.toml', evil)
make.write_bytes(old); print('  put back:', cli('--own', 'star-chart')[1][:60], cli('--check'))
print('== nested page and compiled files are in the mark?')
sys.path.insert(0, str(R / 'scripts')); import importlib; importlib.import_module('bench'); S = sys.modules['bench.studies']
base_mark = S.Study(D).mark
for f in ('sub/README.md', 'sub/preview.jpg', 'x.pyc', 'sub/study.toml', '.hidden', 'card.toml', 'README.MD.txt', '__pycache__/a.pyc'):
    q = D / f; q.parent.mkdir(exist_ok=True); q.write_bytes(b'x'); s = S.Study(D)
    print(f'  {f:20} in the mark: {s.mark != base_mark}, copied: {f in s.files}, named: {f in S._programs(s)}'); q.unlink()
print('== line ends of another checkout')
kit = R / 'studies/kit.py'; k = kit.read_bytes()
for q, b in ((make, old), (kit, k)): q.write_bytes(b.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')); print('  CRLF', q.name, go()); q.write_bytes(b)
print("== a user's own PYTHONPATH with a kit.py and a numpy.py-like name in it")
pp = T / 'pp'; pp.mkdir(); (pp / 'kit.py').write_text(evil, 'utf-8'); print('  ', go(env=ENV | {'PYTHONPATH': str(pp)}), 'ran:', ran())
print('== the count')
state = lambda: re.search(r'so\s+(.*?)\s+unsure', cli('star-chart', end=4000)[1]).group(1)
print('  now', state()); mark = S.Study(D).mark
card.write_text(first + f'\n[[ran]]\nsubject = "forged"\nresult = "carried"\nmemory = 1.0\nrun = "{"ab" * 8}"\ntext = "{mark}"\n', 'utf-8')
cli('--write'); cli('--write', tool='shelf'); print('  forged number:', state(), cli('--check'), cli('--check', tool='shelf')); card.write_text(first, 'utf-8')
a, b = go(), go(); print('  one picture opened twice, two names:', cli('--ran', 'star-chart', T / f'o{n-1}', 'coin')[0], cli('--ran', 'star-chart', T / f'o{n}', 'moth')[0], state())
card.write_text(first, 'utf-8'); kit.write_text(k.decode('utf-8') + '\n# changed\n', 'utf-8'); print('  kit.py changed:', go()[0], '| signed again:', cli('--own', 'kit.py')[0], state()); kit.write_bytes(k); cli('--own', 'kit.py')
print('== do the 52 run numbers match the kept runs?')
runs = {}; bad = m = 0
for p in F.rglob('made.json'):
    t = json.loads(p.read_text('utf-8')); runs[t.get('run')] = (t['study'], t['text'], p.parent.name)
for c in (SRC / 'studies').glob('*/study.toml'):
    for r in tomllib.loads(c.read_text('utf-8')).get('ran', []):
        m += 1; g = runs.get(r.get('run')); ok = g and g[0] == c.parent.name and g[1] == r['text'] and r['subject'].replace(' ', '-').lower() in g[2].lower(); bad += not ok
print(f'  {m} rows, {len(runs)} numbers, {bad} without their run')
