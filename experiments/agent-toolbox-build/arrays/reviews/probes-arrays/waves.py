"""Broad waves of light, the same in every plane: nothing is sharper anywhere, so the merge should be the average. How far is it off the truth?

    python waves.py SCRIPTS STORE            BENCH_PROGRAM set

30 planes of 1000 x 600 px, light 1500 with waves from left to right. The bias is the mean of merge less truth down each column (600 px, so its own error is about .2 steps),
told as its root of the mean square over the columns; the noise is what is left, over that of the average. Green."""
import pathlib
import shutil
import sys

import numpy as np

scripts, store = sys.argv[1:3]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

pathlib.Path(store).mkdir(exist_ok=True)
W, H, N = 1000, 600, 30


def ask(period, deep, spread=None, **k):
    row = 1500 * (1 + deep * np.sin(2 * np.pi * np.arange(W) / period))
    clean = np.broadcast_to(row[None, :, None] * np.float32([.7, 1, .5]), (H, W, 3))
    var = .404 * clean + 1.334 ** 2 if spread is None else np.full_like(clean, spread ** 2)
    planes = [np.float32(clean + np.random.default_rng([5, p]).standard_normal(clean.shape) * np.sqrt(var)) for p in range(N)]
    w = b.stack_from(planes, white=14848, noise=(.404, 1.334) if spread is None else spread, store=store, **k)
    out = []
    for v in (w.whole, np.mean(planes, 0)):
        off = (v - clean)[30:-30, 30:-30, 1]
        out += [np.sqrt((off.mean(0) ** 2).mean()), (off - off.mean(0)).std()]
    m, q, a, z = out
    print(f'waves of {period} px, {deep:.0%} of the light, noise {"as a camera" if spread is None else spread}: bias of the merge {m:.2f} steps, of the average {a:.2f}; '
          f'noise of the merge over the average {q / z:.3f}; the bias in parts of the waves {m / max(1500 * deep / 2 ** .5, 1e-9) if deep else 0:.4f}', flush=True)
    shutil.rmtree(w.folder)


for period, deep in ((250, 0), (250, .5), (250, .1), (250, .02), (1000, .5), (60, .1), (60, .02), (20, .1)):
    ask(period, deep)
ask(250, .5, 25.)
ask(250, .1, 25.)
