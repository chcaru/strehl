"""cure.py: the twelve places of settle.py beside the pits' own cure, two-reads with the haze switch, which its table leaves out.
`fold` on the card with MAIN's program, then `measure` with settle.py's own judge by the plane picked by eye. Not my arrays: the
author's kept merges are read, and only the cure's is new."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import ast, os, pathlib, shutil
G = pathlib.Path('G:/strehl-work/tb-review-s3'); A = pathlib.Path('G:/strehl-work/tb-build-s3/home')
MAIN = 'G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe'
os.environ.update(BENCH_STORE=str(G / 'home'), BENCH_PROGRAM=MAIN); os.environ.pop('BENCH_LOCKS', None)
sys.path.insert(0, str(G / 'at-head/scripts'))
import numpy as np, bench
from bench.measure import _fine as fine
text = (G / 'at-head/experiments/agent-toolbox-build/s3/settle.py').read_text('utf8')
tree = ast.parse(text)
keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) or (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "TWELVE")]
exec(compile(ast.Module(keep, []), 'settle', 'exec')); HALF = 48
w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3/scarab'), MAIN, G / 'home', 1).wide
if sys.argv[1] == 'fold':
    if pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists(): raise SystemExit('the quiet flag stands')
    out = G / 'home/cure'; shutil.rmtree(out, ignore_errors=True)
    said = bench._run([MAIN, 'window', w.folder, '--on', 'card', '--out', out, '--filled-by', w.build, '--camera', 'ILCE-7CR:100', '--set', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', '--set', 'STREHL_PYRAMID_PITS=two-reads'], bench._environment(w.store, {}), G / 'log/cure-said.txt')
    np.save(G / 'home/cure.npy', bench._folded(w, out, 'card', said).light); print('folded')
else:
    corner, numbers = w.where(0, 0), w.numbers
    arms = {n: np.load(A / 'lights' / f'settle-{n.replace(", ", "-").replace(" ", "-")}.npy', mmap_mode='r') for n in ('today', 'bounds eye', 'vote eye', 'vote read', 'alone eye')}
    arms['CURE two-reads'] = np.load(G / 'home/cure.npy', mmap_mode='r')
    print('strength/likeness against the plane by eye, 64 px\n' + ' ' * 12 + ''.join(f'{n:>17}' for n in arms))
    for p, eye in TWELVE.items():
        q = fine(np.ascontiguousarray(square(w.planes[numbers.index(eye)], p, corner, HALF + 8)[..., 1], np.float32))[HALF - 24:HALF + 40, HALF - 24:HALF + 40]
        row = []
        for a in arms.values():
            m = fine(np.ascontiguousarray(square(a, p, corner, HALF + 8)[..., 1], np.float32))[HALF - 24:HALF + 40, HALF - 24:HALF + 40]
            row.append('%.2f/%.2f' % alike(m, q, 8))
        print('%d,%d   ' % p + ''.join(f'{r:>17}' for r in row))
