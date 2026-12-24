"""The glints' light, size and ring in every arm, against each glint's own sharpest single plane (planescan.py).

    python measure.py <subject> [arm ...]             the arms of scan/<subject>.json that are there, or those named
    python measure.py <subject> --plant               the failing inputs: light planted round the glints, and squares

The plane's camera colours are brought to the master's by one 3 x 3 matrix a subject, fitted on the means of the crops
further than 20 px from the glint between the plane and the default (a mean moves little with a small defocus). Glints are kept whose plane is not at an end of the stack
and whose light in the plane is over the surround.
light   sums within 4, 8, 12 px of the light's own centre, less the surround, over the plane's; medians. Null: two planes on.
ring    by distance from the grown core (the layer's own, from the dump: 1 to 6 px outside it, inside the crop): the picture's
        green less the surround, as a share of the plane's mean light in the core, less the same share of the plane. Median
        over glints of each glint's mean; 0 is right, over 0 is a glow. And the share of glints whose ring stands nearer to the
        plane's than the default's does.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')
R = 30
YY, XX = np.mgrid[-R:R + 1, -R:R + 1]
AWAY = np.hypot(YY, XX)
SUR = (AWAY > 14) & (AWAY < 19)


def crops(path, x, y):
    m = tifffile.memmap(path)
    return np.stack([np.nan_to_num(m[j - R:j + R + 1, i - R:i + R + 1, :3]) for i, j in zip(x, y)]).astype(np.float32)


def matrix(a, b):
    """b = a M by least squares, five rounds with the worst fifth put aside."""
    w = np.ones(len(a), bool)
    for _ in range(5):
        M = np.linalg.lstsq(a[w] / b[w].mean(1, keepdims=True), b[w] / b[w].mean(1, keepdims=True), rcond=None)[0]
        e = np.abs((a @ M - b) / b.mean(1, keepdims=True)).max(1)
        w = e < np.quantile(e, .8)
    # noise in `a` pulls a least-squares fit down: one factor a colour puts the median ratio at 1
    M = M * np.median(b[w] / (a[w] @ M), 0)
    r = (a @ M) / b
    return M, np.percentile(r, [25, 50, 75], 0).astype(float).round(3).tolist()


def light(c):
    s = np.median(c[:, SUR], 1)
    v = c - s[:, None, None]
    g = np.maximum(v[..., 1], 0) * (AWAY < 7)
    t = g.sum((1, 2)) + 1e-9
    cy, cx = (g * YY).sum((1, 2)) / t, (g * XX).sum((1, 2)) / t
    r = np.hypot(YY - cy[:, None, None], XX - cx[:, None, None])
    pk = v[:, R - 5:R + 6, R - 5:R + 6, 1].max((1, 2))
    area = ((v[..., 1] > pk[:, None, None] / 2) & (r < 10)).sum((1, 2))
    return np.stack([(v * (r < q)[..., None]).sum((1, 2)) for q in (4, 8, 12)], 1), 2 * np.sqrt(area / np.pi), v


def main(name, *arms):
    s = json.load(open(G / 'scan' / (name + '.json')))
    z = np.load(G / 'scan' / (name + '.npz'))
    plant = arms == ('--plant',)
    d = json.load(open(s['dump'] + '.json'))
    core = np.fromfile(s['dump'] + '-core.f32', np.float32).reshape(d['h'], d['w'])
    grown = np.kron(nd.maximum_filter(core, 3) > 0, np.ones((2, 2), bool))
    x, y, plane = z['x'], z['y'], z['plane']
    k = (plane > 0) & (plane < int(z['last']) - 2)
    x, y, peak, plane, one, far = x[k], y[k], z['peak'][k], plane[k], z['crop'][k], z['after'][k]
    base = crops(s['arms']['default'], x, y)
    sp, sb = (c[:, AWAY > 20].mean(1) for c in (one, base))
    fit = (sb.min(1) > .002) & (sp.min(1) > 5)
    M, left = matrix(sp[fit], sb[fit])
    one, far = one @ M.astype(np.float32), far @ M.astype(np.float32)
    dist = np.stack([nd.distance_transform_edt(~grown[j - R:j + R + 1, i - R:i + R + 1]) for i, j in zip(x, y)])
    # the glint's own core only: another core in the crop, and what lies nearer to it, is not this glint's ring
    own = np.zeros_like(dist, bool)
    for i in range(len(x)):
        g = dist[i] == 0
        lab, n = nd.label(g, np.ones((3, 3)))
        q = lab[R - 2:R + 3, R - 2:R + 3].max()
        if q:
            own[i] = nd.distance_transform_edt(lab != q) <= dist[i] + 1e-6
    L1, S1, V1 = light(one)
    ok = (L1[:, 1, 1] > 0) & own.any((1, 2)) & (L1[:, 0, 1] > 0)
    corelight = np.array([v[..., 1][(dd == 0) & o].mean() if ((dd == 0) & o).any() else np.nan for v, dd, o in zip(V1, dist, own)])
    ok &= corelight > 0

    def ring(v):
        return np.stack([np.where((n := ((dist > q - .5) & (dist <= q + .5) & own)).sum((1, 2)) > 0,
                                  (v[..., 1] * n).sum((1, 2)) / np.maximum(n.sum((1, 2)), 1), np.nan) / corelight for q in range(1, 7)], 1)
    R1 = ring(V1)
    cl = {'all': ok, 'clip in the base': ok & (peak > 1.07), 'do not': ok & (peak <= 1.07)}
    res = dict(subject=name, sites=int(len(x)), used=int(ok.sum()), counts=z['counts'].tolist(), matrix=M.round(9).tolist(), fit_ratio_25_50_75=left, arms={})
    if plant:
        glow = base.copy()
        glow[..., 1] += (np.exp(-dist / 3) * .04 * corelight[:, None, None]).astype(np.float32) * (dist > 0)
        todo = {'default': base, 'light planted round it, 4 % of the core at the edge, falling over 3 px': glow}
    else:
        todo = {a: s['arms'][a] for a in (arms or s['arms']) if pathlib.Path(s['arms'][a]).exists()}
        todo['null: two planes on'] = far
    D, far_off = None, {}
    for a, p in todo.items():
        c = p if isinstance(p, np.ndarray) else base if a == 'default' else crops(p, x, y)
        L, S, V = light(c)
        q, r = L / np.where(L1 <= 0, np.nan, L1), ring(V) - R1
        D = r if a == 'default' else D
        far_off[a.split(':')[0]] = np.nanmean(np.abs(r), 1)
        out = {}
        for n, w in cl.items():
            if w.sum() < 20:
                continue
            m = lambda v: np.nanmedian(v[w], 0).astype(float).round(3).tolist()      # noqa: E731
            se = 1.25 * np.nanstd(np.clip(q[w, 1, 1], 0, 3)) / np.sqrt(w.sum())
            out[n] = {'glints': int(w.sum()), 'light 4 8 12 px, green': m(q[:, :, 1]), 'standard error at 8 px': round(float(se), 3), 'light 8 px, red blue': m(q[:, 1][:, [0, 2]]),
                      'width over the plane\'s': m(S / S1), 'ring 1..6 px less the plane\'s, share of the core': np.nanmedian(r[w], 0).astype(float).round(4).tolist()}
            if D is not None and a != 'default':
                e = np.nanmean(np.abs(r[w]), 1), np.nanmean(np.abs(D[w]), 1)
                out[n]['ring nearer the plane\'s than the default, share'] = round(float((e[0] < e[1]).mean()), 3)
                out[n]['ring distance from the plane\'s, over the default\'s'] = round(float(np.nanmedian(e[0]) / np.nanmedian(e[1])), 3)
        res['arms'][a] = out
    (G / 'measure').mkdir(exist_ok=True)
    json.dump(res, open(G / 'measure' / (name + ('-plant' if plant else '') + '.json'), 'w'), indent=1)
    if not plant:      # each glint's mean ring distance from its plane, an arm a column: for finding the worst places
        np.savez(G / 'measure' / (name + '-ring.npz'), x=x, y=y, plane=plane, ok=ok, clip=peak > 1.07, **far_off)
    print(name, 'sites', len(x), 'used', int(ok.sum()), 'colour fit left', left)
    for a, o in res['arms'].items():
        for n, v in o.items():
            print('%-10s %-16s %5d light %s +-%s RB %s width %s ring %s nearer %s dist %s' % (a[:10], n, v['glints'], v['light 4 8 12 px, green'], v['standard error at 8 px'], v['light 8 px, red blue'],
                  v["width over the plane's"], v["ring 1..6 px less the plane's, share of the core"], v.get("ring nearer the plane's than the default, share"), v.get("ring distance from the plane's, over the default's")))


if __name__ == '__main__':
    main(*sys.argv[1:])
