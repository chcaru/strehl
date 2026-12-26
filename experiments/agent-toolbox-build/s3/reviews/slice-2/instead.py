"""instead.py: what `alone` of settle.py gives, without a rule: main's own fold(w, planes=nine round the plane by eye)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import ast, os, pathlib
G = pathlib.Path('G:/strehl-work/tb-review-s3'); A = pathlib.Path('G:/strehl-work/tb-build-s3/home'); MAIN = 'G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe'
os.environ.update(BENCH_STORE=str(G / 'home'), BENCH_PROGRAM=MAIN); os.environ.pop('BENCH_LOCKS', None)
sys.path.insert(0, str(G / 'at-main/scripts'))
import numpy as np, bench
from bench.measure import _fine as fine
tree = ast.parse((G / 'at-head/experiments/agent-toolbox-build/s3/settle.py').read_text('utf8'))
exec(compile(ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef)], []), 'settle', 'exec')); HALF = 48
w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3/scarab'), MAIN, G / 'home', 1).wide
corner, numbers = w.where(0, 0), w.numbers
alone, cure = np.load(A / 'lights/settle-alone-eye.npy', mmap_mode='r'), np.load(G / 'home/cure.npy', mmap_mode='r')
for k, places in ((140, [(4137, 4517)]), (142, [(3960, 4561), (3889, 5698), (3950, 3940)]), (126, [(4500, 4720)]), (138, [(4190, 5240)])):
    if pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists(): raise SystemExit('the quiet flag stands')
    a = bench.fold(w, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, planes=range(k - 4, k + 5), filled_by=w.build)
    for p in places:
        cut = lambda v: fine(np.ascontiguousarray(square(v, p, corner, HALF + 8)[..., 1], np.float32))[HALF - 24:HALF + 40, HALF - 24:HALF + 40]
        q = cut(w.planes[numbers.index(k)])
        print('%d,%d  no rule, planes %d to %d alone: %.2f/%.2f | the author\'s vote `alone`: %.2f/%.2f | the cure: %.2f/%.2f' % (*p, k - 4, k + 4, *alike(cut(a.light), q, 8), *alike(cut(alone), q, 8), *alike(cut(cure), q, 8)), flush=True)
