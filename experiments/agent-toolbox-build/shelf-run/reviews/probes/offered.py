"""On a copy: what a search says of a refused or harming card once it has a signed program, and who may sign. Made input only."""
import os, sys; sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2)
import contextlib, importlib, io, pathlib, shutil, tempfile
sys.dont_write_bytecode = True
SRC = pathlib.Path(__file__).resolve().parents[5]; R = pathlib.Path(tempfile.mkdtemp(prefix='repo-'))
for d in ('scripts', 'shelf', 'studies', 'finishes'): shutil.copytree(SRC / d, R / d, ignore=shutil.ignore_patterns('__pycache__', '*.npz', '*.jpg'))
sys.path.insert(0, str(R / 'scripts')); importlib.import_module('bench'); S = sys.modules['bench.shelf']
def last(words):
    with contextlib.redirect_stdout(io.StringIO()) as o: S.shelf(words)
    return [l[:110] for l in o.getvalue().splitlines() if l.startswith(('use(', 'None of', 'tool |')) ]
ASK = {'fine-floor': 'discs of blurred glints behind a thin wing drawn as if sharp', 'lantern': 'lamplight from below made from the blur of deep planes', 'mend': 'a coloured flat patch with a hard edge that the merge left in dark skin'}
for n, q in ASK.items():
    print(n, 'before:', last(q)[-1])
    c = R / 'shelf' / n / 'card.toml'; t = c.read_text('utf-8')
    t = '\n'.join('form = "python"' if r.startswith('form =') else r for r in t.splitlines()) + '\n'; c.write_text(t, 'utf-8')
    (R / 'shelf' / n / f'{n}.py').write_text(f"def {n.replace('-', '_')}(light):\n    return light\n", 'utf-8')
    print('   signed by the lane itself:', S.sign(n, 'the shelf lane'))
    print('   after:', last(q)[-1], '| state:', S.cards()[n].state)
S.write(); print('--check:', S.check())
u = S.use('mend', quiet=True); import numpy as np
print('a program that gives its input back:', u(np.ones((9, 9, 3), np.float32)).shape, u._did)
c = R / 'shelf/mend/card.toml'; f = R / 'shelf/mend/mend.py'
f.write_text("def other(light):\n    return light * 0\n\n\ndef mend(light):\n    return light\n", 'utf-8'); S.sign('mend', 'the shelf lane')
t = c.read_text('utf-8'); S.write(); one = S.use('mend', quiet=True)(np.ones((9, 9, 3))).sum()
t = c.read_text('utf-8'); c.write_text(t.replace('[from]\n', '[from]\nmain = "other"\n').replace('main = "mend"\n', ''), 'utf-8')
print('card.main changed after signing: gave', one, 'now', S.use('mend', quiet=True)(np.ones((9, 9, 3))).sum(), '| ours:', S.cards()['mend'].ours, '| check:', S.check()[:3])
shutil.rmtree(R)
