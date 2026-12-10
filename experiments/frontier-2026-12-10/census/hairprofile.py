"""Census lane, part 2: across-hair profiles of every plane for one isolated, nearly straight hair.

  python hairprofile.py <stack name> <x0> <y0> <w> <h> [axis=x] [out=<name>-hair]

Box in crop coordinates. The hair runs roughly along the other axis; per row (axis=x: the hair is near
vertical) the hair's centre is the luminance centroid above the row's median on the sharpest plane, a straight
line is fitted to the centres, and every plane's rows are resampled on that line (linear) and averaged. Saves
<out>-profiles.npz in the format blurlaw.py reads, and prints the master's and the planes' peak, width (second
moment, px) and the skirt: mean level at 6-10 px and 12-20 px from the centre in units of the peak.
"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import edge
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
name = pos[0]; x0, y0, w, h = (int(v) for v in pos[1:5])
z, lum, mas = edge.load(name)
planes = z['planes'].tolist()
sub = lum[:, y0:y0 + h, x0:x0 + w]; ms = mas[y0:y0 + h, x0:x0 + w]
if kv.get('axis', 'x') == 'y':
    sub = sub.transpose(0, 2, 1); ms = ms.T
n, R, C = sub.shape
sharp = int(np.argmax([np.percentile(s, 99.5) for s in sub]))
ref = sub[sharp]
cols = np.arange(C)
ex = np.clip(ref - np.median(ref, axis=1, keepdims=True), 0, None) ** 2
cen = (ex * cols).sum(axis=1) / np.maximum(ex.sum(axis=1), 1e-12)
p = np.polyfit(np.arange(R), cen, 1)
line = np.polyval(p, np.arange(R))
half = int(min(line.min(), C - 1 - line.max())) - 1
d = np.arange(-half, half + 1)
def resample(img):
    out = np.zeros((R, len(d)))
    for r in range(R):
        out[r] = np.interp(line[r] + d, cols, img[r])
    return out.mean(axis=0)
prof = np.stack([resample(s) for s in sub]); pm = resample(ms)
out = kv.get('out', name + '-hair')
np.savez(edge.SCR / 'stacks' / (out + '-profiles.npz'), d=d, planes=np.array(planes), prof=prof, master=pm, theta=0.0)
white = float(z['white'])
print('hair line slope %.3f px per row, centre rms about the line %.2f px, sharpest plane %d, half width %d' % (p[0], np.sqrt(((cen - line) ** 2).mean()), planes[sharp], half))
def stats(v):
    far = np.abs(d) >= half - 4
    base = np.median(v[far]); u = v - base; pk = u.max()
    c = (u * d).sum() / u.sum() if u.sum() > 0 else 0
    core = np.abs(d - c) <= 12
    w2 = np.sqrt(max((u[core] * (d[core] - c) ** 2).sum() / max(u[core].sum(), 1e-12), 0))
    s1 = u[(np.abs(d) >= 6) & (np.abs(d) <= 10)].mean() / pk; s2 = u[(np.abs(d) >= 12) & (np.abs(d) <= 20)].mean() / pk
    return base / white, pk / white, w2, s1, s2, u.sum() / white
print('            base     peak   width  skirt 6-10  skirt 12-20  integral   (base, peak, integral in tone whites)')
print('master   %7.4f  %7.4f  %5.2f   %7.4f    %7.4f   %7.3f' % stats(pm))
for i, k in enumerate(planes):
    print('plane %2d %7.4f  %7.4f  %5.2f   %7.4f    %7.4f   %7.3f' % ((k,) + stats(prof[i])))
