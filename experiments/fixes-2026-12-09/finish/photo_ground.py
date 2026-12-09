"""Engine photograph (result.tiff): ground pure black and near-edge detail, region off vs robust.

python photo_ground.py <out.json> <label> <off/result.tiff> <robust/result.tiff> [crop x0 y0]
Ground: the audit's definition (ground.py) on the OFF photograph's 8-bit codes (16-bit rounded):
at least ~48 px from any code above 26, with a 31 px mean below code 8; both arms counted on it.
Detail: coded luma of the 16-bit sRGB samples x 255, DoG bands b0/b1, zones from the OFF arm:
subject = largest channel above code 26, near = 0-64 px outside it. kept = sum(b_r^2)/sum(b_o^2),
gain = sum(b_o b_r)/sum(b_o^2). Also the sha256 of each photograph and the share of all pixels
that differ. With `crop x0 y0` (or `crop auto`, at the strongest change near the subject): a 256 px native crop of both arms (8-bit, identical transform)
plus x8 stretch, to C:/strehl-scratch/sw/shared/finish/.
"""
import sys, json, pathlib, hashlib
import numpy as np, tifffile
from PIL import Image
from scipy import ndimage as ndi
def census(codes, ground):
    g = codes[ground]
    return {'px': int(g.size), 'zero': float(np.mean(g == 0)), 'code1_2': float(np.mean((g >= 1) & (g <= 2))),
            'ge3': float(np.mean(g >= 3)), 'p999': float(np.percentile(g, 99.9)) if g.size else None}
out_path, label, po, pr = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
o = tifffile.imread(po); r = tifffile.imread(pr)
assert o.dtype == np.uint16 and o.shape == r.shape
to8 = lambda a: ((a.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)
o8, r8 = to8(o), to8(r)
H, W = o8.shape[:2]
mx = o8.max(-1)
far = ~ndi.binary_dilation(mx[::4, ::4] > 26, iterations=12)
dark = ndi.uniform_filter(mx[::4, ::4].astype(np.float32), 8) < 8
ground = np.kron(far & dark, np.ones((4, 4), bool))[:H, :W]
rec = {'label': label, 'sha256': [sha(po), sha(pr)], 'ground_frac': float(ground.mean()),
       'off': census(mx, ground), 'robust': census(r8.max(-1), ground),
       'px_changed_frac': float(np.mean(np.any(o != r, -1)))}
lum = lambda a: (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).astype(np.float32) / 257.0
yo, yr = lum(o), lum(r)
subject = ndi.binary_opening(mx > 26, iterations=1)
near = ndi.binary_dilation(subject, iterations=64) & ~subject
def b01(y):
    g1 = ndi.gaussian_filter(y, 1); g2 = ndi.gaussian_filter(y, 2); return y - g1, g1 - g2
bo, br = b01(yo), b01(yr)
for zone, m in [('near', near), ('subject', subject)]:
    rec[zone] = {'px': int(m.sum())}
    for k in range(2):
        a, b = bo[k][m].astype(np.float64), br[k][m].astype(np.float64)
        rec[zone][f'b{k}_kept'] = float((b * b).sum() / max((a * a).sum(), 1e-30))
        rec[zone][f'b{k}_gain'] = float((a * b).sum() / max((a * a).sum(), 1e-30))
if len(sys.argv) > 5 and sys.argv[5] == 'crop':
    n = 256
    if sys.argv[6] == 'auto':  # the strongest change near the subject
        sm = ndi.uniform_filter((np.abs(yr - yo) * near)[::8, ::8], n // 8)
        iy, ix = np.unravel_index(np.argmax(sm), sm.shape)
        x0, y0 = int(max(0, min(W - n, ix * 8 - n // 2))), int(max(0, min(H - n, iy * 8 - n // 2)))
    else:
        x0, y0 = int(sys.argv[6]), int(sys.argv[7])
    ca, cb = o8[y0:y0 + n, x0:x0 + n], r8[y0:y0 + n, x0:x0 + n]
    sep = np.full((n, 4, 3), 255, np.uint8); st = lambda c: np.clip(c.astype(np.int32) * 8, 0, 255).astype(np.uint8)
    Image.fromarray(np.concatenate([ca, sep, cb, sep, st(ca), sep, st(cb)], 1)).save(
        f'C:/strehl-scratch/sw/shared/finish/{label}-photo-off-vs-robust-x{x0}-y{y0}.png')
    rec['crop'] = [x0, y0, n]
print(json.dumps(rec), flush=True)
p = pathlib.Path(out_path); allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec; p.write_text(json.dumps(allr, indent=1))
