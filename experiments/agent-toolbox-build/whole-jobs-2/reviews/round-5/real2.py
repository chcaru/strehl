"""With the true strehl, on the small made stack: an option whose value may be left out, and --out behind it. And a dry run by a kept window."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, shutil, subprocess, tempfile
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs4'); sys.path.insert(0, str(W / 'scripts'))
import bench
from bench import render
top = pathlib.Path(tempfile.mkdtemp(prefix='real-')); os.environ |= {'BENCH_HOME': str(top / 'home'), 'BENCH_STORE': str(top / 'store')}
(top / 'store').mkdir(); pass
m = bench.made_stack(); shots = top / 'captures/one'; shutil.copytree(m.stack, shots)
for behind in ((), ('--photometric',), ('--photometric', 'on')):
    was = sorted(p.name for p in shots.iterdir())
    try: seen = render.run('job', 2, [os.environ['BENCH_PROGRAM'], 'stack', str(shots), '--merge', 'estimator', '--srgb', *behind, '--out', str(shots / 'p.tiff'), '--linear-master', str(top / 'm.tiff')], env={'STREHL_ALIGN_TILES': 'off'} | ({'STREHL_WARPMAP': str(shutil.copy(m.map, top / 'map.txt'))} if getattr(m, 'map', None) else {})); how = seen['exit'], seen['stopped']
    except Exception as e: how = type(e).__name__, str(e)[:80].replace(str(top), '...')
    print(behind, how, 'new among the shots:', [p.name for p in shots.iterdir() if p.name not in was], flush=True)
    for p in shots.glob('p.*'): p.unlink()
sys.exit()
p = subprocess.run([sys.executable, '-B', str(W / 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'), '--dry', '--window', str(w.folder), '--store', str(top / 'keeper'), '--program', os.environ['BENCH_PROGRAM']], capture_output=True, text=True)
print(p.returncode, p.stdout, p.stderr[-500:])
