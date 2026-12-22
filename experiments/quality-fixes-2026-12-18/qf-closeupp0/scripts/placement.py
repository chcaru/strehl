"""qf-closeupp0: what one alignment did, per frame and along the focus range.

    python -I placement.py <report dir> <arm json | capture dir> <out prefix> [bands=N] [edges=<edges.json>]

Reads the engine's in-focus report (infocus-tiles.csv, infocus-tracks.csv, infocus-outcome.json) and the focus of each
frame. All lengths are half-resolution plane px; one plane px is two native px. Gauge: the engine's reference frame
(the middle one) is the identity. Written here:

  range      ln scale against focus: whole change, slope, curvature (cubic fit), largest departure from a line; the
             fixed point of the scaling (regression of tx, ty on g)
  graph      frames, pairs with a kept tile, components, cycle rank (edges - frames + components), pairs by span
  residual   along the range, in N equal bands of the pair's middle focus: median and 90th percentile of the measured
             tile shift less the map's prediction, along each tile's best direction, spans 1, 2, 4 and 8:
               ordinary   the ordinary map (never fitted to these tiles)
               held-out   a re-solve in this file on the even tiles, scored on the odd ones (the engine's own split)
  placement  per frame, rms over a 9 x 9 grid of the plane, in the gauge above: in-focus map against the ordinary map;
             and the re-solve (even tiles) against the re-solve (odd tiles), two disjoint sets of tiles
  weakness   per band: kept tiles, in-focus tiles a plane, pairs, and the formal standard error of a neighbour's scale

The re-solve is this file's own (sparse Gauss-Newton, Huber, the engine's weights and priors, scale free per plane);
it does not call the engine.
"""
import json
import pathlib
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

PW, PH = 4752, 3168
GRID = np.array([(x, y) for x in np.linspace(-PW / 2, PW / 2, 9) for y in np.linspace(-PH / 2, PH / 2, 9)])


def load(report):
    t = np.genfromtxt(report / 'infocus-tiles.csv', delimiter=',', names=True)
    k = np.genfromtxt(report / 'infocus-tracks.csv', delimiter=',', names=True)
    return t, k, json.loads((report / 'infocus-outcome.json').read_text())


def focus_of(path):
    path = pathlib.Path(path)
    if path.is_file():
        m = json.loads((path.parent / path.name.replace('.arm.json', '') / 'manifest.json').read_text()) \
            if (path.parent / path.name.replace('.arm.json', '')).exists() else None
        if m:
            return np.array(m['focus_positions'], float)
        r = json.loads(path.read_text())
        f = sorted({x[2] for x in r['files']}, reverse=r['first_focus'] > r['last_focus'])
        return np.array(f, float)
    return np.array(json.loads((path / 'manifest.json').read_text())['focus_positions'], float)


def place(g, r, tx, ty):
    """Displacement of the grid points of every frame, px: (frames, points, 2)."""
    a = np.empty((len(g), len(GRID), 2))
    a[..., 0] = np.outer(g, GRID[:, 0]) - np.outer(r, GRID[:, 1]) + tx[:, None]
    a[..., 1] = np.outer(r, GRID[:, 0]) + np.outer(g, GRID[:, 1]) + ty[:, None]
    return a


def predict(tr, i, j, px, py):
    g, r, tx, ty = tr
    ai, aj = 1 + g[i] + 1j * r[i], 1 + g[j] + 1j * r[j]
    p = px + 1j * py
    d = aj * (p - (tx[i] + 1j * ty[i])) / ai + tx[j] + 1j * ty[j] - p
    return d.real, d.imag


def whiten(t, kappa):
    """The engine's information matrix of a tile shift (covariance kappa^2 resid A^-1 plus 0.03 px squared), as its root."""
    n = np.maximum(t['resid'], 1e-12) * kappa ** 2
    A = np.stack([t['a11'] / n, t['a12'] / n, t['a12'] / n, t['a22'] / n], -1).reshape(-1, 2, 2)
    w, v = np.linalg.eigh(A)
    w = 1 / (1 / np.maximum(w, 1e-9) + 0.03 ** 2)
    return np.einsum('nij,nj,nkj->nik', v, np.sqrt(w), v)


def solve(t, n, ref, pos, kappa):
    """Free scale and shift per plane, rotation zero. Returns the track and the last normal matrix."""
    i, j = t['i'].astype(int), t['j'].astype(int)
    U = whiten(t, kappa)
    W = np.ones(len(t))
    g, tx, ty = np.zeros(n), np.zeros(n), np.zeros(n)
    col = np.where(np.arange(n) < ref, np.arange(n), np.arange(n) - 1)
    m = n - 1
    s = np.abs(np.diff(pos))
    s = s / np.median(s)
    pr, pc, pv = [], [], []
    for k in range(1, n - 1):
        h0, h1 = s[k - 1], s[k]
        for q, c in ((k - 1, 2 / (h0 * (h0 + h1))), (k, -2 / (h0 * h1)), (k + 1, 2 / (h1 * (h0 + h1)))):
            for b, sig in ((0, 3e-7), (1, 0.03), (2, 0.03)):
                pr.append(3 * (k - 1) + b), pc.append((q, b)), pv.append(c / sig)
    pr, pv = np.array(pr), np.array(pv)
    pq, pb = np.array([c[0] for c in pc]), np.array([c[1] for c in pc])
    live = pq != ref
    PM = sp.csr_matrix((pv[live], (pr[live], pb[live] * m + col[pq[live]])), shape=(3 * (n - 2), 3 * m))
    rows = np.arange(len(t))
    for _ in range(12):
        dx, dy = predict((g, np.zeros(n), tx, ty), i, j, t['px'], t['py'])
        rx, ry = t['dx'] - dx, t['dy'] - dy
        ai, aj = 1 + g[i], 1 + g[j]
        qx, qy = (t['px'] - tx[i]) / ai, (t['py'] - ty[i]) / ai
        blocks = []
        for comp, q in ((0, qx), (1, qy)):
            r_, c_, v_ = [], [], []
            for f, val, b in ((j, q, 0), (i, -aj / ai * q, 0), (j, np.ones(len(t)), 1 + comp), (i, -aj / ai, 1 + comp)):
                ok = f != ref
                r_.append(rows[ok]), c_.append(b * m + col[f[ok]]), v_.append(val[ok])
            blocks.append(sp.csr_matrix((np.concatenate(v_), (np.concatenate(r_), np.concatenate(c_))),
                                        shape=(len(t), 3 * m)))
        sw = np.sqrt(W)
        J = sp.vstack([sp.diags(sw * U[:, a, 0]) @ blocks[0] + sp.diags(sw * U[:, a, 1]) @ blocks[1] for a in (0, 1)])
        e = np.concatenate([sw * (U[:, a, 0] * rx + U[:, a, 1] * ry) for a in (0, 1)])
        cur = np.concatenate([np.delete(v, ref) for v in (g, tx, ty)])
        N = (J.T @ J + PM.T @ PM + 1e-12 * sp.eye(3 * m)).tocsc()
        d = spl.spsolve(N, J.T @ e - PM.T @ (PM @ cur))
        for v, b in ((g, 0), (tx, 1), (ty, 2)):
            v[np.arange(n) != ref] += d[b * m:(b + 1) * m]
        dx, dy = predict((g, np.zeros(n), tx, ty), i, j, t['px'], t['py'])
        nr = np.hypot(U[:, 0, 0] * (t['dx'] - dx) + U[:, 0, 1] * (t['dy'] - dy),
                      U[:, 1, 0] * (t['dx'] - dx) + U[:, 1, 1] * (t['dy'] - dy))
        W = np.where(nr > 2, 2 / np.maximum(nr, 1e-9), 1.0)
        if np.abs(d).max() < 1e-8:
            break
    return (g, np.zeros(n), tx, ty), N, col, m


def residual(t, tr):
    dx, dy = predict(tr, t['i'].astype(int), t['j'].astype(int), t['px'], t['py'])
    th = 0.5 * np.arctan2(2 * t['a12'], t['a11'] - t['a22'])
    return np.abs((t['dx'] - dx) * np.cos(th) + (t['dy'] - dy) * np.sin(th))


def components(n, pairs):
    p = list(range(n))

    def f(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    for a, b in pairs:
        p[f(a)] = f(b)
    return len({f(x) for x in range(n)}), f


def main(report, where, out, *opts):
    o = dict(x.split('=', 1) for x in opts)
    bands = int(o.get('bands', 6))
    report = pathlib.Path(report)
    t, k, oc = load(report)
    pos = focus_of(where)
    n = len(k)
    assert len(pos) == n, (len(pos), n)
    ref = n // 2
    kept = t[t['kept'] == 1]
    L = []

    def say(s=''):
        L.append(s)
        print(s)
    new = (k['g'], k['rot'], k['tx'], k['ty'])
    old = (k['ladder_g'], k['ladder_rot'], k['ladder_tx'], k['ladder_ty'])
    say('%s: %d frames, focus %.0f to %.0f, reference frame %d; chosen: %s map; model %s; kappa %.1f'
        % (report.parent.name, n, pos[0], pos[-1], ref, 'in-focus' if oc['chose_infocus'] else 'ordinary', oc['model'], oc['kappa']))
    say('engine census (held-out for the in-focus map): in-focus %.3f, ordinary %.3f plane px; planes on the prior alone: %s'
        % (oc['census_infocus']['score'], oc['census_ladder']['score'], oc['prior_only_planes']))
    x = (pos - pos[ref]) / 1000.0
    say('\nRANGE (x in 1000 lens units from the reference)')
    for name, tr in (('in-focus', new), ('ordinary', old)):
        ln = np.log1p(tr[0])
        c1, c3 = np.polyfit(x, ln, 1), np.polyfit(x, ln, 3)
        dep = np.abs(ln - np.polyval(c1, x)).max()
        cx = np.polyfit(tr[0], tr[2], 1), np.polyfit(tr[0], tr[3], 1)
        say('  %-8s scale %.5f to %.5f (%.2f %% end to end); slope %.3e a unit; cubic %s; largest departure from a line '
            '%.2e (%.2f px at the corner); fixed point (%.0f, %.0f) plane px from the centre; rotation %.1e to %.1e'
            % (name, 1 + tr[0][0], 1 + tr[0][-1], 100 * abs(np.exp(ln[-1] - ln[0]) - 1), c1[0] / 1000,
               ' '.join('%.3e' % c for c in c3[:3]), dep, dep * 2856, -cx[0][0], -cx[1][0], tr[1].min(), tr[1].max()))
    pairs = sorted({(int(a), int(b)) for a, b in zip(kept['i'], kept['j'])})
    nc, _ = components(n, pairs)
    spans = {}
    for a, b in pairs:
        spans[b - a] = spans.get(b - a, 0) + 1
    say('\nGRAPH of the in-focus solve: %d pairs hold a kept tile; components %d; cycle rank %d; pairs by span %s; tiles kept %d of %d'
        % (len(pairs), nc, len(pairs) - n + nc, spans, len(kept), len(t)))
    if 'edges' in o:
        e = json.loads(pathlib.Path(o['edges']).read_text())
        key = next(q for q in ('edges', 'component_edges') if q in e)
        ep = sorted({(int(q['i']), int(q['j'])) for q in e[key]})
        nc2, _ = components(n, ep)
        sp2 = {}
        for a, b in ep:
            sp2[b - a] = sp2.get(b - a, 0) + 1
        say('GRAPH of the ordinary ladder: %d edges; components %d; cycle rank %d; by span %s; held-out %s'
            % (len(ep), nc2, len(ep) - n + nc2, sp2, '%.3f plane px (the engine\'s corner error)' % e['heldout_median_px'] if e.get('heldout_median_px') is not None else 'not measured by the engine (too few test edges)'))
    odd = kept['tx'] % 2 != kept['ty'] % 2
    kap = oc['kappa']
    te, N, col, m = solve(kept[~odd], n, ref, pos, kap)
    to, *_ = solve(kept[odd], n, ref, pos, kap)
    mid = 0.5 * (pos[kept['i'].astype(int)] + pos[kept['j'].astype(int)])
    span = (kept['j'] - kept['i']).astype(int)
    short = np.isin(span, (1, 2, 4, 8))
    lo, hi = min(pos), max(pos)
    edge = np.linspace(lo, hi, bands + 1)
    r_old, r_ho = residual(kept, old), residual(kept, te)
    dn = place(*new) - place(*old)
    ds = place(*te) - place(*to)
    rn, rs = np.sqrt((dn ** 2).sum(-1).mean(-1)), np.sqrt((ds ** 2).sum(-1).mean(-1))
    # neighbour-to-neighbour: how the DIFFERENCE between two maps changes from one plane to the next (what blurs)
    rn1 = np.sqrt((np.diff(dn, axis=0) ** 2).sum(-1).mean(-1))
    rs1 = np.sqrt((np.diff(ds, axis=0) ** 2).sum(-1).mean(-1))
    say('\nALONG THE RANGE (plane px; medians / 90th percentiles over odd tiles at spans 1, 2, 4, 8)')
    say('  focus band         tiles  ordinary map     held-out re-solve | per-frame rms: in-focus vs ordinary, even vs odd tiles | step to step: the same two')
    for b in range(bands):
        q = short & odd & (mid >= edge[b]) & (mid <= edge[b + 1])
        f = (pos >= edge[b]) & (pos <= edge[b + 1])
        f1 = f[1:] & f[:-1]
        if q.sum() < 5:
            say('  %.0f-%.0f: %d tiles, too few' % (edge[b], edge[b + 1], q.sum()))
            continue
        say('  %.0f-%.0f %6d   %.3f / %.3f    %.3f / %.3f   |  %.2f (max %.2f)   %.2f (max %.2f)   |  %.3f   %.3f'
            % (edge[b], edge[b + 1], q.sum(), np.median(r_old[q]), np.percentile(r_old[q], 90), np.median(r_ho[q]),
               np.percentile(r_ho[q], 90), np.sqrt((rn[f] ** 2).mean()), rn[f].max(), np.sqrt((rs[f] ** 2).mean()),
               rs[f].max(), np.sqrt((rn1[f1] ** 2).mean()), np.sqrt((rs1[f1] ** 2).mean())))
    q = short & odd
    say('  all             %6d   %.3f / %.3f    %.3f / %.3f' % (q.sum(), np.median(r_old[q]), np.percentile(r_old[q], 90),
                                                              np.median(r_ho[q]), np.percentile(r_ho[q], 90)))
    lu = spl.splu(N)
    say('\nWEAKNESS: kept tiles touching a frame, and the formal error of the shift of a corner between neighbours')
    per = np.bincount(np.r_[kept['i'].astype(int), kept['j'].astype(int)], minlength=n)
    se = np.full(n - 1, np.nan)
    for a in range(n - 1):
        v = np.zeros(3 * m)
        for f_, sg in ((a, -1), (a + 1, 1)):
            if f_ != ref:
                v[col[f_]] += sg * 2376          # half the plane's width as the lever
                v[m + col[f_]] += sg
        se[a] = np.sqrt(v @ lu.solve(v))
    for b in range(bands):
        f = (pos >= edge[b]) & (pos <= edge[b + 1])
        say('  %.0f-%.0f: tiles a frame median %d, least %d (at focus %.0f); neighbour error at the side median %.3f, worst %.3f px'
            % (edge[b], edge[b + 1], np.median(per[f]), per[f].min(), pos[np.nonzero(f)[0][per[f].argmin()]],
               np.median(se[f[1:]]), se[f[1:]].max()))
    pathlib.Path(out + '.txt').write_text('\n'.join(L) + '\n', encoding='utf-8', newline='\n')
    np.savetxt(out + '-frames.csv', np.c_[np.arange(n), pos, *new, *old, rn, rs, per], delimiter=',', comments='',
               fmt=['%d', '%.0f'] + ['%.8e'] * 8 + ['%.4f', '%.4f', '%d'],
               header='frame,focus,g,rot,tx,ty,ord_g,ord_rot,ord_tx,ord_ty,infocus_vs_ordinary_px,even_vs_odd_px,tiles')


if __name__ == '__main__':
    main(*sys.argv[1:])
