"""The second look's cases on the made stack: kinds of a refused switch, a window deleted, old and new bench byte for byte.
Run from the project's folder, with BENCH_PROGRAM set and the card's lock held: python second-cases.py <scratch>"""
import pathlib, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, 'scripts')
import bench
W = pathlib.Path(sys.argv[1]).resolve()
m = bench.made_stack(W / 'made'); at = m.places['mirror']
w = bench.window(m.stack, at=at, size=300, store=m.store)
print('## b: kinds of a refused switch')
for name, v in (('STREHL_ALIGN_TILES', 'off'), ('STREHL_OPTICAL_RESTORE', 'off'), ('STREHL_HUL', 'per-level'), ('STREHL_DEPTH_MAP', 'on'),
                ('STREHL_READ_AHEAD_MB', '1024'), ('STREHL_HULL', 'nonsense'), ('strehl_hull', 'per-level')):
    try: bench.fold(w, {name: v}); print(name, v, '-> folded')
    except Exception as e: print(name, v, '->', type(e).__name__, str(e)[:330].replace('\n', ' / '))
print('## b: does the way that it names work'); print(bench.window(m.stack, at=at, size=300, store=m.store, switches={'STREHL_ALIGN_TILES': 'off'}).worst)
print('## c: a window deleted is made again')
a = w.whole.copy(); gone = w.folder; shutil.rmtree(gone); w = bench.window(m.stack, at=at, size=300, store=m.store)
print(w.folder == gone, np.array_equal(a, w.whole))
print('## 3: old and new bench, the same bytes')
code = """import sys, hashlib; sys.path.insert(0, sys.argv[1]); import bench
m = bench.made_stack(sys.argv[2]); w = bench.window(m.stack, at=m.places['mirror'], size=300, store=m.store)
H = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
h = lambda a: hashlib.sha256(a.tobytes()).hexdigest()[:16]
b = bench.fold(w, on='both')
print(h(w.whole), h(w.planes[7]), h(w.variance[7]), h(w.noise), *(h(bench.fold(w, *r, **k).light) for r, k in (((), {}), ((H,), {}), ((), {'without': 'clamp'}), (({'STREHL_PYRAMID_POOLED_RATIO': '4'},), {}))), h(b.light), h(b.winner[2]), b.equal)"""
old = W / 'old'
if not old.exists():
    old.mkdir(); tar = subprocess.run(['git', 'archive', '4a1f62ba9', '--', 'scripts/bench'], capture_output=True, check=True).stdout
    subprocess.run(['tar', '-x', '-C', str(old)], input=tar, check=True)
made = old / 'made'
out = {}
for n, s, d in (('new', 'scripts', W / 'made'), ('old', old / 'scripts', made)):
    r = subprocess.run([sys.executable, '-B', '-c', code, str(s), str(d)], capture_output=True, text=True); out[n] = r.stdout.strip(); print(n, out[n] or r.stderr[-500:])
print('equal:', out['old'] == out['new'] and len(out['new'].split()) == 11)
