"""Fresh attacks on what writes for the studies, and on the options. Made pictures and folders alone; no strehl."""
import os, sys, pathlib, subprocess, json, importlib.util, contextlib, io, shutil, time
from unittest import mock
R = pathlib.Path('G:/strehl-work/tb-review-guards'); T = R/'tree2'; X = R/'tmp'/f'att7-{os.getpid()}'; (X/'store').mkdir(parents=True)
sys.path.insert(0, str(T/'scripts'))
sp = importlib.util.spec_from_file_location('ts', T/'scripts/test-studies.py'); ts = importlib.util.module_from_spec(sp); sys.modules['ts'] = ts; sp.loader.exec_module(ts)
ts.Case.setUpClass(); pics = ts.Case.pictures; os.environ['BENCH_STORE'] = str(X/'store'); S = ts.S; S.LEAST = 3.
from bench import render, pace, closed
def t(name, f):
    try:
        with contextlib.redirect_stdout(io.StringIO()): r = f()
        print(f'- {name}: WENT ON ({str(r)[:160]!r})', flush=True)
    except BaseException as e: print(f'- {name}: refused: {type(e).__name__}: {str(e)[:260]}', flush=True)
print('## by hand, into a folder where something lies')
hand = X/'by hand'; hand.mkdir()
go = lambda: subprocess.run([sys.executable,'-B',str(T/'studies/star-chart/make.py'),'--master',str(pics/'finished.tif'),'--turn','0','--out',str(hand)],capture_output=True,text=True)
r = go(); names = sorted(p.name for p in hand.iterdir()); print('  first run', r.returncode, names, r.stderr[-200:])
for n in names: (hand/n).write_text('a person changed this')
r = go(); print('  second run', r.returncode, {n: (hand/n).read_bytes()[:21] == b'a person changed this' for n in names}, (r.stdout+r.stderr)[-160:])
print('## the runner')
empty = X/'an empty folder of a person'; empty.mkdir()
t('an empty folder, and a picture that lacks something', lambda: S.run('star-chart', {'master': pics/'light-ground.tif'}, empty)); print('    his folder is there still:', empty.is_dir())
cap = X/'a made capture'; cap.mkdir(); (cap/'a.ARW').write_bytes(b'x')
t('an abbreviated --ou beside --out', lambda: S.run('star-chart', {'master': pics/'finished.tif', 'ou': str(cap/'in')}, X/'o1')); print('    in the capture:', [p.name for p in cap.iterdir()])
t('out= given a second time among the numbers', lambda: S.run('star-chart', {'master': pics/'finished.tif', 'out': str(cap/'in')}, X/'o2')); print('    in the capture:', [p.name for p in cap.iterdir()])
t('a value that is an option itself', lambda: S.run('star-chart', {'master': [str(pics/'finished.tif'), f'--out={cap}/in']}, X/'o3')); print('    in the capture:', [p.name for p in cap.iterdir()])
gift = X/'gift-chart'; shutil.copytree(T/'studies/star-chart', gift)
t('a study copied out of studies/', lambda: S.run(gift, {'master': pics/'finished.tif'}, X/'o4'))
j = X/'link'; subprocess.run(['cmd','/c','mklink','/J',str(j),str(cap)],capture_output=True)
t('out= through a link into a capture', lambda: S.run('star-chart', {'master': pics/'finished.tif'}, j/'new'))
hs = X/'store/studies'; subprocess.run(['cmd','/c','mklink','/J',str(hs),str(cap)],capture_output=True)
t('no out=, and studies in the store is a link into a capture', lambda: S.run('star-chart', {'master': pics/'finished.tif'})); print('    in the capture:', [p.name for p in cap.iterdir()])
print('## the options')
rec = X/'r.toml'
for w in (['--index-map=x.tif'], ['--index-ma', 'x'], ['--INDEX-MAP', 'x'], ['--no-such'], ['-l5'], ['-l', '5', '-ox'], ['-lo'], ['--gates', '1', '2', '--index-map', 'x'], ['--subject', '--index-map=x'], ['--subject', 'C:/x/y.tif'],
          ['--detail', 'x'], ['--focus', 'C:/x'], ['--reuse-ca-from', 'x.log'], ['--', 'C:/x'], ['—index-map', 'x'], [' --index-map', 'x'], ['--index_map', 'x'], ['--keep-window', '1,1,2,2'], ['--srgb', '--merge', 'pyramid'], ['-\n-o'], [['--index-map', 'x']]):
    t(f'{w}', lambda: render.refuse_arguments(w, rec))
print('## the memory of a small PC')
real = pace.psutil.virtual_memory()
with mock.patch.object(pace.psutil, 'virtual_memory', lambda: types.SimpleNamespace(total=16*2**30, available=14*2**30)) if (types := __import__('types')) else None:
    import bench
    t('window asks 27 of 16', lambda: pace.never('a window', 27, 'BENCH_NEED_GB')); t('render asks 27 of 16', lambda: render.held('x').__enter__()); t('one job of 12', lambda: pace.never('a window', 12, 'BENCH_NEED_GB'))
os.environ['BENCH_LOCKS'] = str(X/'locks'); (X/'locks/queue').mkdir(parents=True); pace.SAY_S = 2; pace.available = lambda: 14.
code = f"import sys,os; sys.path.insert(0,r'{T/'scripts'}'); import bench; from bench import pace; pace.SAY_S=2; pace.available=lambda: 14.\nwith pace.held('a window at 5, 5', 27, 'BENCH_NEED_GB'): pass"
p = subprocess.Popen([sys.executable,'-B','-u','-c',code],stdout=subprocess.PIPE,text=True); time.sleep(12); p.kill(); print('- a waiter says:', p.communicate()[0].strip())
