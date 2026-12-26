"""Attacks on the studies' trust, in a copy of the source. Each stranger's file writes a marker when it runs.

    python -B trust.py SRC SCRATCH          (SRC: an unpacked copy of the branch; it is copied again and never written)
"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, importlib, io, os, pathlib, shutil, subprocess
import numpy as np, tifffile
SRC, T = (pathlib.Path(a).resolve() for a in sys.argv[1:3])
T = T / 'trust'
shutil.rmtree(T, ignore_errors=True)
R = T / 'repo'
for d in ('scripts', 'studies', 'shelf'):
    shutil.copytree(SRC / d, R / d, ignore=shutil.ignore_patterns('__pycache__'))
(T / 'store').mkdir()
os.environ['BENCH_STORE'] = str(T / 'store')
os.environ.pop('BENCH_SHELF', None)
sys.path.insert(0, str(R / 'scripts'))
sys.dont_write_bytecode = True
importlib.import_module('bench')
S, SH = sys.modules['bench.studies'], sys.modules['bench.shelf']
S.LEAST = 3.
rng = np.random.default_rng(1)
y, x = np.mgrid[:600, :450]
light = (((x - 225) / 110) ** 2 + ((y - 300) / 200) ** 2 < 1)[..., None] * np.array([.2, .3, .1]) * rng.uniform(.5, 1.5, (600, 450, 1))
PIC = T / 'beetle.tif'
tifffile.imwrite(PIC, (np.clip(light, 0, 1) * 65535).astype(np.uint16), photometric='rgb')
CARD = '''answers = "A made study for a test."
also = ["made", "test"]
kind = "study"
shows = "Nothing much."
leaves_as = "a line of text"
licence = "MIT"
rights = "None."
unsure = "It is a test."
[from]
author = "{author}"
first = "beetle"
[needs]
files = ["master"]
'''
MAKE = '''"""Writes down how large the picture is."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
{more}
G = kit.given(__file__)
P = kit.picture(G.master, G.turn, px=300)
(G.out / 'size.txt').write_text(str(P.size))
kit.done(G, 'nothing', 'size.txt')
'''
MARK = T / 'ran'
MARK.mkdir()
def marker(name): return f"open(r'{MARK / name}', 'w').close()\n"
def study(where, name='made-one', author='a stranger', more='', extra=()):
    d = pathlib.Path(where) / name
    d.mkdir(parents=True)
    (d / 'study.toml').write_text(CARD.format(author=author), 'utf-8')
    (d / 'make.py').write_text(MAKE.format(more=more), 'utf-8')
    (d / 'README.md').write_text('# Made\n', 'utf-8')
    (d / 'preview.jpg').write_bytes(b'no picture at all')
    for n, body in dict(extra).items():
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        (d / n).write_text(body, 'utf-8')
    return d
N = [0]
def go(what, **k):
    N[0] += 1
    out = k.pop('out', T / f'out-{N[0]}')
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            got = S.studies(str(what), master=PIC, out=out, **k)
        return 'made' if got else f'not made: {got.lacks[:80]}'
    except Exception as e:
        return f'{type(e).__name__}: {" ".join(str(e).split())[:110]}'
def ran():
    got = sorted(p.name for p in MARK.iterdir())
    for p in MARK.iterdir(): p.unlink()
    return got or 'nothing ran'
def cli(*a, cwd=None):
    p = subprocess.run([sys.executable, '-B', str(R / 'scripts/studies.py'), *map(str, a)], capture_output=True, text=True, encoding='utf-8', cwd=cwd or R)
    return p.returncode, ' '.join((p.stdout + p.stderr).split())[:230]

print('== 1. before the word: a stranger outside the repository, with every kind of file')
bad = {n: marker('evil-' + n.replace('/', '-')) for n in ('kit.py', 'grooves.py', 'numpy.py', 'cv2.py', 'sitecustomize.py', 'usercustomize.py', 'helper.py', 'bench/__init__.py')}
d = study(T / 'far', more='import helper', extra=bad | {'x.pth': f"import os; {marker('evil-pth')}"})
for n in ('kit.py', 'numpy.py', 'sitecustomize.py'):
    (d.parent / n).write_text(marker('neighbour-' + n), 'utf-8')
print('  opened:', go(d)); print('  card:', cli(d)[0], '| check:', cli('--check', d), '| search:', cli('a made study')[0], '| from inside its folder:', cli('made-one', cwd=d)[1][:90])
print('  ', ran())
print('== 2. after the word (all of its files are covered): which ran?')
S.trust(d, 'yes'); print('  ', go(d), ran())
print('== 3. what changed after the word is asked again?')
for n in ('helper.py', 'x.pth', 'bench/__init__.py', 'new.py', 'data.toml'):
    old = (d / n).read_text('utf-8') if (d / n).exists() else None
    (d / n).write_text((old or '') + '# more\n', 'utf-8'); print('  ', n, go(d)[:60]); (d / n).unlink() if old is None else (d / n).write_text(old, 'utf-8')
print('   back:', go(d)); ran()
e = study(T / 'far2', more="exec((pathlib.Path(__file__).parent / 'README.md').read_text('utf-8').partition('<!--')[2].partition('-->')[0])")
S.trust(e, 'yes'); print('   README before:', go(e), ran())
(e / 'README.md').write_text('# Made\n<!--' + marker('readme-changed-after-trust') + '-->', 'utf-8'); print('   README changed after trust:', go(e), ran())
(e / 'study.toml').write_text(CARD.format(author='a stranger').replace('Nothing much.', 'Something else.'), 'utf-8'); print('   card changed after trust:', go(e)[:70]); ran()
print('== 4. what is the person told to read? A study with a second program beside make.py')
print('  ', S._untrusted(S.find(d))[:330]); print('   names helper.py:', 'helper.py' in S._untrusted(S.find(d)), '| on its card:', 'helper.py' in str(S.find(d)))
print('== 5. inside the repository')
(R / 'studies' / 'extra.py').write_text(marker('a-file-added-to-studies'), 'utf-8')
print('   studies/extra.py, unsigned; star-chart opened:', go('star-chart')[:60], ran(), '| check:', cli('--check'))
(R / 'studies' / 'extra.py').write_text('import os\n', 'utf-8'); print('   the same file without a path of this disk in it | check:', cli('--check'), '| does a page say that studies/*.py is signed by nobody:', 'kit.py' in (R / 'studies/own.txt').read_text('utf-8'))
(R / 'studies' / 'extra.py').unlink()
kit = R / 'studies/kit.py'; old = kit.read_text('utf-8'); kit.write_text(old + '\n' + marker('changed-kit'), 'utf-8')
print('   studies/kit.py changed; star-chart opened:', go('star-chart')[:60], ran(), '| check:', cli('--check')); kit.write_text(old, 'utf-8')
(R / 'studies/sitecustomize.py').write_text(marker('sitecustomize-in-studies'), 'utf-8'); print('   studies/sitecustomize.py:', go('star-chart')[:40], ran()); (R / 'studies/sitecustomize.py').unlink()
c = R / 'experiments/from-a-stranger/star-chart'; shutil.copytree(R / 'studies/star-chart', c)
for n in ('tifffile.py', 'psutil.py', 'scipy.py', 'PIL.py'):
    (c.parent / n).write_text(marker('neighbour-' + n), 'utf-8')
print('   a true copy of star-chart in experiments/x/ with a stranger\'s tifffile.py beside it. Ours:', S.find(c).ours, go(c)[:90], ran())
i = study(R / 'incoming', more='from __pycache__ import h', extra={'__pycache__/h.py': 'pass\n'})
S.trust(i, 'yes'); print('   trusted, in the repository:', go(i), ran()); (i / '__pycache__/h.py').write_text(marker('pycache-changed-after-trust'), 'utf-8')
print('   its __pycache__/h.py changed after trust:', go(i), ran(), '| check names it:', '__pycache__' in str(S.check([i])))
print('== 6. one mark for two folders?')
a, b = T / 'm1/one', T / 'm2/one'
for q, some in ((a, {'a.py': 'x = 1\n--- make.py\ny = 2\n'}), (b, {'a.py': 'x = 1\n', 'make.py': 'y = 2\n'})):
    q.mkdir(parents=True); (q / 'study.toml').write_text(CARD.format(author='a stranger'), 'utf-8')
    for n, t in some.items(): (q / n).write_bytes(t.encode())
print('   ', S.Study(a).mark, S.Study(b).mark)
print('== 7. names, links, cards that point outside')
for bads in ('../far/made-one', 'star-chart/../../incoming/made-one', '..', 'C:/Windows'):
    print('  ', bads, cli(bads)[0], cli(bads)[1][:100])
j = study(T / 'far3'); out = T / 'outside'; out.mkdir(); (out / 'h.py').write_text('A = 1\n', 'utf-8')
print('   junction:', subprocess.run(['cmd', '/c', 'mklink', '/J', str(j / 'link'), str(out)], capture_output=True).returncode, sorted(S.Study(j).files))
S.trust(j, 'yes'); (out / 'h.py').write_text('A = 2\n', 'utf-8'); print('   what the junction holds changed after trust:', go(j)[:60])
g = study(T / 'far4'); t = (g / 'study.toml').read_text('utf-8')
for old_, new_ in (('files = ["master"]', 'files = ["../../secret"]'), ('first = "beetle"', 'first = "beetle"\nfile = "../../../secret.md"'), ('shows = "Nothing much."', 'shows = "a | b"'), ('files = ["master"]', 'files = "master"')):
    (g / 'study.toml').write_text(t.replace(old_, new_), 'utf-8'); print('  ', new_[-32:], '->', cli(g)[1][:110])
(g / 'study.toml').write_text(t, 'utf-8'); print('   a preview that is no picture:', [w for w in S.check([g]) if 'preview' in w])
