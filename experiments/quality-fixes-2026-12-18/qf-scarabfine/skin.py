"""The same measure with every glint left out: python -B skin.py <window> [arm files ...]
A glint: a px over 4 times the local body level, as the restoration's own rule has it (median of 32 px blocks, the largest of 3 x 3 of them), in
today's picture, the median of nothing else; with 10 px round it. A cell counts with 40 % or more of its px left, and the two shots are chosen
anew on those px. First use: one more pass over the planes."""
from common import *


def body(g):
    b = 32; h, wd = (n // b for n in g.shape)
    m = np.median(g[:h * b, :wd * b].reshape(h, b, wd, b).swapaxes(1, 2).reshape(h, wd, -1), -1).astype(np.float32)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    y, x = (((np.arange(n) + .5) / b - .5).astype(np.float32) for n in g.shape)
    return cv2.remap(m, np.tile(x, (len(y), 1)), np.tile(y[:, None], (1, len(x))), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def left_in(name):
    g = np.load(G / 'out' / f'arm-{name}-f-today.npy'); g = np.where(np.isfinite(g), g, 0)
    over = (g > 4 * np.maximum(body(g), 2)).astype(np.uint8)
    keep = cv2.dilate(over, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) == 0
    return keep.astype(np.float32), over


def score(p, a, b, keep, c, share):
    P, A, B = bands(p), bands(a), bands(b); out = {}
    m = lambda v: c.mean(v * keep) / np.maximum(share, 1e-3)
    for n in SIZES:
        out[n] = {'both': m(A[n] * B[n]), 'mine': m(P[n] * (A[n] + B[n])) / 2, 'own': m(P[n] ** 2)}
    return out


if __name__ == '__main__':
    name = sys.argv[1]
    w = window(name); c = Cells(w); bend = J._steady(w); s = shots(name); n = len(w.numbers)
    keep, over = left_in(name); share = c.mean(keep); m = lambda v: c.mean(v * keep) / np.maximum(share, 1e-3)
    f = G / 'out' / f'skin-{name}.npz'
    if not f.exists():
        through, own, prev = np.zeros((n - 1, c.ny, c.nx), np.float32), np.zeros((n, c.ny, c.nx), np.float32), None
        for k in range(n):
            v = J._band(bend(J._green(w, k))); own[k] = m(v * v)
            if prev is not None:
                through[k - 1] = m(v * prev)
            prev = v
        pair = through.argmax(0); i, j = np.indices(pair.shape); best = through.max(0)
        alike = best / np.sqrt(np.maximum(own[pair, i, j] * own[pair + 1, i, j], 1e-9))
        a, b = np.zeros(w.shape, np.float32), np.zeros(w.shape, np.float32)
        for k in np.unique(np.r_[pair.ravel(), pair.ravel() + 1]):
            g = bend(J._green(w, int(k)))[c.on]
            for out, q in ((a, pair), (b, pair + 1)):
                here = c.spread(q == k); part = out[c.on]; part[here] = g[here]; out[c.on] = part
        side = lambda q: np.where((pair + q >= 0) & (pair + q < n - 1), through[np.clip(pair + q, 0, n - 2), i, j], 0) / np.maximum(best, 1e-9)
        np.savez(f, a=a, b=b, pair=pair, best=best, alike=alike, side=np.maximum(side(-10), side(10)))
    d = np.load(f); a, b = d['a'], d['b']
    use = (d['best'] > 9 * J._white() ** 2) & (d['alike'] > J.SAME) & c.inside & (share > .4) & (d['side'] < .25)
    far = np.abs(d['pair'] - s['pair'])
    print(f'## {name}, glints left out: {int(use.sum())} cells; {over[c.on].mean():.2%} of the px are over 4 x the body, {1 - keep[c.on].mean():.1%} left out; '
          f'{int(((d["best"] > 9 * J._white() ** 2) & (d["alike"] > J.SAME) & c.inside & (share > .4) & (d["side"] >= .25)).sum())} more are the rims of blurred light; in {np.mean(far[use] > 3):.0%} of the cells the skin is sharp over 3 planes away from what the glints chose')
    t = score(a, a, b, keep, c, share)
    print('shared drawing, noises^2, middle:', {n: round(float(np.median(t[n]['both'][use])), 2) for n in SIZES})
    files = sys.argv[2:] or sorted(p.name[len(f'arm-{name}-'):-4] for p in (G / 'out').glob(f'arm-{name}-*.npy') if not p.stem.endswith('rgb'))
    rows = {}
    for q in ['shot a', 'mean of the two'] + files:
        p = a if q == 'shot a' else (a + b) / 2 if q == 'mean of the two' else np.nan_to_num(bend(np.load(G / 'out' / f'arm-{name}-{q}.npy')))
        t = score(p, a, b, keep, c, share); rows[q] = {n: t[n]['mine'] / np.maximum(t[n]['both'], 1e-9) for n in SIZES}
        print(f'{q:<26}' + ''.join('%8.2f %5.2f %5.2f' % kept(t, use, n) for n in SIZES), flush=True)
    np.savez(G / 'out' / f'skin-scores-{name}.npz', use=use, **{f'{q}|{n}': v for q, r in rows.items() for n, v in r.items()})
