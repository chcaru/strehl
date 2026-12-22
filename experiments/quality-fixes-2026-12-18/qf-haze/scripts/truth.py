"""Synthetic stacks with a known truth, through the program's own BandMerge (image-quality-2026-11-02's synth-stack.py and its harness, not changed).

    python truth.py make                         two truths from the default master, and one with no fine detail at all
    python truth.py old <truth> <scene> <N> <contrast> <arm> [...]       the 2026-11-02 table's cells; an arm is ENV=VALUE, or default=1
    python truth.py smooth <arm> [...]           a smooth surface, plain and glossy; the first arm is the reference
    python truth.py haze <arm> [...]             the hole in small: dark skin with bright flakes on it, 60 planes along a tilt, error against the truth in the dark
                                                 within 40 px of a flake and far from any
"""
import os
import runpy
import subprocess
import sys

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, gaussian_filter, uniform_filter

W = r'C:\strehl-scratch\impl\qf-haze\truth'
EXE = r'C:\strehl-scratch\impl\qf-haze\target\release\iq-synth-merge.exe'
OLD = r'C:\strehl-scratch\impl\wt\qf-haze\experiments\image-quality-2026-11-02\synth-stack.py'
MAS = r'C:\strehl-scratch\impl\qf-javanicafinish\runs\p1\master.tiff'
os.makedirs(W, exist_ok=True)
S = runpy.run_path(OLD)
if sys.argv[1] == 'make':
    m = tifffile.memmap(MAS, mode='r')
    for n, (y, x) in {'skin': (4300, 4100), 'rim': (400, 2600)}.items():
        a = np.asarray(m[y:y + 1024, x:x + 1024, :3], np.float32)
        a = a.reshape(512, 2, 512, 2, 3).mean((1, 3))
        tifffile.imwrite(W + '\\%s.tif' % n, a)
        if n == 'skin':
            tifffile.imwrite(W + '\\soft.tif', np.stack([gaussian_filter(a[..., c], 6) for c in range(3)], -1))
        print(n, np.percentile(a[..., 1], (1, 50, 99)))
elif sys.argv[1] == 'smooth':                                     # a smooth surface with shape and no fine detail, plain and with bright places on it
    h, w, n = 384, 512, 60
    rng = np.random.default_rng(9)
    f = sum(a * v / v.std() for a, v in ((.10, gaussian_filter(rng.normal(size=(h, w)), 10)), (.2, gaussian_filter(rng.normal(size=(h, w)), 25))))
    d = (n - 1) * np.indices((h, w))[1] / (w - 1)
    for kind in ('plain', 'glossy'):
        T = 400 * (1 + f.clip(-.7, 1))
        yy, xx = np.indices((h, w))
        far = np.ones((h, w), bool)
        if kind == 'glossy':
            T = T / 8                                                  # a dark smooth body
            for cy, cx, r in ((90, 130, 12), (200, 300, 16), (300, 180, 10), (110, 420, 14)):
                q = np.hypot(yy - cy, xx - cx)
                T = np.where(q < r, 9000., T)
                far &= q > r + 24
        far[:16] = far[-16:] = far[:, :16] = far[:, -16:] = 0
        lev, ref = S['blur_levels'](T), None
        out = W + r'\smooth'
        os.makedirs(out, exist_ok=True)
        got = {}
        for seed in (0, 1):
            r2 = np.random.default_rng(100 + seed)
            for i in range(n):
                v = S['at_sigma'](lev, S['sigma_of'](i, d))
                q = np.maximum(v, 0) + 9
                (v + r2.normal(0, 1, v.shape) * np.sqrt(q)).astype('<f4').tofile(out + '\\frame-%03d.f32' % i)
                q.astype('<f4').tofile(out + '\\var-%03d.f32' % i)
            for arm in sys.argv[2:] if seed == 0 else sys.argv[2:3]:
                e = dict(os.environ, **dict(q.split('=') for q in arm.split()))
                subprocess.run([EXE, out, str(w), str(h), str(n)], env=e, check=True, stderr=subprocess.DEVNULL)
                got[arm, seed] = np.fromfile(out + r'\merged.f32', '<f4').reshape(h, w)
        first = sys.argv[2]
        ref = S['at_sigma'](lev, np.full((h, w), .7))
        rms = lambda v: float(np.sqrt((v[far] ** 2).mean()))  # noqa: E731
        noise = rms(got[first, 1] - got[first, 0]) / 2 ** .5
        lo = lambda v: uniform_filter(v, 9) - uniform_filter(v, 65)  # noqa: E731
        print('%s: noise of the first arm %.2f DN' % (kind, noise))
        for arm in sys.argv[2:]:
            g = got[arm, 0]
            print('    %-36s less the first %.2f DN (%.2f of its noise) | error against the truth %.2f DN, in 9 to 65 px %.2f | light over truth %.3f' % (
                arm, rms(g - got[first, 0]), rms(g - got[first, 0]) / noise, rms(g - ref), rms(lo(g - ref)), g[far].mean() / ref[far].mean()), flush=True)
elif sys.argv[1] == 'old':
    t, scene, n, con, *arms = sys.argv[2:]
    os.environ['CONTRAST'] = con
    S['main'].__globals__['HARNESS'] = EXE
    sys.argv = ['synth-stack.py', W + '\\%s.tif' % t, W + '\\w-%s-%s-%s-%s' % (t, scene, n, con), '0', '0', '512', n, scene, '--run', *arms]
    S['main']()
else:
    h, w, n = 384, 512, 60
    rng = np.random.default_rng(5)
    a = tifffile.imread(W + '\\skin.tif').astype(np.float64)[:h, :w] @ np.array([.2126, .7152, .0722])
    T = a / np.median(a) * 40                                      # skin at about 40 DN, as beside the flakes
    T = 40 + (T - 40).clip(-30, 120)
    F = np.zeros((h, w), bool)
    yy, xx = np.indices((h, w))
    for cy, cx, ry, rx in ((90, 130, 26, 12), (110, 260, 14, 30), (250, 180, 30, 16), (270, 330, 12, 26), (130, 400, 22, 14)):
        F |= ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 < 1
    T[F] = 9000
    d = (n - 1) * xx / (w - 1)
    lev = S['blur_levels'](T)
    out = W + r'\haze'
    os.makedirs(out, exist_ok=True)
    for i in range(n):
        f = S['at_sigma'](lev, S['sigma_of'](i, d))
        v = np.maximum(f, 0) + 9
        (f + rng.normal(0, 1, f.shape) * np.sqrt(v)).astype('<f4').tofile(out + '\\frame-%03d.f32' % i)
        v.astype('<f4').tofile(out + '\\var-%03d.f32' % i)
    ref = S['at_sigma'](lev, np.full((h, w), .7))                  # the sharp plane everywhere: the best any choice can do
    q = distance_transform_edt(~F)
    q[:16] = q[-16:] = 0
    zones = {'dark, 4 to 12 px from a flake': (q > 4) & (q <= 12), '12 to 40 px': (q > 12) & (q <= 40), 'over 40 px': q > 40}
    hp = lambda v: v - uniform_filter(v, 9)  # noqa: E731
    for arm in sys.argv[2:]:
        e = dict(os.environ, **dict(q.split('=') for q in arm.split()))
        subprocess.run([EXE, out, str(w), str(h), str(n)], env=e, check=True, stderr=subprocess.DEVNULL)
        g = np.fromfile(out + r'\merged.f32', '<f4').reshape(h, w)
        print(arm)
        for z, k in zones.items():
            a, b = hp(g)[k], hp(ref)[k]
            print('    %-30s light over truth %.2f | texture kept %.2f, error over truth\'s texture %.2f | at or under zero %.1f %%' % (
                z, g[k].mean() / ref[k].mean(), (a * b).mean() / (b * b).mean(), np.sqrt(((a - b) ** 2).mean() / (b * b).mean()), 100 * (g[k] <= 0).mean()))
        print('    flakes: light over truth %.3f' % (g[F].mean() / ref[F].mean()), flush=True)
        np.save(W + '\\haze-%s.npy' % arm.replace('=', '-').replace(' ', '_'), g)
