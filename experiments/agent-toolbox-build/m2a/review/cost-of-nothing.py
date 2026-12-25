"""Does a window or a fold touch the shelf? Asked in three ways that do not use the lane's listener.

    python -B cost-of-nothing.py SCRATCH

A copy of scripts/ is made with the line that the merge is told to add to bench/__init__.py. In it the bench's own made test
(a window and a fold with made engine answers) runs 1. with no shelf/ folder at all, 2. with a shelf/ in which every file is
broken, 3. with the true shelf, while a hook hears open, os.listdir, os.scandir, sqlite3.connect and subprocess.Popen, and
os.stat is wrapped, since no hook hears it. Then `use('haze')` runs under the same ears: they must hear that.
"""
import pathlib
import shutil
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
T = pathlib.Path(sys.argv[1]).resolve() / 'nothing'
INSIDE = r'''
import importlib.util, os, sys, pathlib
root = pathlib.Path(sys.argv[1])
heard, on = [], [True]
def note(what, p):
    if on[0]:
        try: p = os.path.normcase(os.path.abspath(os.fsdecode(p)))
        except TypeError: return
        heard.append((what, p))
def hook(event, args):
    if event in ('open', 'os.listdir', 'os.scandir', 'sqlite3.connect') and args: note(event, args[0])
    if event == 'subprocess.Popen': heard.append((event, str(args[1])))
sys.addaudithook(hook)
import nt
for name in ('stat', 'lstat'):
    def wrap(p, *a, real=getattr(os, name), name=name, **k):
        note(name, p); return real(p, *a, **k)
    setattr(os, name, wrap)
sys.path.insert(0, str(root / 'scripts'))
import bench
print('   modules:', [m for m in sys.modules if m.startswith('bench')], '| import shelf gives a', type(bench.shelf).__name__)
spec = importlib.util.spec_from_file_location('test_bench', root / 'scripts/test-bench.py')
other = importlib.util.module_from_spec(spec); spec.loader.exec_module(other)
case = other.BenchTests('window'); case.setUp()
w, _ = case.window(); bench.fold(w)
mine = os.path.normcase(str(root / 'shelf')) + os.sep
on[0] = False
print('   a window and a fold:', len(heard), 'heard,', [h for h in heard if (h[1] + os.sep).startswith(mine)], 'of the shelf;',
      'programs started:', [h[1][:90] for h in heard if h[0] == 'subprocess.Popen'])
heard.clear(); on[0] = True
try:
    from bench.shelf import use
    use('haze', quiet=True)
except Exception as wrong: print('   use:', type(wrong).__name__, str(wrong)[:90])
print('   use(haze):', len([h for h in heard if (h[1] + os.sep).startswith(mine)]), 'touches of the shelf')
case.doCleanups()
'''
shutil.rmtree(T, ignore_errors=True)
shutil.copytree(REPO / 'scripts', T / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
init = T / 'scripts/bench/__init__.py'
init.write_text(init.read_text('utf-8') + '\nfrom .shelf import shelf, use, put                                  # the line of the merge\n', 'utf-8')
(T / 'inside.py').write_text(INSIDE, 'utf-8')
for title in ('no shelf at all', 'every file of the shelf broken', 'the true shelf'):
    shutil.rmtree(T / 'shelf', ignore_errors=True)
    if 'no ' not in title:
        shutil.copytree(REPO / 'shelf', T / 'shelf')
    if 'broken' in title:
        for f in (T / 'shelf').rglob('*.*'):
            if f.is_file():
                f.write_bytes(b'\xff\x00 = [broken')
    got = subprocess.run([sys.executable, '-B', str(T / 'inside.py'), str(T)], capture_output=True, text=True, encoding='utf-8')
    print(f'{title}: exit {got.returncode}\n{got.stdout}{got.stderr[-600:]}')
