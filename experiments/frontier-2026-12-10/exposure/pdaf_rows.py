"""Blue rows that are not plain measurements: an independent check of the reviewer's finding (review.md, claim 4).

    python pdaf_rows.py rows <flat tag> [<flat tag> ...]     per sensor row, from disjoint pairs of each exposure
    python pdaf_rows.py sites <series tag> [max pairs]       per site inside the special rows (many frames)

Claim under test: in one blue row in three (one sensor row in six) the blue sites carry less noise than
photon statistics give them and share noise with the greens next to them, so their values were computed
from neighbours before the RAW was written.

Method. Frames of a lit, fully defocused field (focus 23055) at one exposure are taken in disjoint
consecutive pairs (A, B). Per CFA plane (R, G1, G2, B; half resolution): D = A - k B with k the ratio of
plane means, minus D's 33 x 33 box mean; e = D / sqrt(1 + k^2) is one frame's temporal residual and
m = (A + k B) / 2 the level. Sites within 6 sigma of a line fitted to e^2 against m are kept (hot and
swinging sites are P2's business); a border of 40 plane samples is left out. Fixed pattern cancels in D.

`rows`: per plane row and per block of columns (16 blocks), the sums of e^2 and of m, and per row the
products of e with the residuals of the sites around it (the green beside it, the green above and below
it, the same colour two sites along the row and two rows away, the other colour on the diagonal).
A row's statistic is its variance over level divided by the running median of its 19 neighbours ("rel").
Rows are classed blind, with no period assumed: special = rel under 0.80. Reported:
  - rel folded by row modulo 6 for each plane (the reviewer's fold; red and both greens are the controls
    that must show nothing), the largest spectrum lines, and the count of rows under 0.93;
  - the special rows: count, share, which third of the blue rows they sit in, the gaps between them, the
    spread of rel among them and among the other rows of the same third;
  - the same classing per block of columns, against the whole-row classing (does the layout change
    across the frame), and the special-over-ordinary variance per block;
  - with two exposures: the photon-transfer slope (difference of variances over difference of levels)
    by class, which needs no read-noise figure;
  - correlation coefficients with the neighbours by class, with placebos (a green two rows further, a
    green three sites along);
  - whether the special rows are the same rows in every tag and exposure.
`sites`: per site sums over many pairs; inside the special rows the histogram of each site's variance
(a mixture of plain and filled sites would be two-humped), the fold by column modulo Q for Q = 2..96
against its expected scatter (a column period would show sparse special sites), and the correlations
with each neighbour.

Sums are cached in C:/strehl-scratch/frontier/rig/pdaf-cache (scratch; delete after use).
Decoder: rawpy through rig/measure.py, as every other script of the round. Reads the capture copies in
C:/strehl-scratch/frontier/caps read only; restores one RAW at a time into rig/raw and removes it.
"""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage

import ptc

M = ptc.M
OUT = ptc.OUT
CACHE = pathlib.Path('C:/strehl-scratch/frontier/rig/pdaf-cache')
BORDER = 40
PLANES = ('R', 'G1', 'G2', 'B')
NB = 16  # column blocks


def frame(folder, name):
    d = M.load(folder, name)
    pat, col = d['pattern'], d['colours']
    assert [col[pat[y, x]] for y in (0, 1) for x in (0, 1)] == ['R', 'G', 'G', 'B'], (pat, col)
    P = ptc.planes_of(d['cfa'])
    C = ptc.planes_of(d['clip'])
    return {c: np.ascontiguousarray(P[c], dtype=np.float32) for c in PLANES}, {c: np.ascontiguousarray(C[c]) for c in PLANES}


def resid(A, CA, B, CB):
    """Per plane: residual e (one frame's temporal noise, DN), level m, keep mask (float32)."""
    E, L, K = {}, {}, {}
    for c in PLANES:
        k = float(A[c].mean() / B[c].mean())
        d = A[c] - k * B[c]
        d -= ndimage.uniform_filter(d, 33, mode='nearest')
        e = d / np.float32(np.sqrt(1 + k * k))
        m = 0.5 * (A[c] + k * B[c])
        # line of e^2 against m over 24 level bins, then the 6 sigma guard
        lo, hi = np.percentile(m[::7, ::7], [1, 99])
        edges = np.linspace(lo, hi, 25)
        idx = np.clip(np.digitize(m[::3, ::3].ravel(), edges) - 1, 0, 23)
        v = (e[::3, ::3] ** 2).ravel()
        n = np.bincount(idx, minlength=24).astype(np.float64)
        sv = np.bincount(idx, weights=np.minimum(v, np.percentile(v, 99.9)), minlength=24)
        sm = np.bincount(idx, weights=m[::3, ::3].ravel(), minlength=24)
        ok = n > 500
        a, b = np.polyfit(sm[ok] / n[ok], sv[ok] / n[ok], 1)
        sig2 = np.maximum(a * m + b, 1.0)
        keep = (e * e < 36.0 * sig2) & ~CA[c] & ~CB[c]
        keep[:BORDER] = False
        keep[-BORDER:] = False
        keep[:, :BORDER] = False
        keep[:, -BORDER:] = False
        E[c], L[c], K[c] = e, m, keep.astype(np.float32)
    return E, L, K


def sh(x, dy, dx):
    """x sampled at (r + dy, c + dx); wrapped rows and columns fall in the border that every mask drops."""
    return np.roll(x, (-dy, -dx), (0, 1))


# name -> (plane of the site, plane of the neighbour, dy, dx) in plane rows and columns
# sensor layout: row 2r: R[r,c] G1[r,c];  row 2r+1: G2[r,c] B[r,c]
NEIGH = {
    'B.G2 beside (left)': ('B', 'G2', 0, 0), 'B.G2 beside (right)': ('B', 'G2', 0, 1),
    'B.G1 above': ('B', 'G1', 0, 0), 'B.G1 below': ('B', 'G1', 1, 0),
    'B.B two sites along the row': ('B', 'B', 0, 1), 'B.B four sites along the row': ('B', 'B', 0, 2),
    'B.B two rows down': ('B', 'B', 1, 0), 'B.B two rows up': ('B', 'B', -1, 0), 'B.B four rows down': ('B', 'B', 2, 0),
    'B.R diagonal': ('B', 'R', 0, 0),
    'B.G1 two rows further (placebo)': ('B', 'G1', 2, 0), 'B.G2 three sites along (placebo)': ('B', 'G2', 0, 2),
    'R.G1 beside (right)': ('R', 'G1', 0, 0), 'R.G1 beside (left)': ('R', 'G1', 0, -1),
    'R.G2 below': ('R', 'G2', 0, 0), 'R.G2 above': ('R', 'G2', -1, 0),
    'R.R two sites along the row': ('R', 'R', 0, 1), 'R.R two rows down': ('R', 'R', 1, 0),
    'G1.G2 diagonal': ('G1', 'G2', 0, 0), 'G1.G1 two sites along the row': ('G1', 'G1', 0, 1),
    'G2.G2 two sites along the row': ('G2', 'G2', 0, 1),
}


def blocks(x):
    w = x.shape[1] - 2 * BORDER
    w -= w % NB
    return x[:, BORDER:BORDER + w].reshape(x.shape[0], NB, -1).sum(2, dtype=np.float64)


def row_sums(E, L, K):
    S = {}
    for c in PLANES:
        k = K[c]
        S[c + '.n'], S[c + '.v'], S[c + '.m'] = blocks(k), blocks(E[c] ** 2 * k), blocks(L[c] * k)
    for name, (a, b, dy, dx) in NEIGH.items():
        kb = K[a] * sh(K[b], dy, dx)
        eb = sh(E[b], dy, dx)
        S[name + '.n'] = kb.sum(1, dtype=np.float64)
        S[name + '.xy'] = (E[a] * eb * kb).sum(1, dtype=np.float64)
        S[name + '.xx'] = (E[a] ** 2 * kb).sum(1, dtype=np.float64)
        S[name + '.yy'] = (eb ** 2 * kb).sum(1, dtype=np.float64)
    return S


def add(T, S):
    if T is None:
        return S
    return {k: T[k] + S[k] for k in S}


def pairs_of(tag):
    row = ptc.by_tag(tag)
    fr = M.frames_of(row['folder'])
    by = {}
    for f in fr:
        by.setdefault(f[4], []).append(f[1])
    out = {}
    for code, names in by.items():
        t = (code >> 16) / (code & 0xFFFF) if code else 0.0
        out[t] = [(names[i], names[i + 1]) for i in range(0, len(names) - 1, 2)]
    return row, out


def load_pair(folder, pair):
    with ThreadPoolExecutor(2) as ex:
        (A, CA), (B, CB) = ex.map(lambda n: frame(folder, n), pair)
    return resid(A, CA, B, CB)


def running_rel(q):
    return q / ndimage.median_filter(q, 19, mode='nearest')


def rel_of(v, m):
    with np.errstate(invalid='ignore', divide='ignore'):
        q = np.where(m > 0, v / np.maximum(m, 1e-6), 1.0)
    q[~np.isfinite(q)] = 1.0
    return running_rel(np.where(q > 0, q, 1.0))


def classes(x, period, lo, hi):
    r = np.arange(len(x))
    return [float(np.mean(x[lo:hi][(r[lo:hi] % period) == k])) for k in range(period)]


def spectrum_lines(x, lo, hi, count=4):
    y = x[lo:hi] - x[lo:hi].mean()
    P = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    P[0] = 0
    f = np.fft.rfftfreq(len(y))
    z = P / np.median(P[1:])
    top = np.argsort(z)[::-1][:count]
    return [(round(float(1 / f[i]), 3), round(float(z[i]), 1)) for i in top]


def sums_for(tag, t, pl, folder):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / ('rows-%s-%.2f.npz' % (tag, t))
    if f.exists():
        z = np.load(f)
        return {k: z[k] for k in z.files}
    T = None
    for pair in pl:
        E, L, K = load_pair(folder, pair)
        T = add(T, row_sums(E, L, K))
        print('%s %.2f s pair %s done' % (tag, t, pair[0][-12:]), flush=True)
    np.savez(f, **T)
    return T


def rows(tags):
    res = {}
    sets = {}
    for tag in tags:
        row, pairs = pairs_of(tag)
        per_t = {t: sums_for(tag, t, pl, row['folder']) for t, pl in sorted(pairs.items())}
        res[tag] = report_rows(tag, row, per_t, sets)
    # are the special rows the same rows everywhere
    keys = list(sets)
    same = {}
    for k in keys[1:]:
        a, b = sets[keys[0]], sets[k]
        same['%s against %s' % (k, keys[0])] = {'rows in one set only': int(np.sum(a ^ b)), 'rows in both': int(np.sum(a & b))}
        print('special rows of %s against %s: %d in both, %d in one only' % (k, keys[0], np.sum(a & b), np.sum(a ^ b)))
    res['the special rows are the same rows'] = same
    if keys:
        low = np.where(sets[keys[0]])[0]
        res['special plane rows of ' + keys[0] + ' (sensor row = 2 r + 1)'] = low.tolist()
    (OUT / 'pdaf-rows.json').write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


def corr(T, name, sel):
    return float(T[name + '.xy'][sel].sum() / np.sqrt(T[name + '.xx'][sel].sum() * T[name + '.yy'][sel].sum()))


def report_rows(tag, row, per_t, sets):
    out = {'iso': row.get('iso'), 'exposures': {}}
    cls = {}
    for t, T in per_t.items():
        o = {}
        n_rows = T['B.n'].shape[0]
        lo, hi = BORDER + 10, n_rows - BORDER - 10
        r = np.arange(n_rows)
        inside = (r >= lo) & (r < hi)
        print('\n== %s ISO %s, %.2f s' % (tag, row.get('iso'), t))
        rel = {}
        for c in PLANES:
            n = np.maximum(T[c + '.n'].sum(1), 1)
            v, m = T[c + '.v'].sum(1) / n, T[c + '.m'].sum(1) / n
            rel[c] = rel_of(v, m)
            c6 = classes(rel[c], 6, lo, hi)
            o[c] = {'mean level DN': round(float(m[lo:hi].mean()), 1), 'rel by row modulo 6': [round(x, 4) for x in c6],
                    'rows with rel under 0.93': int((rel[c][lo:hi] < 0.93).sum()), 'lowest rel': round(float(rel[c][lo:hi].min()), 4),
                    'spectrum lines (period in plane rows, power over median)': spectrum_lines(rel[c], lo, hi)}
            print('%-2s level %7.1f DN  rel by row mod 6: %s   rows under 0.93: %4d of %d   lowest rel %.3f   lines %s' % (
                c, o[c]['mean level DN'], ' '.join('%.3f' % x for x in c6), o[c]['rows with rel under 0.93'], hi - lo, o[c]['lowest rel'],
                o[c]['spectrum lines (period in plane rows, power over median)'][:2]))
        # blind classing of the blue rows
        relb = rel['B']
        third = int(np.argmin(classes(relb, 3, lo, hi)))
        sp = (relb < 0.80) & inside
        lattice = (r % 3 == third) & inside
        same = lattice & ~sp
        other = ~lattice & inside
        low = np.where(sp)[0]
        gaps = np.diff(low)
        gh = {int(k): int(v) for k, v in zip(*np.unique(gaps, return_counts=True))}
        o['special blue rows'] = {
            'count': int(sp.sum()), 'of blue rows': int(inside.sum()), 'share of blue rows': round(float(sp.sum() / inside.sum()), 4),
            'third they sit in (plane row modulo 3)': third, 'sensor row modulo 6': (2 * third + 1) % 6,
            'special rows outside that third': int((sp & ~lattice).sum()), 'share of that third': round(float(sp.sum() / lattice.sum()), 4),
            'by plane row modulo 6': np.bincount(low % 6, minlength=6).tolist(),
            'gaps between special rows, plane rows: count': gh,
            'rel of special rows, percentiles 5 50 95': np.percentile(relb[sp], [5, 50, 95]).round(4).tolist() if sp.any() else None,
            'rel of the other rows of that third, percentiles 5 50 95': np.percentile(relb[same], [5, 50, 95]).round(4).tolist(),
            'rel of all other rows, percentiles 5 50 95': np.percentile(relb[other], [5, 50, 95]).round(4).tolist(),
            'rows with rel between 0.80 and 0.93': int(((relb >= 0.80) & (relb < 0.93) & inside).sum()),
            'first and last special row': [int(low[0]), int(low[-1])] if len(low) else None}
        s = o['special blue rows']
        print('   special blue rows (rel under 0.80): %d of %d = %.4f of blue rows; all in plane row mod 3 = %d (sensor row mod 6 = %d): %d outside; %.3f of that third; mod 6 counts %s' % (
            s['count'], s['of blue rows'], s['share of blue rows'], third, s['sensor row modulo 6'], s['special rows outside that third'], s['share of that third'], s['by plane row modulo 6']))
        print('   gaps between special rows (plane rows: count) %s; rows between 0.80 and 0.93: %d' % (gh, s['rows with rel between 0.80 and 0.93']))
        print('   rel percentiles 5/50/95: special %s   same third not special %s   other %s' % (
            s['rel of special rows, percentiles 5 50 95'], s['rel of the other rows of that third, percentiles 5 50 95'], s['rel of all other rows, percentiles 5 50 95']))
        # per block of columns: is the layout the same across the frame
        vb, mb, nb_ = T['B.v'], T['B.m'], T['B.n']
        blk = []
        for j in range(NB):
            rj = rel_of(vb[:, j] / np.maximum(nb_[:, j], 1), mb[:, j] / np.maximum(nb_[:, j], 1))
            spj = (rj < 0.80) & inside
            ratio = (vb[sp, j].sum() / mb[sp, j].sum()) / (vb[other, j].sum() / mb[other, j].sum())
            blk.append({'block': j, 'special over ordinary (whole-row classes)': round(float(ratio), 4),
                        'rows low in this block': int(spj.sum()), 'of them special by the whole row': int((spj & sp).sum()),
                        'special rows not low in this block': int((sp & ~spj).sum()),
                        'median rel of the special rows in this block': round(float(np.median(rj[sp])), 4) if sp.any() else None})
        o['by block of columns (left to right)'] = blk
        print('   by column block, special over ordinary : ' + ' '.join('%.3f' % b['special over ordinary (whole-row classes)'] for b in blk))
        print('   by column block, median rel of special : ' + ' '.join('%.3f' % b['median rel of the special rows in this block'] for b in blk))
        print('   by column block, rows low in the block (and of those special by the whole row): ' + ' '.join('%d(%d)' % (b['rows low in this block'], b['of them special by the whole row']) for b in blk))
        # correlations by class
        above = np.roll(sp, -1) & inside & ~sp      # the blue row just above a special row
        cor = {}
        for name in NEIGH:
            groups = (sp, same, other, above) if name.startswith('B.') else (sp, same, other)
            vals = [corr(T, name, g) for g in groups]
            cor[name] = {'special rows': round(vals[0], 4), 'other rows of the same third': round(vals[1], 4), 'the other two thirds': round(vals[2], 4)}
            if len(vals) == 4:
                cor[name]['the blue row above a special row'] = round(vals[3], 4)
            print('   corr %-34s special %+.4f   same third, not special %+.4f   other %+.4f%s' % (
                name, vals[0], vals[1], vals[2], '   row above a special row %+.4f' % vals[3] if len(vals) == 4 else ''))
        cor['standard error in the special rows'] = round(float(1 / np.sqrt(T['B.G2 beside (left).n'][sp].sum())), 5) if sp.any() else None
        o['correlations'] = cor
        out['exposures']['%.2f' % t] = o
        cls[t] = (sp, same, other)
        sets['%s %.2f s' % (tag, t)] = sp
    # photon-transfer slope from two exposures, by class
    ts = sorted(per_t)
    if len(ts) >= 2:
        t1, t2 = ts[-1], ts[0]
        sp, same, other = cls[t1]

        def slope(c, sel):
            v1 = per_t[t1][c + '.v'][sel].sum() / per_t[t1][c + '.n'][sel].sum()
            v2 = per_t[t2][c + '.v'][sel].sum() / per_t[t2][c + '.n'][sel].sum()
            m1 = per_t[t1][c + '.m'][sel].sum() / per_t[t1][c + '.n'][sel].sum()
            m2 = per_t[t2][c + '.m'][sel].sum() / per_t[t2][c + '.n'][sel].sum()
            return round(float((v1 - v2) / (m1 - m2)), 4)
        sl = {c: {'special rows': slope(c, sp), 'other rows of the same third': slope(c, same), 'the other two thirds': slope(c, other)} for c in PLANES}
        n_rows = per_t[t1]['B.n'].shape[0]
        r = np.arange(n_rows)
        inside = (r >= BORDER + 10) & (r < n_rows - BORDER - 10)
        line6 = [slope('B', (r % 6 == k) & inside) for k in range(6)]
        out['slope DN per electron (%.2f s against %.2f s) by row class; for R, G1 and G2 the class is that of the blue row of the same 2 x 2 cell' % (t1, t2)] = sl
        out['blue slope by row modulo 6 (the reviewer\'s fold)'] = line6
        print('\n%s photon-transfer slope (two exposures, no read-noise figure), special / same third / other:' % tag)
        for c in PLANES:
            print('   %-2s %s' % (c, ' '.join('%.4f' % x for x in sl[c].values())))
        print('%s blue slope by row mod 6 (the reviewer\'s fold): %s' % (tag, line6))
    return out


SITE_NEIGH = {'G2 beside, left': ('G2', 0, 0), 'G2 beside, right': ('G2', 0, 1), 'G1 above': ('G1', 0, 0), 'G1 below': ('G1', 1, 0),
              'B two sites right': ('B', 0, 1), 'B two sites left': ('B', 0, -1), 'B four sites right': ('B', 0, 2),
              'B two rows down': ('B', 1, 0), 'B two rows up': ('B', -1, 0), 'B four rows down': ('B', 2, 0), 'R diagonal': ('R', 0, 0)}


def site_sums(tag, pl, folder):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / ('sites-%s-%d.npz' % (tag, len(pl)))
    if f.exists():
        z = np.load(f)
        return {k: z[k] for k in z.files}
    acc = None
    for i, pair in enumerate(pl):
        E, L, K = load_pair(folder, pair)
        cur = {'n': K['B'].astype(np.float32), 'v': E['B'] ** 2 * K['B'], 'm': L['B'] * K['B']}
        for c in ('R', 'G1', 'G2'):
            cur['v' + c] = E[c] ** 2 * K[c]
            cur['m' + c] = L[c] * K[c]
        for nm, (b, dy, dx) in SITE_NEIGH.items():
            kb = K['B'] * sh(K[b], dy, dx)
            cur['xy' + nm] = E['B'] * sh(E[b], dy, dx) * kb
        acc = cur if acc is None else {k: acc[k] + cur[k] for k in cur}
        print('%s pair %d of %d' % (tag, i + 1, len(pl)), flush=True)
    np.savez(f, **acc)
    return acc


def sites(tag, max_pairs=30):
    row, pairs = pairs_of(tag)
    t = max(pairs, key=lambda k: len(pairs[k]))
    pl = pairs[t][:max_pairs]
    acc = site_sums(tag, pl, row['folder'])
    H, W = acc['n'].shape
    lo, hi = BORDER + 10, H - BORDER - 10
    r = np.arange(H)
    inside = (r >= lo) & (r < hi)
    cs = slice(BORDER, W - BORDER)
    col = np.arange(W)[cs]
    rel = rel_of(acc['v'][:, cs].sum(1), acc['m'][:, cs].sum(1))
    third = int(np.argmin(classes(rel, 3, lo, hi)))
    sp = (rel < 0.80) & inside
    lattice = (r % 3 == third) & inside
    ordinary = ~lattice & inside
    q_ord = acc['v'][ordinary][:, cs].sum() / acc['m'][ordinary][:, cs].sum()
    res = {'tag': tag, 'iso': row.get('iso'), 'exposure_s': t, 'pairs': len(pl), 'special rows': int(sp.sum()), 'blue rows': int(inside.sum()),
           'third (plane row modulo 3)': third, 'special rows outside the third': int((sp & ~lattice).sum()),
           'variance over level of an ordinary blue row, DN': round(float(q_ord), 4)}
    print('\n%s ISO %s %.2f s, %d pairs: %d special rows of %d (%.4f), third %d, %d outside it' % (
        tag, row.get('iso'), t, len(pl), sp.sum(), inside.sum(), sp.sum() / inside.sum(), third, (sp & ~lattice).sum()))
    edges = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5, 2.0, 1e9]
    for label, sel in (('special rows', sp), ('other rows of the same third', lattice & ~sp), ('the other two thirds', ordinary)):
        v, m, n = acc['v'][sel][:, cs], acc['m'][sel][:, cs], acc['n'][sel][:, cs]
        ratio = v.sum() / m.sum()
        ok = n >= len(pl) - 1
        site = (v[ok] / np.maximum(m[ok], 1e-6)) / q_ord          # each site's variance over level, in units of an ordinary row's
        hist = np.histogram(site, bins=edges)[0] / site.size
        o = {'variance over level, over ordinary rows': round(float(ratio / q_ord), 4),
             'per-site: mean, sd, sd over mean': [round(float(site.mean()), 4), round(float(site.std()), 4), round(float(site.std() / site.mean()), 4)],
             'sd over mean expected for one population (chi-square, %d pairs)' % len(pl): round(float(np.sqrt(2.0 / len(pl))), 4),
             'histogram of per-site variance, edges 0 .1 .2 .3 .4 .5 .6 .7 .8 .9 1 1.1 1.2 1.5 2 inf': [round(float(x), 4) for x in hist]}
        vs, ms = v.sum(0), m.sum(0)
        base = vs / ms
        best = []
        for Q in range(2, 97):
            ph = col % Q
            a = np.bincount(ph, weights=vs, minlength=Q) / np.bincount(ph, weights=ms, minlength=Q)
            exp_sd = base.std() / np.sqrt(len(col) / Q)
            best.append((float(a.std() / exp_sd), Q, float(a.min() / a.mean()), float(a.max() / a.mean())))
        o['column fold, spread over expected, at Q = 2, 3, 4, 6, 8, 12, 16, 24'] = {str(Q): round(best[Q - 2][0], 2) for Q in (2, 3, 4, 6, 8, 12, 16, 24)}
        best.sort(reverse=True)
        o['column fold: largest (spread over expected, period, min over mean, max over mean)'] = [tuple(round(x, 3) for x in b) for b in best[:3]]
        o['column fold: spread over expected, median over periods'] = round(float(np.median([b[0] for b in best])), 3)
        # by block of columns
        w = (v.shape[1] // NB) * NB
        o['variance over ordinary by block of columns'] = [round(float(x), 4) for x in
                                                           (v[:, :w].reshape(v.shape[0], NB, -1).sum((0, 2)) / m[:, :w].reshape(v.shape[0], NB, -1).sum((0, 2))) / q_ord]
        cor = {}
        for nm, (b, dy, dx) in SITE_NEIGH.items():
            xy = acc['xy' + nm][sel][:, cs].sum()
            yy = sh(acc['v' + b] if b != 'B' else acc['v'], dy, dx)[sel][:, cs].sum()
            cor[nm] = round(float(xy / np.sqrt(v.sum() * yy)), 4)
        o['correlation with'] = cor
        res[label] = o
        print('%-30s var/level over ordinary %.4f   per-site mean %.3f sd %.3f sd/mean %.3f (one population: %.3f)\n     hist %s\n     column fold at 2,3,4,6,8,12,16,24: %s; top %s (median %.2f)\n     by column block %s\n     corr %s' % (
            label, o['variance over level, over ordinary rows'], site.mean(), site.std(), site.std() / site.mean(), np.sqrt(2.0 / len(pl)),
            ' '.join('%.3f' % x for x in hist), list(o['column fold, spread over expected, at Q = 2, 3, 4, 6, 8, 12, 16, 24'].values()),
            o['column fold: largest (spread over expected, period, min over mean, max over mean)'][:2],
            o['column fold: spread over expected, median over periods'], ' '.join('%.3f' % x for x in o['variance over ordinary by block of columns']), cor))
    for c in ('R', 'G1', 'G2'):
        relc = rel_of(acc['v' + c][:, cs].sum(1), acc['m' + c][:, cs].sum(1))
        res['control ' + c] = {'rel at blue\'s special rows, percentiles 5 50 95': np.percentile(relc[sp], [5, 50, 95]).round(4).tolist(),
                               'rel elsewhere, percentiles 5 50 95': np.percentile(relc[inside & ~sp], [5, 50, 95]).round(4).tolist(),
                               'rows under 0.93': int((relc[lo:hi] < 0.93).sum())}
        print('control %-2s rel at blue\'s special rows %s, elsewhere %s; rows under 0.93: %d' % (
            c, res['control ' + c]['rel at blue\'s special rows, percentiles 5 50 95'], res['control ' + c]['rel elsewhere, percentiles 5 50 95'], res['control ' + c]['rows under 0.93']))
    res['special plane rows (sensor row = 2 r + 1)'] = np.where(sp)[0].tolist()
    (OUT / ('pdaf-sites-%s.json' % tag)).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'rows':
        rows(sys.argv[2:])
    elif len(sys.argv) > 2 and sys.argv[1] == 'sites':
        sites(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 30)
    else:
        raise SystemExit(__doc__)
