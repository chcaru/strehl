"""Every fallen top of u3 that a window holds and that is not as in the third candidate: does the sharp shot stand with the newer merge or with the merge without the grid? In the root of the light, no finish.
The sharp planes are chosen by the NEW file's neighbourhood and not by the top: most energy at .7 to 1.4 px over 17 px, glints left out (over .6 of white), middle of three; then the mean of three planes there and
two to each side. Height over the ring of the fallen colour within 1 px: newer merge, other merge, that shot (best of the five). `real`: the shot has four fifths of the newer merge's height, and the other
merge has less than four fifths of the shot's."""
from base3 import *
import tifffile
M = [np.rot90(tifffile.memmap(p, mode='r'), 1) for p in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', F / 'green-scarab-CANDIDATE-no-grid/merge/master.tiff')]; G = [r for r in json.loads((O / 'fell-both.json').read_text()) if r['zone'] == 'grid']; h = 24; out = []
for n in WINDOWS:
    z = np.load(O / f'cubes-{n}.npz'); x0, y0 = base.CORNER[n]; b = np.load(A / f'out/base-{n}.npy', mmap_mode='r')
    for r in G:
        x, y, c = r['x'], r['y'], r['c']; key = f'{x},{y}'
        if key not in z: continue
        a = np.float32(z[key]); s = np.s_[y - h:y + h + 1, x - h:x + h + 1]; m = [np.sqrt(np.maximum(np.array(v[s], np.float32), 0)) for v in M]; k = float(np.sqrt(np.asarray(b[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1]).mean() / np.square(m[0]).mean())); m = [v * k for v in m]; dark = m[0].max(2) < .6 * a.max(); w = np.s_[h - 8:h + 9, h - 8:h + 9]; e = []
        for p in a: g = p[..., 1]; q = cv2.GaussianBlur(g, (0, 0), .7) - cv2.GaussianBlur(g, (0, 0), 1.4); e.append(float((q[w] ** 2)[dark[w]].mean() / g[w][dark[w]].mean() ** 2) if dark[w].any() else 0)
        at = int(np.argmax([np.median(e[max(i - 1, 0):i + 2]) for i in range(len(e))])); top = lambda v: float(ff(v)[h - 1:h + 2, h - 1:h + 2, c].max()); shots = [top(a[max(at + d - 1, 0):at + d + 2].mean(0)) for d in (-2, -1, 0, 1, 2) if 0 <= at + d < len(a)]; A0, B0, S0 = top(m[0]), top(m[1]), max(shots); out.append((x, y, 'rgb'[c], r['newer'], r['new'], round(A0, 2), round(B0, 2), round(S0, 2), at, S0 >= .8 * A0 and B0 < .8 * S0 and A0 > .3))
real = [o for o in out if o[-1]]; print(len(out), 'tops in windows; the shot stands with the newer merge at', len(real)); [print(o) for o in sorted(real, key=lambda o: o[1])]; print('the rest:'); print([o[:9] for o in out if not o[-1]])
json.dump(out, open(O / 'side.json', 'w'), default=float)
