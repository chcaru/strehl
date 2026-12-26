"""The folds: python -B folds.py <window> base | pits [k/n]. Everything on the card stands under the bench's own hold, a few folds at a time. Leaves data/<window>/*.npy, over the window less 256 px a side."""
from common import *
from bench import render
import time
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}; CURE = HAZE | {'STREHL_PYRAMID_PITS': 'two-reads'}; OFF, SHIFT = 256, 24
def inner(n):
    w = win(n); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]; return w
def by(w): return {} if w.build.startswith('43e1eafc4e02') else dict(filled_by=w.build)
def pits(n): return [p for f in sorted(D.glob(f'pits-{n}-*.json')) for p in json.loads(f.read_text()) if p['range']]
def cut(w, a, p, M=64):
    x0, y0 = w.where(0, 0); i, j = p['y'] - y0, p['x'] - x0; return np.array(a[i - M:i + M, j - M:j + M])
def quiet():
    while pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists(): time.sleep(5)
if __name__ == '__main__':
    n, what = sys.argv[1:3]; w = inner(n); O = D / n; O.mkdir(exist_ok=True); print(n, w.shape, w.where(0, 0), w.numbers == list(range(182)), flush=True)
    if what == 'base':
        quiet()
        with render.held(f'pit planes, base folds of {n}', need=14):
            np.save(O / 'chosen.npy', bench.fold(w, HAZE, **by(w)).light); print('chosen', flush=True)
            np.save(O / 'cure.npy', bench.fold(w, CURE, **by(w)).light); print('cure', flush=True)
        if n == 'six': print('chosen folded anew against the whole render, most and 99.9 %:', *np.percentile(np.abs(np.load(O / 'chosen.npy') - w.whole), [100, 99.9]))
    else:
        jobs = {}
        for p in pits(n):
            lo, hi = p['range']; r = tuple(range(lo, hi + 1)); up = SHIFT if hi + SHIFT < 182 else -SHIFT
            for arm, q in (('mine', r), ('held', tuple(k for k in r if k != p['judge'])), ('placebo', tuple(k + up for k in r)), ('even', r[::2]), ('odd', r[1::2])):
                f = O / f"{p['x']}-{p['y']}-{arm}.npy"
                if not f.exists(): jobs.setdefault(q, []).append((p, f))
        todo = sorted(jobs); print(len(todo), 'folds', flush=True)
        for at in range(0, len(todo), 8):
            quiet()
            with render.held(f'pit planes, folds of {n}', need=14):
                for q in todo[at:at + 8]:
                    a = bench.fold(w, HAZE, planes=q, **by(w)).light
                    for p, f in jobs[q]: np.save(f, cut(w, a, p))
            print(at + 8, time.strftime('%H:%M:%S'), flush=True)
