"""Second pass: the dark ground of real A7CR frames, for the zero clamp (A20) and the calibrated format.

    python -I raw_dark.py <a.ARW> <b.ARW> [<c.ARW> ...]

Frames restored from the capture's lossless archives into scratch (their SHA-256 equal the receiver's
record). Read with rawpy (the library, not its source), `raw_image_visible` copied inside the context.

1. Ground: photosites in 32 x 32 blocks whose median is within 3 DN of black and whose 95th percentile
   is within 8 DN, in every frame (the black ground, far from the subject).
2. Temporal read noise per CFA colour: sd of (a - b) / sqrt(2) over ground photosites, frames a, b of
   the same scene; against the noise profile's 1.334 DN (`profile.rs:429`).
3. The zero clamp: mean of max(v - black, 0) against mean of v - black per frame on the ground: the bias
   the engine's per-frame clamp (`merge_cmd.rs:5022`, `align_cmd.rs:4952`, `fold.wgsl:787`) adds, which a
   merge of many frames averages in, not out.
4. The calibrated format (`strehl-raw-codec/src/calibrated.rs:107-130`, k = 1, the profile's G1 model:
   gain 0.404 DN/e, read 1.334 DN): its bins rebuilt here; the largest error of each sample against the
   noise actually measured at its level (the ground's for the shadows).
"""
import sys

import numpy as np
import rawpy

paths = sys.argv[1:]
frames = []
for p in paths:
    with rawpy.imread(p) as r:
        a = r.raw_image_visible.copy().astype(np.float64)
        black = float(np.mean(r.black_level_per_channel))
        white = float(r.white_level)
        colors = r.raw_colors_visible.copy()
    frames.append(a)
print(f'{len(frames)} frames, {frames[0].shape}, black {black}, white {white}')
h, w = frames[0].shape
B = 32
ok = np.ones((h // B, w // B), bool)
for a in frames:
    t = a[:h // B * B, :w // B * B].reshape(h // B, B, w // B, B).transpose(0, 2, 1, 3).reshape(h // B, w // B, -1)
    med = np.median(t, axis=2) - black
    p95 = np.percentile(t, 95, axis=2) - black
    ok &= (np.abs(med) <= 3) & (p95 <= 8)
mask = np.zeros((h, w), bool)
mask[:h // B * B, :w // B * B] = np.repeat(np.repeat(ok, B, 0), B, 1)
print(f'ground: {mask.mean() * 100:.1f} % of the active area')
names = {0: 'R', 1: 'G', 2: 'B', 3: 'G2'}
print('2. temporal read noise on the ground, sd((a-b)/sqrt 2), DN; the profile: 1.334')
for c in sorted(set(colors.ravel())):
    m = mask & (colors == c)
    d = (frames[0] - frames[1])[m] / np.sqrt(2)
    print(f'   {names.get(int(c), c)}: {d.std():.3f} ({m.sum()} photosites)')
print('3. the zero clamp on the ground, DN: signed mean, clamped mean, bias (clamped - signed), bias / sd')
for i, a in enumerate(frames):
    for c in sorted(set(colors.ravel())):
        m = mask & (colors == c)
        v = a[m] - black
        s, cl = v.mean(), np.maximum(v, 0).mean()
        print(f'   frame {i} {names.get(int(c), c)}: {s:+.3f} {cl:+.3f} bias {cl - s:+.3f} ({(cl - s) / v.std():.2f} sd)')
# 4. calibrated bins
gain, read, k = 0.404, 1.334, 1.0
WHITE = 16383
def sigma(v):
    return np.sqrt(gain * max(v - black, 0.0) + read * read)
widths, starts = [], []
v = 0
while v < WHITE:
    wd = 1
    while True:
        w2 = wd + 2
        mid = v + (w2 - 1) // 2
        if v + w2 <= WHITE and (w2 * w2 - 1) <= (k * sigma(mid)) ** 2:
            wd = w2
        else:
            break
    starts.append(v)
    widths.append(wd)
    v += wd
starts, widths = np.array(starts), np.array(widths)
first_wide = starts[np.argmax(widths > 1)]
print(f'4. calibrated bins (k=1): exact (width 1) up to raw {first_wide} ({first_wide - black:.0f} DN over black); '
      f'width 3 from there, {int(widths.max())} at the top')
meas = np.mean([(frames[0] - frames[1])[mask & (colors == c)].std() / np.sqrt(2) for c in set(colors.ravel())])
for lvl in (0, 10, 20, 40, 100, 400, 2000):
    raw = black + lvl
    i = np.searchsorted(starts, raw, side='right') - 1
    err = (widths[i] - 1) / 2
    s_model = sigma(raw)
    s_meas = np.sqrt(gain * lvl + meas * meas)
    print(f'   {lvl:5d} DN over black: bin width {widths[i]}, largest error {err:.1f} DN = {err / s_model:.2f} model sd, '
          f'{err / s_meas:.2f} measured sd (read {meas:.3f} measured)')
