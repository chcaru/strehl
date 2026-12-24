"""Coloured pixels at glint edges, as an eye would meet them.   python fringe.py <subject> <gain|dev> [arms ...|--plant]

Each picture is put on a display scale: the developed picture as it is (`dev`), or the master times <gain>, clipped, sRGB coded.
A pixel is a coloured speck when its red less green or its blue less green stands over STEP of full scale from the median of the
5 px square round it: a smooth colour has none, a sharp edge between two plain colours has few, a fringe one pixel wide is all specks.
Counted where the arms differ at all (the glint mask and its reach), in clusters of 3 pixels or more that touch. NEW: a cluster with
no default cluster within 4 px. The control `--plant` lays 200 one-pixel yellow and blue fringes on the default's own glint edges."""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

G = pathlib.Path('G:/strehl-work/qf-glintring')
STEP = .2


def shown(f, how, rows=slice(None)):
    a = tifffile.memmap(f, mode='r')[rows]
    out = np.empty(a.shape[:2] + (3,), np.float32)
    for y in range(0, len(a), 256):      # by strips, to keep the memory low
        b = np.array(a[y:y + 256, :, :3])
        if how == 'dev':
            out[y:y + 256] = b.astype(np.float32) / (65535 if b.dtype == np.uint16 else 1)
        else:
            v = np.clip(np.nan_to_num(b.astype(np.float32)) * float(how), 0, 1)
            out[y:y + 256] = np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)
    return out


def specks(v):
    m = np.zeros(v.shape[:2], bool)
    for c in (0, 2):
        d = v[..., c] - v[..., 1]
        m |= np.abs(d - nd.median_filter(d, 5)) > STEP
    lab, n = nd.label(m, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    size[0] = 0
    keep = size >= 3
    m = keep[lab]
    lab, n = nd.label(m, np.ones((3, 3)))
    at = np.array(nd.center_of_mass(m, lab, range(1, n + 1))).reshape(-1, 2) if n else np.zeros((0, 2))
    return m, at, np.bincount(lab.ravel())[1:]


def main(name, how, *arms):
    s = json.load(open(G / 'scan' / (name + '.json')))
    path = lambda a: G / 'dev' / ('%s-%s.tif' % (name, a)) if how == 'dev' else s['arms'][a]      # noqa: E731
    base = shown(path('default'), how)
    if '--plant' in arms:
        rng = np.random.default_rng(5)
        g = base[..., 1]
        ys, xs = np.nonzero((g[8:-8, 8:-8] > .45) & (g[8:-8, 9:-7] < .3))
        k = rng.choice(len(ys), min(200, len(ys)), replace=False)
        v = base.copy()
        at = []
        for y, x in zip(ys[k] + 8, xs[k] + 8):
            v[y - 1:y + 2, x] = [.8, .8, .3]
            v[y - 1:y + 2, x + 1] = [.3, .4, .9]
            at.append((y, x))
        _, c, _ = specks(v)
        d = np.sqrt(((np.array(at)[:, None] - c[None]) ** 2).sum(-1)).min(1)
        print(name, how, 'planted', len(at), 'found', int((d < 4).sum()))
        return
    m0, c0, n0 = specks(base)
    del base
    dil = nd.binary_dilation(m0, iterations=4)
    rows = {}
    where, found = np.zeros(m0.shape, bool), {}
    for a in arms:      # one arm in memory at a time
        for y in range(0, len(where), 256):
            r = slice(y, y + 256)
            where[r] |= (shown(path(a), how, r) != shown(path('default'), how, r)).any(-1)
        found[a] = specks(shown(path(a), how))
    print(name, how, 'default', 'clusters', int(where[tuple(np.round(c0).astype(int).T)].sum()), 'pixels', int((m0 & where).sum()), 'over', int(where.sum()))
    for a, (m, c, n) in found.items():
        i = np.round(c).astype(int)
        ok = where[tuple(i.T)]
        new = ok & ~dil[tuple(i.T)]
        back = nd.binary_dilation(m, iterations=4)
        gone = where[tuple(np.round(c0).astype(int).T)] & ~back[tuple(np.round(c0).astype(int).T)]
        o = np.argsort(-n * new)[:12]
        rows[a] = dict(clusters=int(ok.sum()), pixels=int((m & where).sum()), new=int(new.sum()), gone=int(gone.sum()), worst=[(int(c[j][1]), int(c[j][0]), int(n[j])) for j in o if new[j]])
        print('  %-6s' % a, rows[a], flush=True)
    json.dump(rows, open(G / 'measure' / ('fringe-%s-%s.json' % (name, 'dev' if how == 'dev' else 'lin')), 'w'))


if __name__ == '__main__':
    main(*sys.argv[1:])
