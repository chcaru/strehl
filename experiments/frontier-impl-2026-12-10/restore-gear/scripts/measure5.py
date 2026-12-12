"""Lane restore-gear, round 2, item 5: B5, B6 (1 s) and B7, B2 (3.2 s) under windows-first with the eight-tile check
bypassed and the cutoff and blend transfer pinned from other stacks of the gear; and with deliberately wrong pins.

  python measure5.py replicate <out.json> <arm> ...   B5 and B6 as an arm pair, over today (lane pair's instrument)
  python measure5.py pair <out.json>                   the 3.2 s stacks against the 1 s arm (capture level)
  python measure5.py same <out.json> <ref tag> <tag> ...  two renders of one capture: ratio per ring and class
  python measure5.py ground <out.json> <ref tag> <tag> ...  the ground's level, spread and row banding
  python measure5.py halo <out.json> <restored> <unrestored> ...  glints: peak, ring and dark halo (reviewer's halo.py)
  python measure5.py outline <out.json> <restored> <unrestored> ...  the subject's outline: undershoot outside it

Renders: C:/strehl-scratch/impl/restore-gear/out/<tag>/master.tiff. Tags: r2-b5-A today, r2-b5-C round 5 (windows-first,
member-1 plan, unrestored), r5-b5-D the gear's pins, r5-b5-cl / -ch the cutoff 15 % low / high, r5-b5-bh / -bd the blend
transfer halved / doubled, r5-b5-Anr today with the restoration off.

The replicate is gate-windows round 5's measure (`gate-windows/scripts/replicate.py`): the same tile choice, on the same
four masters (today and round 5, B5 and B6, byte-identical to round 5's), so its tiles are round 5's; it imports lane
pair's `masters.py` unchanged. Controls run first: the noise and blur plants on today's pair, the flat (smooth) tiles,
and round 5 over today, which must reproduce round 5's figures.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, binary_erosion, maximum_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'pair' / 'scripts'))
import masters as M  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/restore-gear')
M.SCR = SCR
M.OUT = SCR / 'out'
M.TIL = SCR / 'tiles5'
SEL = ('r2-b5-A', 'r2-b6-A', 'r2-b5-C', 'r2-b6-C')


def select():
    """gate-windows replicate.select, unchanged in substance: tiles on the first tag's grid; subject = level over
    GROUND_FRAC of the 99th percentile; lit texture = top tenth of the cross power of the first tag with the fourth in
    0.15-0.35 cycles/px over level squared; smooth = the lowest third."""
    p = M.TIL / 'tiles.json'
    if p.exists():
        return json.loads(p.read_text())
    ref = SEL[0]
    ref_img = M.load(ref)
    h, w = ref_img.shape[:2]
    pts = M.grid(h, w)
    imgs = {t: (M.geometry(t, ref), M.load(t)) for t in SEL}
    ring = (M.FR >= 0.15) & (M.FR < 0.35)
    rows = []
    for y, x in pts:
        cs = []
        for t in (SEL[0], SEL[3]):
            g, img = imgs[t]
            c = M.cut(img, g, y, x)
            if c is None:
                break
            cs.append((c / np.array(g['scale'], np.float32)).mean(2))
        if len(cs) < 2:
            continue
        lvl = float(np.mean([c.mean() for c in cs]))
        Fa = np.fft.fft2((cs[0] - cs[0].mean()) * M.HANN)
        Fb = np.fft.fft2((cs[1] - cs[1].mean()) * M.HANN)
        rows.append(dict(y=y, x=x, level=lvl,
                         texture=float((Fa[ring] * np.conj(Fb[ring])).real.sum() / max(lvl, 1e-9) ** 2)))
    lv = np.array([r['level'] for r in rows])
    top = np.percentile(lv, 99)
    subj = [r for r in rows if r['level'] > M.GROUND_FRAC * top]
    st = np.array([r['texture'] for r in subj])
    sl = np.array([r['level'] for r in subj])
    t33, t90 = np.percentile(st, [33.3, 90.0])
    l33 = np.percentile(sl, 33.3)
    for r in subj:
        r['smooth'] = bool(r['texture'] <= t33)
        r['lit_texture'] = bool(r['texture'] >= t90)
        r['dark'] = bool(r['level'] <= l33)
    sel = dict(meta=dict(ref=ref, chosen_on=list(SEL), subject=len(subj),
                         lit_texture=int(sum(r['lit_texture'] for r in subj)),
                         smooth=int(sum(r['smooth'] for r in subj)), dark=int(sum(r['dark'] for r in subj))),
               tiles=subj)
    M.TIL.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(sel))
    return sel


def classes(sel):
    t = sel['tiles']
    cls = {k: np.array([x[k] for x in t]) for k in ('smooth', 'lit_texture', 'dark')}
    cls['subject'] = np.ones(len(t), bool)
    return cls


def replicate(out, arms):
    sel = select()
    cls = classes(sel)
    tags = list(SEL) + ['r5-%s-%s' % (s, a) for a in arms for s in ('b5', 'b6')]
    M.extract(tags)
    res = dict(meta=sel['meta'], rings=M.RINGS)
    print('tiles', sel['meta'])
    # Controls first: lane pair's plants on today's pair.
    import shutil
    shutil.copyfile(M.TIL / (SEL[1] + '.npy'), M.TIL / 'B6.npy')
    shutil.copyfile(M.TIL / (SEL[0] + '.npy'), M.TIL / 'B5.npy')
    M.plants(res, cls)
    print('round 5 over today (must read round 5: detail 0.925 / 0.835 / 0.827, noise 0.502 / 0.390 / 0.276):')
    M.arm_compare('round5_over_today', SEL[:2], SEL[2:], cls, res)
    for a in arms:
        print('%s over today:' % a)
        M.arm_compare('%s_over_today' % a, SEL[:2], ('r5-b5-%s' % a, 'r5-b6-%s' % a), cls, res)
        print('%s over round 5:' % a)
        M.arm_compare('%s_over_round5' % a, SEL[2:], ('r5-b5-%s' % a, 'r5-b6-%s' % a), cls, res, quiet=False)
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


def pair(out):
    """The 3.2 s stacks against the 1 s arm, capture level (lane pair's `capture_level`): each 3.2 s render X against
    a reference pair of 1 s renders of the same arm: amplitude transfer on lit texture, own noise over the pair's."""
    sel = select()
    cls = classes(sel)
    res = {}
    groups = [('unrestored both (round 5)', ('r2-b5-C', 'r2-b6-C'), ['r5-b7-C', 'r5-b2-C']),
              ('gear pins both', ('r5-b5-D', 'r5-b6-D'), ['r5-b7-D', 'r5-b2-D']),
              ('3.2 s gear pins against 1 s today', ('r2-b5-A', 'r2-b6-A'), ['r5-b7-D', 'r5-b2-D']),
              ('3.2 s as shipped against 1 s today', ('r2-b5-A', 'r2-b6-A'), ['r5-b7-A', 'r5-b2-A'])]
    for name, ref, tags in groups:
        M.extract(list(ref) + tags)
        print('==', name, ref, tags)
        r = {}
        M.capture_level(r, cls, tags, ref=ref)
        res[name] = r
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


def master(tag, ch=None):
    m = tifffile.imread(str(M.OUT / tag / 'master.tiff'), maxworkers=4)
    m = m[..., :3].astype(np.float32)
    return m if ch is None else np.ascontiguousarray(m[..., ch])


T = 256
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)


def same(out, ref, tags):
    """Two renders of one capture share pixels: per 256 px tile of the frame, ring power of each render (R+G+B),
    sqrt(P_tag / P_ref). Classes from the reference: subject = level over GROUND_FRAC of the 99th percentile tile
    level; textured = top tenth of high-band (0.15-0.35) power over level squared; smooth = lowest third; dark =
    lowest third of level. Median over tiles, 95 % bootstrap."""
    a = master(ref)
    h, w = a.shape[:2]
    pts = [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]

    def powers(img):
        P = np.zeros((len(pts), len(RINGS)))
        lv = np.zeros(len(pts))
        for i, (y, x) in enumerate(pts):
            t = img[y:y + T, x:x + T]
            lv[i] = t.mean()
            for c in range(3):
                f = np.abs(np.fft.fft2((t[..., c] - t[..., c].mean()) * HANN)) ** 2
                for k, mk in enumerate(MASKS):
                    P[i, k] += f[mk].sum()
        return P, lv

    P0, lv = powers(a)
    del a
    top = np.percentile(lv, 99)
    subj = lv > M.GROUND_FRAC * top
    tex = P0[:, 1:3].sum(1) / np.maximum(lv, 1e-9) ** 2
    t33, t90 = np.percentile(tex[subj], [33.3, 90])
    l33 = np.percentile(lv[subj], 33.3)
    cls = {'textured': subj & (tex >= t90), 'smooth': subj & (tex <= t33), 'dark': subj & (lv <= l33),
           'ground': lv <= M.GROUND_FRAC * top}
    res = {'ref': ref, 'n': {k: int(v.sum()) for k, v in cls.items()}}
    for tag in tags:
        P, _ = powers(master(tag))
        r = np.sqrt(P / np.maximum(P0, 1e-30))
        d = {}
        for cname, m in cls.items():
            d[cname] = [M.stat(r[m, k]) for k in range(len(RINGS))]
        res[tag] = d
        print('== %s over %s' % (tag, ref))
        for cname, v in d.items():
            print('  %-9s n %4d  %s' % (cname, cls[cname].sum(), '  '.join(M.fmt(s) for s in v)))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


def ground(out, ref, tags):
    """The ground: pixels whose reference luma is under GROUND_FRAC of the subject's 99th percentile, eroded by 16 px
    (away from the outline). Per render: mean, standard deviation and the 99.9th percentile of luma there, and row
    banding (the standard deviation of row means over the ground, rows with at least 500 ground pixels)."""
    a = master(ref).mean(2)
    top = np.percentile(a[::4, ::4], 99)
    g = binary_erosion(a < M.GROUND_FRAC * top, iterations=16)
    res = {'ref': ref, 'ground_px': int(g.sum()), 'top': float(top)}
    for tag in [ref] + list(tags):
        L = master(tag).mean(2)
        v = L[g]
        rows = [L[i][g[i]].mean() for i in range(L.shape[0]) if g[i].sum() >= 500]
        res[tag] = dict(mean=float(v.mean()), sd=float(v.std()), p999=float(np.percentile(v, 99.9)),
                        row_banding=float(np.std(rows)), below_zero=float((v < 0).mean()))
        print('%-12s ground mean %.4g sd %.4g p99.9 %.4g row banding %.4g below zero %.4f' % (
            tag, *[res[tag][k] for k in ('mean', 'sd', 'p999', 'row_banding', 'below_zero')]))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


yy, xx = np.mgrid[-12:13, -12:13]
RR = np.hypot(yy, xx)
BG = (RR >= 8) & (RR <= 12)
RING = (RR >= 2) & (RR <= 4)
NEAR = (RR >= 2) & (RR <= 5)


def glints(g):
    sm = uniform_filter(g, 3)
    subj = g[g > np.percentile(g, 50)]
    lvl = 0.25 * np.percentile(subj, 99.9)
    mx = maximum_filter(sm, 25)
    cand = np.argwhere((sm == mx) & (sm > lvl))
    h, w = g.shape
    cand = cand[(cand[:, 0] > 64) & (cand[:, 0] < h - 64) & (cand[:, 1] > 64) & (cand[:, 1] < w - 64)]
    keep = []
    for y, x in cand:
        win = g[y - 7:y + 8, x - 7:x + 8]
        if sm[y, x] >= 4 * np.median(win):
            keep.append((float(sm[y, x]), y, x))
    keep.sort(reverse=True)
    return [(y, x) for _, y, x in keep[:4000]]


def halo_measure(g, pts):
    out = []
    for y, x in pts:
        win = g[y - 12:y + 13, x - 12:x + 13]
        bg = float(np.median(win[BG]))
        out.append((float(win[12, 12] - bg), float(win[RING].mean() - bg), float(win[NEAR].min() - bg)))
    return np.array(out)


def halo(out, pairs):
    """The reviewer of restore-bright's halo.py (glints found on the unrestored render's green; peak, 2-4 px ring
    and darkest 2-5 px sample against the 8-12 px annulus), on restored-over-unrestored pairs of one capture."""
    res = {}
    for i in range(0, len(pairs), 2):
        tr, tu = pairs[i], pairs[i + 1]
        gu = master(tu, 1)
        pts = glints(gu)
        mu = halo_measure(gu, pts)
        del gu
        mr = halo_measure(master(tr, 1), pts)
        ok = mu[:, 0] > 0
        mu, mr = mu[ok], mr[ok]
        d = dict(n=int(len(mu)), peak=float(np.median(mr[:, 0] / mu[:, 0])),
                 ring_u=float(np.median(mu[:, 1] / mu[:, 0])), ring_r=float(np.median(mr[:, 1] / mu[:, 0])),
                 min_u=float(np.median(mu[:, 2] / mu[:, 0])), min_r=float(np.median(mr[:, 2] / mu[:, 0])),
                 dark_u=float(np.mean(mu[:, 2] < -0.05 * mu[:, 0])), dark_r=float(np.mean(mr[:, 2] < -0.05 * mu[:, 0])))
        res['%s/%s' % (tr, tu)] = d
        print('%s over %s: %d glints, peak x%.3f, ring/peak %.3f -> %.3f, min/peak %.3f -> %.3f, dark halo share '
              '%.3f -> %.3f' % (tr, tu, d['n'], d['peak'], d['ring_u'], d['ring_r'], d['min_u'], d['min_r'],
                                d['dark_u'], d['dark_r']))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


def outline(out, pairs):
    """The subject's outline: subject = the unrestored render's luma over GROUND_FRAC of its 99th percentile, holes
    under 8 px closed; the band 1-6 px outside it. Per pixel of the band: (restored - unrestored) over the local
    subject level (the unrestored luma's 15 px mean inside the subject). Reported: the median, the 1st percentile
    (undershoot) and the share under -0.05; the same 1-6 px inside (overshoot: the 99th percentile)."""
    res = {}
    for i in range(0, len(pairs), 2):
        tr, tu = pairs[i], pairs[i + 1]
        U = master(tu).mean(2)
        top = np.percentile(U[::4, ::4], 99)
        s = U > M.GROUND_FRAC * top
        s = binary_erosion(binary_dilation(s, iterations=4), iterations=4)
        band_out = binary_dilation(s, iterations=6) & ~binary_dilation(s, iterations=1)
        band_in = s & ~binary_erosion(s, iterations=6) & binary_erosion(s, iterations=1)
        num = uniform_filter(np.where(s, U, 0).astype(np.float32), 15)
        den = uniform_filter(s.astype(np.float32), 15)
        lvl = num / np.maximum(den, 1e-6)
        R = master(tr).mean(2)
        d = (R - U) / np.maximum(lvl, 1e-6)
        o, n = d[band_out], d[band_in]
        r = dict(band_out=int(band_out.sum()), median_out=float(np.median(o)), p1_out=float(np.percentile(o, 1)),
                 under_005=float((o < -0.05).mean()), median_in=float(np.median(n)),
                 p99_in=float(np.percentile(n, 99)), over_005_in=float((n > 0.05).mean()))
        res['%s/%s' % (tr, tu)] = r
        print('%s over %s: outside median %.4f p1 %.4f share < -0.05 %.4f; inside median %.4f p99 %.4f share > 0.05 '
              '%.4f' % (tr, tu, r['median_out'], r['p1_out'], r['under_005'], r['median_in'], r['p99_in'],
                        r['over_005_in']))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    mode, outp = sys.argv[1], sys.argv[2]
    if mode == 'replicate':
        replicate(outp, sys.argv[3:])
    elif mode == 'pair':
        pair(outp)
    elif mode == 'same':
        same(outp, sys.argv[3], sys.argv[4:])
    elif mode == 'ground':
        ground(outp, sys.argv[3], sys.argv[4:])
    elif mode == 'halo':
        halo(outp, sys.argv[3:])
    elif mode == 'outline':
        outline(outp, sys.argv[3:])
