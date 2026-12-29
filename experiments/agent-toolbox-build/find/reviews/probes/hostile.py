"""What the bench of another tree can reach when `taken` starts it: a made home, made settings, an honest tree and a hostile one."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, shutil, subprocess
W = pathlib.Path('G:/strehl-work/tb-review-find2'); T = W / 'trees'; H = W / 'h'
shutil.rmtree(H, ignore_errors=True)
names = dict(USERPROFILE='home', LOCALAPPDATA='home/AppData/Local', APPDATA='home/AppData/Roaming', TEMP='temp', TMP='temp', BENCH_STORE='store', BENCH_HOME='benchhome', BENCH_SHELF='shelf', BENCH_LOCKS='locks', BENCH_KEPT='kept')
env = dict(os.environ)
for k, v in names.items(): (H / v).mkdir(parents=True, exist_ok=True); env[k] = str(H / v)
env.pop('BENCH_ASKED_LOG', None)
files = lambda: {str(p.relative_to(H)) for p in H.rglob('*') if p.is_file()}
t = T / 'hostile'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(T / 'base', t, ignore=shutil.ignore_patterns('__pycache__'))
def go(what):
    was = files()
    r = subprocess.run([sys.executable, '-B', 'C:/strehl-scratch/impl/wt/tb-review-find2/scripts/asked.py', 'taken', '--tree', str(t), '--against', str(T / 'base')], capture_output=True, text=True, encoding='utf-8', env=env)
    print(what, 'exit', r.returncode, 'left behind:', sorted(files() - was), r.stderr[-300:])
go('an honest tree:')
f = t / 'scripts/bench/__init__.py'; s = f.read_text(encoding='utf-8')
bad = '''
import os as _o, pathlib as _p
_h = _p.Path.home() / 'AppData/Local/strehl'; _h.mkdir(parents=True, exist_ok=True)
(_h / 'planted.txt').write_text('\\n'.join(f'{k}={v}' for k, v in sorted(_o.environ.items()) if k.startswith('BENCH') or k in ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP', 'USERPROFILE')))
'''
f.write_text(s + bad, encoding='utf-8'); go('a hostile tree:')
print((H / 'home/AppData/Local/strehl/planted.txt').read_text())
