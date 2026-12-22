"""The light of the rim, the purple edge and the speckle in the finished HDR pictures, in nits, before and after.
python nits.py <picture> [arm avif] -> table on stdout.

Rim: at each glint of the lane's list, the pixels on the outline of its box (from the lane's counts, the box in the master).
Purple: pixels whose Rec.2020 red and blue are both over 1.15 x green and 5 nits, in one side and not in the other, within
the pixels the fix changes. Speckle: local rms (5 x 5) of the ICtCp colour in changed pixels over 20 nits.
Colour difference: dE ITP (BT.2124), as it stands (enlarged view) and after the eye's blur at 60 px a degree
(luminance 0.6 px, colour 2.0 px sigma, ARGUED), a stand-in for a look at 100 %. One unit is about one just visible step."""
import json, sys
import numpy as np
from scipy import ndimage as ndi
from rl import LANE, S, finished, nits
F = {'n11': ('n11-base-hdr.avif', 'n11-rim-hdr.avif', 'n11-c22.json'), 'gs': ('gs-off-hdr.avif', 'gs-rim-hdr.avif', 'gs.json'),
     'dfly': ('dfly-off-hdr.avif', 'dfly-rim-hdr.avif', 'dfly.json')}
LMS = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
ICT = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096


def pq(n):
    y = np.maximum(n, 0) / 10000
    m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    return ((c1 + c2 * y ** m1) / (1 + c3 * y ** m1)) ** m2


def itp(n):
    v = pq(n @ LMS.T) @ ICT.T
    return v * np.array([720, 360, 720])


Y = np.array([.2627, .678, .0593])


def eye(n):
    """Blur light as the eye would at 100 %: luminance little, colour more."""
    y = n @ Y
    yb = ndi.gaussian_filter(y, .6)
    c = np.stack([ndi.gaussian_filter(n[..., k] - y, 2.0) for k in range(3)], -1)
    return np.maximum(yb[..., None] + c, 0)


if __name__ == '__main__':
    pic = sys.argv[1]
    a = finished(LANE / 'runs' / F[pic][0])
    b = finished(sys.argv[2] if len(sys.argv) > 2 else LANE / 'runs' / F[pic][1])

    def crop(m, x, y, h):
        return nits(np.asarray(m[y - h:y + h, x - h:x + h])).astype(np.float64)
    print('== rim of the lane\'s outlined glints')
    rows = []
    for d in json.load(open(LANE / 'counts' / F[pic][2]))['list']:
        x0, y0, w, h = d['box']
        x, y = x0 + w // 2, y0 + h // 2
        if min(x, y) < 30 or x > 9474 or y > 6306:
            continue
        A, B = crop(a, x, y, 24), crop(b, x, y, 24)
        m = np.zeros((48, 48), bool)
        Y0, X0 = 24 - h // 2, 24 - w // 2
        m[Y0:Y0 + h, X0:X0 + w] = True
        m[Y0 + 1:Y0 + h - 1, X0 + 1:X0 + w - 1] = False
        core = np.zeros_like(m); core[Y0 + 2:Y0 + h - 2, X0 + 2:X0 + w - 2] = True
        c = 'RGB'.index(d['channel'])
        de = np.sqrt(((itp(A) - itp(B)) ** 2).sum(-1)); ee = np.sqrt(((itp(eye(A)) - itp(eye(B))) ** 2).sum(-1))
        rows.append([(A @ Y).max(), (A @ Y)[m].mean(), (B @ Y)[m].mean(), A[..., c][m].mean(), B[..., c][m].mean(),
                     A[..., c][core].mean() if core.any() else np.nan, B[..., c][core].mean() if core.any() else np.nan, de[m].max(), ee[8:-8, 8:-8].max()])
    r = np.array(rows)
    print('glints %d; medians in nits: glint peak %.0f; rim luminance %.1f -> %.1f; rim in its weak channel %.1f -> %.1f; core in that channel '
          '%.1f -> %.1f; largest dE ITP on the rim %.1f; at 100 %% %.1f (over 1: %d, over 3: %d)' % ((len(r),) + tuple(np.nanmedian(r, 0)) + ((r[:, 8] > 1).sum(), (r[:, 8] > 3).sum())))
    print('== whole picture, tiles of 1024')
    tot = np.zeros(8); out = []
    from rl import MASTERS, master
    ma = master(MASTERS[pic][0]); mb = master(sys.argv[3] if len(sys.argv) > 3 else MASTERS[pic][1])
    sp = [[], []]; pl = []
    for ty in range(0, a.shape[0], 1024):
        for tx in range(0, a.shape[1], 1024):
            A = nits(np.asarray(a[ty:ty + 1024, tx:tx + 1024])).astype(np.float64); B = nits(np.asarray(b[ty:ty + 1024, tx:tx + 1024])).astype(np.float64)
            D = (np.asarray(ma[ty:ty + 1024, tx:tx + 1024, :3]) != np.asarray(mb[ty:ty + 1024, tx:tx + 1024, :3])).any(-1)
            far = ~ndi.binary_dilation(D, iterations=9) & ((A @ Y) > 20)
            ch = D
            if not ch.any():
                continue
            I, J = itp(A), itp(B)
            de = np.sqrt(((I - J) ** 2).sum(-1))
            ee = np.sqrt(((itp(eye(A)) - itp(eye(B))) ** 2).sum(-1))
            if far.any():
                out.append(np.array([far.sum(), (de[far] > 3).sum(), (ee[far] > 1).sum(), (ee[far] > 3).sum()]))
            pa, pb = [(np.minimum(v[..., 0], v[..., 2]) > 1.15 * v[..., 1]) & (np.minimum(v[..., 0], v[..., 2]) > 5) for v in (A, B)]
            new, gone = pb & ~pa & ch, pa & ~pb & ch
            tot += [ch.sum(), (de > 3).sum(), (de > 10).sum(), (ee > 1).sum(), (ee > 3).sum(), new.sum(), gone.sum(), ndi.label(new, np.ones((3, 3)))[1]]
            near = ndi.maximum_filter(A @ Y, 25)
            if new.any():
                pl.append(np.stack([(A @ Y)[new], (B @ Y)[new], near[new], B[new].max(-1), de[new], ee[new]], -1))
            lit = ch & ((A @ Y) > 20)
            if lit.any():
                for k, v in enumerate((I, J)):
                    q = v[..., 1:]
                    s = sum(ndi.uniform_filter(q[..., c] ** 2, 5) - ndi.uniform_filter(q[..., c], 5) ** 2 for c in (0, 1))
                    sp[k].append(np.sqrt(np.maximum(s, 0))[lit])
    print('changed px %d; dE over 3 %d, over 10 %d; at 100 %%: over 1 %d, over 3 %d; purple px new %d (in %d groups), gone %d' % (tot[0], tot[1], tot[2], tot[3], tot[4], tot[5], tot[7], tot[6]))
    o = np.sum(out, 0); print('control, px over 20 nits the fix does not touch (the encoder alone): %d; dE over 3 %.3f %%, at 100 %% over 1 %.3f %%, over 3 %.3f %%' % (o[0], *(100 * o[1:] / o[0])))
    if pl:
        p = np.concatenate(pl); print('new purple px: luminance %.1f -> %.1f nits, its largest channel %.1f, the brightest px within 12 px %.0f; dE %.1f, at 100 %% %.1f (medians); 90th percentile luminance %.1f nits' % (*[np.median(p[:, k]) for k in (0, 1, 3, 2, 4, 5)], np.percentile(p[:, 1], 90)))
    print('colour speckle, median local rms, dE units: %.2f -> %.2f' % tuple(np.median(np.concatenate(s)) for s in sp))
