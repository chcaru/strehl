"""Where a study may write, and whether a card's count can stand without runs.  python -B honest.py SRC SCRATCH"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, re, shutil, subprocess
import numpy as np, tifffile
SRC, T = (pathlib.Path(a).resolve() for a in sys.argv[1:3])
T = T / 'honest'
shutil.rmtree(T, ignore_errors=True)
R = T / 'repo'
for d in ('scripts', 'studies', 'shelf'):
    shutil.copytree(SRC / d, R / d, ignore=shutil.ignore_patterns('__pycache__'))
(T / 'store').mkdir()
ENV = {**os.environ, 'BENCH_STORE': str(T / 'store'), 'USERPROFILE': str(T / 'home'), 'PYTHONIOENCODING': 'utf-8'}
rng = np.random.default_rng(1)
y, x = np.mgrid[:1200, :900]
light = (((x - 450) / 220) ** 2 + ((y - 600) / 400) ** 2 < 1)[..., None] * np.array([.2, .3, .1]) * rng.uniform(.5, 1.5, (1200, 900, 1))
for i, j in zip(rng.integers(300, 900, 300), rng.integers(300, 600, 300)): light[i - 1:i + 2, j - 1:j + 2] = 1
PIC = T / 'beetle.tif'
tifffile.imwrite(PIC, (np.clip(light, 0, 1) * 65535).astype(np.uint16), photometric='rgb')
def cli(*a, end=200, tool='studies'):
    p = subprocess.run([sys.executable, '-B', str(R / f'scripts/{tool}.py'), *map(str, a)], capture_output=True, text=True, encoding='utf-8', cwd=T, env=ENV)
    return p.returncode, ' '.join((p.stdout + p.stderr).split())[:end]
print('== where it writes')
cap = T / 'capture-of-mine'; cap.mkdir(); (cap / 'DSC00001.ARW').write_bytes(b'a shot'); (cap / 'events.jsonl').write_text('{}')
lib = T / 'home/Pictures/Strehl'; lib.mkdir(parents=True)
full = T / 'full'; full.mkdir(); (full / 'mine.jpg').write_bytes(b'mine')
sys.path.insert(0, str(R / 'scripts')); os.environ['USERPROFILE'] = str(T / 'home')
from bench import render
for what, out in (('a folder with files', full), ('a capture folder', cap), ('a new folder in a capture', cap / 'study'), ('the library', lib / 'study'), ('among the studies', R / 'studies/x'), ('a new folder', T / 'fine')):
    try: guard = 'lets it' if render.refuse_place(out) else ''
    except Exception as e: guard = 'refuses it'
    code, said = cli('star-chart', '--master', PIC, '--out', out, end=110)
    print(f'  {what:28} ended {code}: {said}   | bench.render.refuse_place {guard}')
print('  the shot and the file untouched:', (cap / 'DSC00001.ARW').read_bytes(), (full / 'mine.jpg').read_bytes(), sorted(p.name for p in cap.iterdir()))
print('== the count'); card = R / 'studies/star-chart/study.toml'; first = card.read_text('utf-8')
state = lambda: re.search(r'so\s+(.*?)\s+unsure', cli('star-chart', end=4000)[1]).group(1)
print('  now:', state())
print('  one run gives:', cli('--ran', 'star-chart', T / 'fine', 'made picture', end=60), state())
for s in ('coin', 'moth', 'fly', 'leaf'): cli('--ran', 'star-chart', T / 'fine', s)
print('  the same folder, four more names:', state(), '| rows:', [(r.split('=')[1].strip()) for r in card.read_text('utf-8').splitlines() if r.startswith('subject')])
cli('--write'); cli('--write', tool='shelf'); print('  --check:', cli('--check'), cli('--check', tool='shelf'))
card.write_text(first + '\n[[ran]]\nsubject = "typed by hand"\nresult = "carried"\n\n[[ran]]\nsubject = "typed too"\nresult = "carried"\n', 'utf-8')
cli('--write'); cli('--write', tool='shelf'); print('  two rows typed into the card:', state(), '| --check:', cli('--check')); card.write_text(first, 'utf-8')
make = R / 'studies/star-chart/make.py'; make.write_text(make.read_text('utf-8') + ' \n', 'utf-8')
cli('--write'); cli('--write', tool='shelf')
print('  make.py changed by one space:', state(), '| --check:', cli('--check', end=130))
print('   opened:', cli('star-chart', '--master', PIC, '--out', T / 'fine2', end=120))
print('   signed again:', cli('--own', 'star-chart')[1], '| now:', state(), '| --check:', cli('--check'))
make.write_text('"""Now it draws nothing."""\nraise SystemExit(1)  # --master --out\n# kit.given\n', 'utf-8'); cli('--own', 'star-chart')
print('   a program that cannot run at all, signed:', state(), '| --check:', cli('--check'))
