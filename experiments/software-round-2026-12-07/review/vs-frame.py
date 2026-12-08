# python vs-frame.py <frame master> <x> <y> <size> <glint dump prefix> label=master [...]
"""Against the single frame at the crop's own focus (STREHL_ONLY_FRAME, restoration off, the same
placement): first the crop's offset to each arm by phase correlation of green (must be ~0), then
per mask class (core mask >= 0.99, ring 0 < mask < 0.99, outside) of the on-arm's mask: the fine-band
energy (DoG 0.7 - 1.6 px of green, squared, mean) over the frame's, the level over the frame's, and
the correlation of each arm's fine band with the frame's fine band (how much of the frame's
in-focus detail the arm reproduces, sign and place included)."""
import json, sys
import numpy as np, tifffile
from scipy import ndimage

fp, X, Y, S, dump = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
opt = {a[2:].split('=')[0]: int(a.split('=')[1]) for a in sys.argv[6:] if a.startswith('--')}
arms = [a.split('=', 1) for a in sys.argv[6:] if not a.startswith('--')]
rd = lambda p, dx=0, dy=0: np.asarray(tifffile.memmap(p)[Y + dy:Y + dy + S, X + dx:X + dx + S, 1]).astype(np.float64)
# --fdx/--fdy: read the frame's crop at an integer offset (its placement differs from the merge's)
f = rd(fp, opt.get('fdx', 0), opt.get('fdy', 0))
meta = json.loads(open(dump + '.json').read())
mask = np.fromfile(dump + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
m = np.repeat(np.repeat(mask[Y // 2:(Y + S) // 2 + 1, X // 2:(X + S) // 2 + 1], 2, 0), 2, 1)[Y % 2:Y % 2 + S, X % 2:X % 2 + S]
band = lambda a: ndimage.gaussian_filter(a, 0.7) - ndimage.gaussian_filter(a, 1.6)
fb = band(f)
cls = {'core': m >= 0.99, 'ring': (m > 0) & (m < 0.99), 'outside': m <= 0}
inner = np.zeros_like(m, bool); inner[8:-8, 8:-8] = True


def shift(a, b):
    A = np.fft.fft2(a - a.mean()); B = np.fft.fft2(b - b.mean())
    r = np.fft.ifft2(A * np.conj(B) / (np.abs(A * np.conj(B)) + 1e-12)).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    return (y if y < S // 2 else y - S, x if x < S // 2 else x - S)


out = {'crop': [X, Y, S], 'class_share': {c: float(s.mean()) for c, s in cls.items()}}
for lab, p in arms:
    a = rd(p); ab = band(a)
    r = {'offset_to_frame_px': [int(v) for v in shift(a, f)]}
    for c, s in cls.items():
        s = s & inner
        if s.sum() < 50:
            continue
        r[c] = {'energy_over_frame': float((ab[s] ** 2).mean() / (fb[s] ** 2).mean()),
                'level_over_frame': float(a[s].mean() / f[s].mean()),
                'corr_with_frame_fine': float(np.corrcoef(ab[s], fb[s])[0, 1])}
    out[lab] = r
print(json.dumps(out, indent=1))
