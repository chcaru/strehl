"""Line 1 on other ground than the one level of the author's scene: how far the noise of the merge stands over that of the average, and what does it.

    python ground.py SCRIPTS STORE            BENCH_PROGRAM set

30 planes of 1000 x 900 px, noise as a camera's. The ground is one level, or rises across the picture; below it lies a band of texture, sharp in plane 15, or none.
The ratio is told by the distance from the band, for five parts of the picture from left to right; the same planes each time but for what is named."""
import pathlib
import shutil
import sys

import cv2
import numpy as np

scripts, store = sys.argv[1:3]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

pathlib.Path(store).mkdir(exist_ok=True)
W, H, N, EDGE = 1000, 900, 30, 600
soft = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), float(s)) if s > .05 else np.asarray(a, np.float32)
drawn = soft(np.random.default_rng(1).standard_normal((H, W)), .9)
drawn *= .15 / drawn.std()
rises = np.broadcast_to(300 * 20 ** (np.arange(W, dtype=np.float32) / (W - 1)), (H, W))
wave = np.broadcast_to(1500 * (1 + .5 * np.sin(np.arange(W, dtype=np.float32) / 40)), (H, W))


def ask(name, ground, textured, noise=(.404, 1.334), at=EDGE, **k):
    planes, truth = [], None
    for p in range(N):
        t = np.zeros((H, W), np.float32)
        if textured:
            full = drawn.copy()
            full[:at] = 0
            t = soft(full, 1. * abs(p - 15))
        clean = (ground * (1 + t))[..., None] * np.float32([.7, 1, .5])
        lot = np.random.default_rng([5, p])
        planes.append(np.float32(clean + lot.standard_normal(clean.shape) * np.sqrt(noise[0] * np.maximum(clean, 0) + noise[1] ** 2)))
        if truth is None:
            truth = ground[..., None] * np.float32([.7, 1, .5])
    w = b.stack_from(planes, white=14848, noise=noise, store=store, **k)
    mean = np.mean(planes, 0)
    off, base = (v - truth for v in (w.whole, mean))
    smooth = lambda v: soft(v, 4)
    print(f'{name}\n    ' + 'px above the band: the ratio in five parts from left to right, green; in brackets after a smoothing of 4 px')
    for far in ((330, 560), (150, 250), (80, 130), (50, 80)) if textured else ((60, 560),):
        rows = np.s_[at - far[1]:at - far[0]]
        parts = [np.s_[rows, 20 + 192 * i:20 + 192 * (i + 1)] for i in range(5)]
        std = lambda v, q: float((v[q][..., 1] - v[q][..., 1].mean()).std())
        a, z = smooth(off), smooth(base)
        print(f'    {far[0]:4d} to {far[1]}: ' + '  '.join(f'{std(off, q) / std(base, q):.3f} ({std(a, q) / std(z, q):.3f})' for q in parts), flush=True)
    shutil.rmtree(w.folder)


flat = np.full((H, W), 1500, np.float32)
ask('one level of 1500, no texture', flat, False)
ask('one level of 1500, a band of texture', flat, True)
ask('it rises from 300 to 6000, no texture', rises, False)
ask('it rises from 300 to 6000, a band of texture', rises, True)
ask('waves of light of 250 px, half as strong as the ground, no texture', wave, False)
ask('one level of 6000, a band of texture', flat * 4, True)
