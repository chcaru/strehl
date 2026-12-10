"""Census lane: fine-band contrast by field position on a master (softness toward the corners).

  python field.py <tag> [block=64]

Per block of the master's green: contrast power B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px (Hann, axis bins
out). Blocks on measured depth cells with a level above the 40th percentile. Medians of B2/B1 and B3/B1 by
radius zone (fifths of the half diagonal) and by quadrant, as ratios to the innermost zone.
Fooled by content: a subject whose texture changes across the frame reads as field dependence. Only a uniform
texture (the PLA print, M1 / E1) is a fair probe; on others it is orientation only.
"""
import pathlib, sys
import numpy as np, tifffile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag = pos[0]; B = int(kv.get('block', 64))
m = tifffile.memmap(str(frames.SCR / 'out' / tag / 'master.tiff'), mode='r')
d = tifffile.imread(str(frames.SCR / 'out' / tag / 'result.depth.tif'))
H, W = m.shape[:2]
fy = np.fft.fftfreq(B)[:, None]; fx = np.fft.rfftfreq(B)[None, :]; fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / B) | (np.abs(fx) < 1.5 / B)
bands = [(fr >= lo) & (fr < hi) & ~axis for lo, hi in ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))]
win = np.hanning(B)[:, None] * np.hanning(B)[None, :]
thr = np.percentile(np.asarray(m[::16, ::16, 1]), 40)
rows = []
for y in range(0, H - B + 1, B):
    g = np.asarray(m[y:y + B, :, 1], np.float32)
    for x in range(0, W - B + 1, B):
        c = d[1, y // 16:(y + B) // 16, x // 16:(x + B) // 16]
        t = g[:, x:x + B]; mu = t.mean()
        if c.min() <= 0.5 or mu < thr:
            continue
        F = np.abs(np.fft.rfft2((t / mu - 1) * win)) ** 2
        p = [float(F[b].sum()) for b in bands]
        if p[0] > 0:
            rows.append((x + B / 2, y + B / 2, p[0], p[1], p[2], float(np.median(d[0, y // 16:(y + B) // 16, x // 16:(x + B) // 16]))))
r = np.array(rows)
rad = np.hypot(r[:, 0] - W / 2, r[:, 1] - H / 2) / np.hypot(W / 2, H / 2)
l2, l3 = np.log(r[:, 3] / r[:, 2]), np.log(r[:, 4] / r[:, 2])
print(tag, 'blocks', len(r))
base = None
for i in range(5):
    s = (rad >= i / 5) & (rad < (i + 1) / 5)
    if s.sum() < 30:
        continue
    v = (np.median(l2[s]), np.median(l3[s]), np.median(np.log(r[s, 2])))
    base = base or v
    print('radius %.1f-%.1f  n %5d  B2/B1 %.3f  B3/B1 %.3f  B1 %.3f  focus plane median %.1f' % (i / 5, (i + 1) / 5, s.sum(), np.exp(v[0] - base[0]), np.exp(v[1] - base[1]), np.exp(v[2] - base[2]), np.median(r[s, 5])))
for name, s in (('left', r[:, 0] < W / 2), ('right', r[:, 0] >= W / 2), ('top', r[:, 1] < H / 2), ('bottom', r[:, 1] >= H / 2)):
    print('%-6s n %5d  B2/B1 %.3f  B3/B1 %.3f' % (name, s.sum(), np.exp(np.median(l2[s]) - base[0]), np.exp(np.median(l3[s]) - base[1])))
