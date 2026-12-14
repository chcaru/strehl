"""Review of lane expose-long, night 5: the reviewer's own-power noise and capture-level detail (measure.py's
estimators) on the beetle's renders, read in place from the lane's kept masters (float32 TIFF) and this review's.

  python n5_measure.py geom <tag> ...
  python n5_measure.py select            classes on the settled 1 s pair (A2-nr, A3-nr), before any ratio
  python n5_measure.py extract <tag> ...
  python n5_measure.py noise             own power of each arm's renders over the 1 s arm's, flat tiles
  python n5_measure.py detail <kind>     capture-level detail against the 1 s pair (A2<kind>, A3<kind>)
  python n5_measure.py pair <X> <Y>      capture-level detail of X over Y, each against (A2-nr, A3-nr)

Tags: the lane's renders (C:/strehl-scratch/impl/expose-long/n5/out/<tag>/master.tiff) and this review's
(C:/strehl-scratch/impl/review-expose/out/<tag>/master.tiff). Reference grid: A2-nr. Every master is float32, so the
only rounding is the tile's float16 copy; its power is taken off (measure.quant_power, one rounding).
Bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 cycles/px (B3 reaches past the beetle's derived green cutoff, 0.38 to
0.40; its top is noise there).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import measure as M

LANE = pathlib.Path('C:/strehl-scratch/impl/expose-long/n5/out')
MINE = pathlib.Path('C:/strehl-scratch/impl/review-expose/out')
M.TIL = pathlib.Path('C:/strehl-scratch/impl/review-expose/tiles-n5')
M.REF = 'A2-nr'
M.RES = pathlib.Path(__file__).resolve().parent.parent / 'results' / 'night5'


class _All:
    def __contains__(self, _):
        return True


M.FROM_F32 = _All()
_cache = {}


def load(tag):
    if tag not in _cache:
        _cache.clear()
        for root in (MINE, LANE):
            p = root / tag / 'master.tiff'
            if p.exists():
                _cache[tag] = tifffile.memmap(str(p))[..., :3] if False else tifffile.imread(str(p))[..., :3]
                break
        else:
            raise FileNotFoundError(tag)
    return _cache[tag]


def load_two(tag):
    """measure.geom loads the reference and the tag alternately; keep both."""
    return load(tag)


_ref = {}


def load_any(tag):
    if tag == M.REF:
        if 'ref' not in _ref:
            for root in (MINE, LANE):
                p = root / tag / 'master.tiff'
                if p.exists():
                    _ref['ref'] = tifffile.imread(str(p))[..., :3]
                    break
        return _ref['ref']
    return load(tag)


M.load = load_any


def select(a_tag='A2-nr', b_tag='A3-nr'):
    a, b = load_any(a_tag), load_any(b_tag)
    ga, gb = M.geom(a_tag), M.geom(b_tag)
    h, w = a.shape[:2]
    rows = []
    for y, x in M.grid(h, w):
        t5, t6 = M.cut(a, ga, y, x), M.cut(b, gb, y, x)
        if t5 is None or t6 is None:
            continue
        F5, F6 = M.spec(t5), M.spec(t6)
        s, _, _ = M.phase_cross_correlation(F5[1], F6[1], space='fourier', upsample_factor=20, normalization=None)
        if np.hypot(*s) <= 1:
            F6 = F6 * np.exp(-2j * np.pi * (M.FY * s[0] + M.FX * s[1]))[None]
        N = M.bandsum(0.5 * np.abs(F5 - F6) ** 2)
        C = M.bandsum((F5 * np.conj(F6)).real)
        lv = 0.5 * (t5.mean((0, 1)) + t6.mean((0, 1)))
        rows.append(dict(y=y, x=x, level=lv.tolist(), N={k: v.tolist() for k, v in N.items()},
                         C={k: v.tolist() for k, v in C.items()}))
    lvl = np.array([r['level'][1] for r in rows])
    top = np.percentile(lvl, 99)
    out = []
    for r in rows:
        cn = {k: r['C'][k][1] / max(r['N'][k][1], 1e-30) for k in ('B1', 'B2', 'B3')}
        r['subject'] = bool(r['level'][1] > 0.05 * top)
        r['flat'] = bool(r['subject'] and cn['B2'] < 0.05 and cn['B3'] < 0.05)
        r['textured'] = bool(r['subject'] and cn['B2'] > 10)
        r['cn'] = cn
        # 'low': the shared signal at most the noise in B2 and B3 (the three-cornered estimate is stable there)
        r['low'] = bool(r['subject'] and cn['B2'] < 1 and cn['B3'] < 1)
        if r['subject']:
            out.append(r)
    fl = np.array([r['level'][1] for r in out if r['flat']])
    med = float(np.median(fl)) if len(fl) else 0.0
    for r in out:
        r['dark'] = bool(r['flat'] and r['level'][1] <= med)
    lowl = np.array([r['level'][1] for r in out if r['low']])
    lmed = float(np.median(lowl)) if len(lowl) else 0.0
    for r in out:
        r['low_dark'] = bool(r['low'] and r['level'][1] <= lmed)
    meta = dict(chosen_on=[a_tag, b_tag], ref=M.REF, tiles_total=len(rows), top_green=float(top),
                low=int(sum(r['low'] for r in out)), low_dark=int(sum(r['low_dark'] for r in out)),
                subject=int(sum(r['subject'] for r in rows)), flat=int(sum(r['flat'] for r in out)),
                dark=int(sum(r['dark'] for r in out)), textured=int(sum(r['textured'] for r in out)),
                flat_median_green=med)
    M.TIL.mkdir(parents=True, exist_ok=True)
    (M.TIL / 'select.json').write_text(json.dumps(dict(meta=meta, tiles=out)))
    print(json.dumps(meta, indent=1))


def classes():
    tl = json.loads((M.TIL / 'select.json').read_text())['tiles']
    return tl, {k: np.array([r[k] for r in tl]) for k in ('flat', 'dark', 'textured', 'low', 'low_dark', 'subject')}


def own(tag):
    a = M.tiles(tag)
    return M.own_power(a, tag, M.geom(tag)['scale'])


def ratio(num, den, m):
    out = {}
    for k in ('B1', 'B2', 'B3'):
        out[k] = dict(sum=M.stat(num[k][m].sum(1) / den[k][m].sum(1)),
                      **{c: M.stat(num[k][m, i] / den[k][m, i]) for i, c in enumerate('RGB')})
    return out


def show(name, d):
    print('  %-40s %s' % (name, '  '.join('%s %s' % (k, M.fmt(d[k]['sum'])) for k in ('B1', 'B2', 'B3'))))
    print('  %-40s %s' % ('', '  '.join('%s R %.3f G %.3f B %.3f' % (k, d[k]['R'][0], d[k]['G'][0], d[k]['B'][0])
                                       for k in ('B1', 'B2', 'B3'))))


def noise():
    tl, cls = classes()
    res = {}
    O = {}
    for t in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'A1-nr', 'A2-nr', 'A3-nr', 'B1-nr', 'B2-nr', 'B3-nr', 'n5-B2c'):
        if (M.TIL / ('%s.npy' % t)).exists():
            O[t] = own(t)

    def mean(ts):
        return {k: sum(O[t][k] for t in ts) / len(ts) for k in M.MASK}

    print('classes', {k: int(v.sum()) for k, v in cls.items()})
    print('CONTROL, flat-ROI null within the 1 s arm (must read 1): A3-nr over A2-nr; A1-nr over A2-nr')
    for cl in ('flat', 'dark'):
        for X in ('A3-nr', 'A1-nr', 'B3-nr', 'B1-nr'):
            Y = 'A2-nr' if X.startswith('A') else 'B2-nr'
            if X in O and Y in O:
                d = ratio(O[X], O[Y], cls[cl])
                res['null %s/%s %s' % (X, Y, cl)] = d
                show('null %s over %s, %s' % (X, Y, cl), d)
    print('NOISE, own power, 3.2 s over 1 s (settled repeats: A2, A3 against B2, B3; all: 3 + 3)')
    for kind in ('-nr', ''):
        for lab, a, b in (('settled', ('A2', 'A3'), ('B2', 'B3')), ('all', ('A1', 'A2', 'A3'), ('B1', 'B2', 'B3'))):
            A = [t + kind for t in a]
            B = [t + kind for t in b]
            if all(t in O for t in A + B):
                for cl in ('flat', 'dark'):
                    d = ratio(mean(B), mean(A), cls[cl])
                    res['B over A %s %s %s' % (kind or 'installed', lab, cl)] = d
                    show('B over A%s, %s, %s' % (kind or ' installed', lab, cl), d)
    if 'n5-B2c' in O:
        for cl in ('flat', 'dark'):
            d = ratio(O['n5-B2c'], mean(['A2', 'A3']), cls[cl])
            res['B2 at A cutoff over A installed %s' % cl] = d
            show('B2 at A2 cutoff over (A2, A3) installed, %s' % cl, d)
    M.RES.mkdir(parents=True, exist_ok=True)
    (M.RES / 'noise.json').write_text(json.dumps(res, indent=1) + '\n')


def hat():
    import os
    """Each capture's own noise power without a repeat difference: n_X = O_X - C(X, P) C(X, Q) / C(P, Q), with P, Q
    two other captures (C(X,P) C(X,Q) / C(P,Q) is X's own signal power whatever the three transfers). For an A
    capture P, Q are the other two A captures (the null); for a B capture, A2 and A3. Low-signal tiles ('low').
    Ratios: each B capture over the mean of the A captures' own noise, per band, at matched tone."""
    tl, cls = classes()
    res = {}
    for kind in ('-nr', ''):
        T = {t: np.asarray(M.tiles(t + kind), np.float64) for t in ('A1', 'A2', 'A3', 'B1', 'B2', 'B3')
             if (M.TIL / ('%s%s.npy' % (t, kind))).exists()}
        if kind == '' and (M.TIL / 'n5-B2c.npy').exists():
            T['B2c'] = np.asarray(M.tiles('n5-B2c'), np.float64)
        if len(T) < 6:
            continue
        # off the ground: level over FLOOR of the reference's 99th-percentile tile level (the lane's 0.08)
        import os
        floor = float(os.environ.get('N5_FLOOR', '0'))
        top = json.loads((M.TIL / 'select.json').read_text())['meta']['top_green']
        lvl = np.array([r['level'][1] for r in tl])
        sel = np.where(cls['low'] & (lvl > floor * top))[0]
        print('hat: %d low-signal tiles at level over %.2f of the top' % (len(sel), floor), flush=True)
        O, CC = {}, {}
        for t in T:
            O[t] = M.own_power(T[t][sel], t + kind, M.geom(t + kind if t != 'B2c' else 'n5-B2c')['scale'])

        def C(x, y):
            if (x, y) not in CC:
                CC[(x, y)] = M.cross(T[x][sel], T[y][sel])
            return CC[(x, y)]

        partners = {'A1': ('A2', 'A3'), 'A2': ('A1', 'A3'), 'A3': ('A1', 'A2')}
        n = {}
        for t in T:
            p, q = partners.get(t, ('A2', 'A3'))
            n[t] = {k: O[t][k] - C(t, p)[k] * C(t, q)[k] / C(p, q)[k] for k in M.MASK}
        lowd = lvl[sel] <= np.median(lvl[sel])
        for cl, m in (('low', np.ones(len(sel), bool)), ('low_dark', lowd)):
            Abar = {k: (n['A1'][k] + n['A2'][k] + n['A3'][k]) / 3 for k in M.MASK}
            Aset = {k: (n['A2'][k] + n['A3'][k]) / 2 for k in M.MASK}
            for X in T:
                d = ratio(n[X], Abar, m)
                res['%s%s over mean A%s, %s' % (X, kind, kind, cl)] = d
                show('%s%s own noise over the A mean, %s' % (X, kind or ' installed', cl), d)
            for lab, Bs in (('B settled (B2,B3) over A settled (A2,A3)', ('B2', 'B3')),
                            ('B all over A all', ('B1', 'B2', 'B3'))):
                Bm = {k: sum(n[b][k] for b in Bs) / len(Bs) for k in M.MASK}
                d = ratio(Bm, Aset if 'settled' in lab else Abar, m)
                res['%s%s, %s' % (lab, kind, cl)] = d
                show('%s%s, %s' % (lab, kind or ' installed', cl), d)
    M.RES.mkdir(parents=True, exist_ok=True)
    (M.RES / ('hat%s.json' % os.environ.get('N5_FLOOR', ''))).write_text(json.dumps(res, indent=1) + '\n')


def detail(kind, tags):
    tl, cls = classes()
    idx = np.where(cls['textured'])[0]
    A = np.asarray(M.tiles('A2' + kind)[idx], np.float64)
    B = np.asarray(M.tiles('A3' + kind)[idx], np.float64)
    C0 = M.cross(A, B)
    res = {}
    for X in tags:
        Xt = np.asarray(M.tiles(X)[idx], np.float64)
        Ca, Cb = M.cross(A, Xt), M.cross(B, Xt)
        d = {}
        for k in ('B1', 'B2', 'B3'):
            g = 0.5 * (Ca[k] + Cb[k]) / C0[k]
            d[k] = {c: M.stat(np.sqrt(np.clip(g[:, i], 0, None))) for i, c in enumerate('RGB')}
            d[k]['sum'] = M.stat(np.sqrt(np.clip(0.5 * (Ca[k].sum(1) + Cb[k].sum(1)) / C0[k].sum(1), 0, None)))
        res[X] = d
        show('%s against (A2%s, A3%s)' % (X, kind, kind), d)
    M.RES.mkdir(parents=True, exist_ok=True)
    (M.RES / ('detail%s.json' % (kind or '-installed'))).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'geom':
        for t in sys.argv[2:]:
            M.geom(t)
    elif cmd == 'select':
        select()
    elif cmd == 'extract':
        M.extract(sys.argv[2:])
    elif cmd == 'noise':
        noise()
    elif cmd == 'hat':
        hat()
    elif cmd == 'detail':
        detail('' if sys.argv[2] == 'installed' else sys.argv[2], sys.argv[3:])
    else:
        raise SystemExit(__doc__)
