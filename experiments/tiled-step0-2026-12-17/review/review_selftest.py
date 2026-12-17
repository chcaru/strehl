"""Self-tests of review_detail.py on synthetic pictures, before any real reading (controls first).

1. Shift sign and size: b = a moved by a known sub-pixel shift; measure_shift must return the shift that puts b on a.
2. Known detail limit: a 1/f texture blurred by a Gaussian (sigma s) plus white noise in each half: the S/N curve is
   predictable; f10 must match the analytic crossing.
3. Flat: two halves of pure noise: S/N far under 10 everywhere.
4. A misregistered pair (0.9 px) read with 'none' must fall; with the model and free corrections it must return to
   the registered pair's reading, and on pure noise the corrections must not create signal.
5. Scale: the same texture seen at 1x and enlarged 2.85x (Lanczos) must read a ratio near 1.

    python -I review_selftest.py <out.txt>
"""
import pathlib
import sys

import cv2
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import review_detail as R  # noqa: E402

out = []


def say(s):
    out.append(s)
    print(s, flush=True)


rng = np.random.default_rng(1)
N = 2048
f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None, :])
amp = 1.0 / np.maximum(f, 1.0 / N)
tex = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp).real
tex = 1.0 + 0.25 * tex / tex.std()

# 1. shift sign
for true in ((0.37, -0.21), (-0.9, 0.55)):
    b = np.fft.ifft2(ndimage.fourier_shift(np.fft.fft2(tex), true)).real
    d = R.measure_shift(tex[512:1024, 512:1024], b[512:1024, 512:1024])
    say('shift test: b = a moved by %s; measure_shift returns %s (must be the negative)' % (true, np.round(d, 3)))

# 2. known detail limit
sig, sd = 1.2, 0.01
clean = ndimage.gaussian_filter(tex, sig)
a = (clean + rng.normal(0, sd, clean.shape)).astype(np.float32)
b = (clean + rng.normal(0, sd, clean.shape)).astype(np.float32)
Ss, Ns = [], []
for cy in range(400, N - 400, 256):
    for cx in range(400, N - 400, 256):
        s, n = R.tile_SN(a, b, cy, cx, 512, 1.0, None)
        Ss.append(s), Ns.append(n)
snr = np.mean(Ss, 0) / np.mean(Ns, 0)
fm, _ = R.crossing(snr, 0.5, 10.0)
# analytic: S(f) = PSD of clean (contrast), N = sd^2 / mean^2 per px; compute numerically from the clean texture
Sa, Na = [], []
for cy in range(400, N - 400, 256):
    for cx in range(400, N - 400, 256):
        t = R.cut(clean, cy, cx, 512, 0)
        mu = t.mean()
        A = np.fft.fft2((t / mu - 1) * R.hann(512))
        fr = np.hypot(np.fft.fftfreq(512)[:, None], np.fft.fftfreq(512)[None, :])
        idx = np.digitize(fr, R.EDGES) - 1
        ok = (idx >= 0) & (idx < len(R.MID))
        cnt = np.bincount(idx[ok], minlength=len(R.MID))
        Sa.append(np.bincount(idx[ok], weights=(np.abs(A) ** 2)[ok], minlength=len(R.MID)) / np.maximum(cnt, 1))
        Na.append(np.full(len(R.MID), (sd / mu) ** 2 * (R.hann(512) ** 2).sum()))
fa, _ = R.crossing(np.mean(Sa, 0) / np.mean(Na, 0), 0.5, 10.0)
say('known limit: f10 measured %.4f, from the clean texture and the planted noise %.4f' % (fm, fa))

# 3. flat
na = rng.normal(1.0, 0.02, (N, N)).astype(np.float32)
nb = rng.normal(1.0, 0.02, (N, N)).astype(np.float32)
Ss, Ns = [], []
for cy in range(400, N - 400, 256):
    for cx in range(400, N - 400, 256):
        for sh in (None, R.measure_shift(R.cut(na, cy, cx, 512, 0), R.cut(nb, cy, cx, 512, 0))):
            pass
        s, n = R.tile_SN(na, nb, cy, cx, 512, 1.0, sh)
        Ss.append(s), Ns.append(n)
snr = np.mean(Ss, 0) / np.mean(Ns, 0)
say('flat noise, free shift applied: S/N above 0.05 cycles/px: median %.4f, max %.4f' % (
    np.median(snr[R.MID > 0.05]), np.max(snr[R.MID > 0.05])))

# 4. misregistration and corrections
shift = (0.6, -0.68)  # 0.9 px
bm = np.fft.ifft2(ndimage.fourier_shift(np.fft.fft2(b.astype(np.float64)), shift)).real.astype(np.float32)
res = {}
for mode in ('registered', 'none', 'free', 'model-exact'):
    Ss, Ns = [], []
    for cy in range(400, N - 400, 256):
        for cx in range(400, N - 400, 256):
            if mode == 'registered':
                s, n = R.tile_SN(a, b, cy, cx, 512, 1.0, None)
            elif mode == 'none':
                s, n = R.tile_SN(a, bm, cy, cx, 512, 1.0, None)
            elif mode == 'free':
                d = R.measure_shift(R.cut(a, cy, cx, 512, 0), R.cut(bm, cy, cx, 512, 0))
                s, n = R.tile_SN(a, bm, cy, cx, 512, 1.0, d)
            else:
                s, n = R.tile_SN(a, bm, cy, cx, 512, 1.0, (-shift[0], -shift[1]))
            Ss.append(s), Ns.append(n)
    res[mode] = R.crossing(np.mean(Ss, 0) / np.mean(Ns, 0), 0.5, 10.0)[0]
say('misregistered 0.9 px: f10 registered %.4f, none %.4f, free %.4f, exact correction %.4f' % (
    res['registered'], res['none'], res['free'], res['model-exact']))

# 5. scale
m = 2.85
# the small picture must cross S/N 10 below its own Nyquist, or both readings are censored and the test is empty
small_clean = cv2.resize(clean.astype(np.float32), None, fx=1 / m, fy=1 / m, interpolation=cv2.INTER_AREA)
small_a = (small_clean + rng.normal(0, 0.03, small_clean.shape)).astype(np.float32)
small_b = (small_clean + rng.normal(0, 0.03, small_clean.shape)).astype(np.float32)
big_a = cv2.resize(small_a, (N, N), interpolation=cv2.INTER_LANCZOS4)
big_b = cv2.resize(small_b, (N, N), interpolation=cv2.INTER_LANCZOS4)
Sc, Nc, Sw, Nw = [], [], [], []
Tw = int(round(512 / m))
for cy in range(400, N - 400, 256):
    for cx in range(400, N - 400, 256):
        s, n = R.tile_SN(big_a, big_b, cy, cx, 512, 1.0, None)
        Sc.append(s), Nc.append(n)
        s, n = R.tile_SN(small_a, small_b, cy / m, cx / m, Tw, m, None)
        Sw.append(s), Nw.append(n)
fc, fw = R.read(*map(np.array, (Sc, Nc, Sw, Nw)), 0.5, 0.5 / m, 10.0, 'mean')[:2]
say('scale: the same picture at 1/%.2f and enlarged back: f10 enlarged %.4f, small %.4f, ratio %.3f (truth 1 or '
    'a little under)' % (m, fc, fw, fc / fw))
pathlib.Path(sys.argv[1]).write_text('\n'.join(out) + '\n', encoding='utf-8')
