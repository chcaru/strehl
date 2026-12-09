"""Ground pure black, before/after (fix-finish-2026-12-09).

python ground_fix.py <out.json> <label> <before-dump> <after-dump> [<photo-before.tiff> <photo-after.tiff>]

Dumps are finish-fix.rs `dump` directories (disp8.u8, disp.f32, meta.json) of the same master and
recipe: before = the recipe as saved, after = the same with the ground key seeded under the arm's
switches. Ground: the audit's definition (experiments/audit-2026-12-08/finish/ground.py), taken from
the BEFORE view so both arms are counted on the same pixels: at least ~48 px from any code above
26, with a 31 px mean below code 8. Reported per arm: the share of ground pixels whose largest
channel is exactly 0, codes 1-2, 3 or more.
Detail: coded luma Y' of disp.f32 x 255, difference-of-Gaussian bands b0 (2-6 px) and b1 (4-12 px)
(audit fa.py). Zones from the BEFORE view: subject = largest channel above code 26; near = 0-64 px
outside the subject. kept = sum(b_after^2)/sum(b_before^2); gain = sum(ab)/sum(aa).
Engine photographs (16-bit result.tiff) are rounded to 8 bit and counted on the same ground.
Controls: an all-zero image reads 100 % zero; a planted code-1 square of 900 px in 90 000 reads 1 %;
identical arms give kept = gain = 1.
"""
import sys, json, pathlib
import numpy as np, tifffile
from scipy import ndimage as ndi

def census(codes, ground):
    g = codes[ground]
    return {'px': int(g.size), 'zero': float(np.mean(g == 0)), 'code1_2': float(np.mean((g >= 1) & (g <= 2))),
            'ge3': float(np.mean(g >= 3)), 'p999': float(np.percentile(g, 99.9)) if g.size else None}

z = np.zeros((300, 300), np.uint8); gm = np.ones_like(z, bool); z2 = z.copy(); z2[100:130, 100:130] = 1
assert census(z, gm)['zero'] == 1.0 and abs(census(z2, gm)['code1_2'] - 0.01) < 1e-9

def load(d):
    d = pathlib.Path(d); m = json.loads((d / 'meta.json').read_text())
    W, H = m['width'], m['height']
    d8 = np.fromfile(d / 'disp8.u8', np.uint8).reshape(H, W, 3)
    return d, m, d8

def luma_coded(d, H, W):
    f = np.fromfile(d / 'disp.f32', np.float32).reshape(H, W, 3)
    return (0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]) * 255

def b01(y):
    g1 = ndi.gaussian_filter(y, 1); g2 = ndi.gaussian_filter(y, 2)
    return y - g1, g1 - g2

out_path, label = sys.argv[1], sys.argv[2]
db, mb, b8 = load(sys.argv[3]); da, ma, a8 = load(sys.argv[4])
H, W = b8.shape[:2]
mx = b8.max(-1)
far = ~ndi.binary_dilation(mx[::4, ::4] > 26, iterations=12)
dark = ndi.uniform_filter(mx[::4, ::4].astype(np.float32), 8) < 8
ground = np.kron(far & dark, np.ones((4, 4), bool))[:H, :W]
rec = {'label': label, 'before': {'meta_seeded': mb.get('seeded'), 'switches': mb['switches']},
       'after': {'meta_seeded': ma.get('seeded'), 'switches': ma['switches']},
       'ground_frac': float(ground.mean()),
       'desktop_before': census(mx, ground), 'desktop_after': census(a8.max(-1), ground)}
subject = ndi.binary_opening(mx > 26, iterations=1)
near = ndi.binary_dilation(subject, iterations=64) & ~subject
yb = luma_coded(db, H, W); ya = luma_coded(da, H, W)
bb = b01(yb); ba = b01(ya)
for zone, m in [('near', near), ('subject', subject)]:
    rec[zone] = {'px': int(m.sum())}
    for k in range(2):
        a, b = bb[k][m].astype(np.float64), ba[k][m].astype(np.float64)
        rec[zone][f'b{k}_kept'] = float((b * b).sum() / max((a * a).sum(), 1e-30))
        rec[zone][f'b{k}_gain'] = float((a * b).sum() / max((a * a).sum(), 1e-30))
    rec[zone]['mean_code_before_after'] = [float(yb[m].mean()), float(ya[m].mean())]
rec['px_changed_frac'] = float(np.mean(np.any(a8 != b8, -1)))
if len(sys.argv) > 6:
    for tag, p in [('photo_before', sys.argv[5]), ('photo_after', sys.argv[6])]:
        r = tifffile.imread(p)
        r8 = ((r.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8).max(-1) if r.dtype == np.uint16 else r.max(-1)
        rec[tag] = census(r8, ground)
# the strongest change near the subject, for a witness crop
diff = np.abs(ya - yb) * near
k = 256
s = ndi.uniform_filter(diff[::8, ::8], k // 8)
iy, ix = np.unravel_index(np.argmax(s), s.shape)
rec['witness_origin'] = [int(max(0, min(W - k, ix * 8 - k // 2))), int(max(0, min(H - k, iy * 8 - k // 2)))]
print(json.dumps(rec), flush=True)
p = pathlib.Path(out_path)
allr = json.loads(p.read_text()) if p.exists() else {}
allr[label] = rec
p.write_text(json.dumps(allr, indent=1))
