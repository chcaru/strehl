"""qf-review-pinned: cool (blue-violet, lavender) casts at visible levels, white against off, whole frame.

    python -I rims.py run <off.npy> <white.npy> <out prefix> [lum]
    python -I rims.py control <off.npy> <out prefix>

Arrays: PQ codes (uint16, H x W x 3, Rec.2020), full size or the Web emulation. Light: PQ -> nits / 203, then
Rec.2020 -> BT.709 linear. A pixel is "cool" when its luma Y >= lum (default 0.25 of reference white: visible at
T1) and B >= 1.2 G (blue-violet or lavender: blue well over green; the green-gold subject's own colours have B
under G). "New" = cool in white and no cool pixel within 2 px in off; "gone" = the reverse. 8-connected components
of new and gone, with size, box, median Y and median B/G, R/G; a 1/16 map of new (white) and gone (grey) pixels;
the 256 px tiles holding most new pixels. Control: a copy of off with a planted 2 x 30 px rim (B = 1.6 G at Y 0.6)
beside a bright stripe edge, and 20 planted 3 x 3 lavender specks, must be found exactly as new; off against
itself must give 0 new and 0 gone.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
from rv import pq_to_rel, M2020_TO_709  # noqa: E402
from atlas import rel_to_pq  # noqa: E402


def light(a, y0, y1):
    return pq_to_rel(np.asarray(a[y0:y1])) @ M2020_TO_709.T


def cool_mask(a, lum):
    H = a.shape[0]
    m = np.zeros(a.shape[:2], bool)
    yv = np.zeros(a.shape[:2], np.float32)
    bg = np.zeros(a.shape[:2], np.float32)
    rg = np.zeros(a.shape[:2], np.float32)
    for y0 in range(0, H, 512):
        L = light(a, y0, min(y0 + 512, H))
        Y = L @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        g = np.maximum(L[..., 1], 1e-6)
        m[y0:y0 + L.shape[0]] = (Y >= lum) & (L[..., 2] >= 1.2 * g)
        yv[y0:y0 + L.shape[0]] = Y
        bg[y0:y0 + L.shape[0]] = L[..., 2] / g
        rg[y0:y0 + L.shape[0]] = L[..., 0] / g
    return m, yv, bg, rg


def compare(off, wht, prefix, lum):
    mo, yo, bgo, rgo = cool_mask(off, lum)
    mw, yw, bgw, rgw = cool_mask(wht, lum)
    near_o = ndi.binary_dilation(mo, iterations=2)
    near_w = ndi.binary_dilation(mw, iterations=2)
    new = mw & ~near_o
    gone = mo & ~near_w
    out = open(prefix + '.txt', 'w')
    out.write('# lum %.3f; cool px off %d white %d; new %d gone %d\n' % (lum, mo.sum(), mw.sum(), new.sum(), gone.sum()))
    for name, m, yv, bg, rg in (('new', new, yw, bgw, rgw), ('gone', gone, yo, bgo, rgo)):
        lab, n = ndi.label(m, np.ones((3, 3), bool))
        rows = []
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            sub = lab[sl] == i
            rows.append((int(sub.sum()), sl[1].start, sl[0].start, sl[1].stop - sl[1].start, sl[0].stop - sl[0].start,
                         float(np.median(yv[sl][sub])), float(np.median(bg[sl][sub])), float(np.median(rg[sl][sub]))))
        rows.sort(key=lambda r: -r[0])
        sizes = np.array([r[0] for r in rows]) if rows else np.zeros(0)
        out.write('# %s: %d px, %d components; of 9 px or more %d, of 25 or more %d, of 60 or more %d\n' % (
            name, m.sum(), n, (sizes >= 9).sum(), (sizes >= 25).sum(), (sizes >= 60).sum()))
        out.write('# %s components: size x y w h medianY medianB/G medianR/G\n' % name)
        for r in rows[:40]:
            out.write('%s\t%d\t%d\t%d\t%d\t%d\t%.2f\t%.2f\t%.2f\n' % ((name,) + r))
    H, W = new.shape
    tiles = []
    for ty in range(0, H, 256):
        for tx in range(0, W, 256):
            c = int(new[ty:ty + 256, tx:tx + 256].sum())
            if c:
                tiles.append((c, tx, ty, int(gone[ty:ty + 256, tx:tx + 256].sum())))
    tiles.sort(key=lambda t: -t[0])
    out.write('# tiles (256 px) by new px: new x y gone\n')
    for t in tiles[:30]:
        out.write('T\t%d\t%d\t%d\t%d\n' % t)
    out.close()
    f = 16 if H > 3000 else 4
    from PIL import Image
    h, w = H // f * f, W // f * f
    sm = np.zeros((h // f, w // f), np.uint8)
    sm[gone[:h, :w].reshape(h // f, f, w // f, f).any(axis=(1, 3))] = 110
    sm[new[:h, :w].reshape(h // f, f, w // f, f).any(axis=(1, 3))] = 255
    Image.fromarray(sm).save(prefix + '-map.png')
    print(open(prefix + '.txt').read().split('# new components')[0])
    return new, gone


def control(offn, prefix):
    off = np.load(offn, mmap_mode='r')
    new, gone = compare(off, off, prefix + '-self', 0.25)
    assert new.sum() == 0 and gone.sum() == 0, 'self comparison not empty'
    # plant beside the brightest stripe region: find a row band with a bright-to-dark edge
    y0, x0 = 4700, 5200
    sub = light(off, y0, y0 + 200)[:, x0:x0 + 400]
    Y = sub @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    planted = np.array(off[y0:y0 + 200, x0:x0 + 400]).copy()
    full = np.load(offn, mmap_mode='r')
    mo, _, _, _ = cool_mask(full[y0 - 50:y0 + 250], 0.25)
    # rim: 2 x 30 px at a place with no cool pixel nearby
    cands = [(yy, xx) for yy in range(20, 160, 7) for xx in range(20, 380, 7)
             if not mo[50 + yy - 4:50 + yy + 34, xx - 4:xx + 6].any()]
    yy, xx = cands[0]
    want = np.zeros((200, 400), bool)

    def paint(y, x, hgt, wid, rgb709):
        rgb2020 = np.linalg.solve(M2020_TO_709, np.array(rgb709, np.float32))
        planted[y:y + hgt, x:x + wid] = np.round(rel_to_pq(np.broadcast_to(rgb2020, (hgt, wid, 3)))).astype(np.uint16)
        want[y:y + hgt, x:x + wid] = True
    paint(yy, xx, 30, 2, [0.5, 0.45, 0.72])
    k = 0
    for yy2, xx2 in cands[1:]:
        if k >= 20:
            break
        if want[max(0, yy2 - 6):yy2 + 9, max(0, xx2 - 6):xx2 + 9].any():
            continue
        paint(yy2, xx2, 3, 3, [0.62, 0.40, 0.64])
        k += 1
    pl = np.lib.format.open_memmap(prefix + '-planted.npy', mode='w+', dtype=np.uint16, shape=full.shape)
    for a0 in range(0, full.shape[0], 1024):
        pl[a0:a0 + 1024] = full[a0:a0 + 1024]
    pl[y0:y0 + 200, x0:x0 + 400] = planted
    pl.flush()
    new, gone = compare(full, pl, prefix + '-planted', 0.25)
    found = new[y0:y0 + 200, x0:x0 + 400]
    print('control: planted %d px (1 rim, %d specks); found new %d, of them planted %d; gone %d' % (
        want.sum(), k, new.sum(), (found & want).sum(), gone.sum()))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        lum = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
        compare(np.load(sys.argv[2], mmap_mode='r'), np.load(sys.argv[3], mmap_mode='r'), sys.argv[4], lum)
    else:
        control(sys.argv[2], sys.argv[3])
