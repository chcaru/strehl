"""Renders with one thing wrong, asked by lies_on at the three windows with the kept folds of the new switches. Says which pass."""
from common import *
from unittest import mock
def rolled(v, dx=0, dy=0, turn=0, zoom=1):
    h, w = v.shape[:2]; c = np.cos(np.radians(turn)) * zoom; s = np.sin(np.radians(turn)) * zoom; M = np.array([[c, -s, dx + w / 2 - c * w / 2 + s * h / 2], [s, c, dy + h / 2 - s * w / 2 - c * h / 2]]); return cv2.warpAffine(v, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
def ask(a, w, folds):
    with mock.patch.object(L, 'cut', lambda f, w: np.ascontiguousarray(a, np.float32)), mock.patch.object(L, 'file_of', lambda m: m): return lies_on('x', w, folds=folds)
if __name__ == '__main__':
    tally = {}
    for n in WIN:
        w = opened(n); get = lambda what: {p.stem.split(f'{what}-')[1].replace('_', ' ', 1): np.load(p) for p in sorted((R / 'out').glob(f'{n}-{what}-with*.npy'))}
        G = get('N'); G = {k: G[k] for k in sorted(G, key=lambda k: k != 'with all')}; g = {k.replace('STREHL_', ''): v for k, v in G.items()}
        a = L.cut(N, w); c = L.cut(C, w); t = L.cut(T, w); f = g['with all']; no = g['without SITE_LIFT_DETAIL']; one = g['without PYRAMID_ONE_EXPOSURE']; near = L._glints(a, f); blur = L.blur; r = np.random.default_rng(3); h, wd = a.shape[:2]
        core = np.max([a.max(2), c.max(2)], 0) > .6
        def put(b, s, y=None, x=None):
            y, x = y if y is not None else h // 2, x if x is not None else wd // 2; q = a.copy(); q[y - s // 2:y - s // 2 + s, x - s // 2:x - s // 2 + s] = b[y - s // 2:y - s // 2 + s, x - s // 2:x - s // 2 + s]; return q
        cases = {'as it is': a, 'moved x .05': L.moved(a, .05), 'moved x .035': L.moved(a, .035), 'moved x .02': L.moved(a, .02), 'moved y .05': rolled(a, 0, .05), 'turned .005 deg': rolled(a, turn=.005), 'turned .01 deg': rolled(a, turn=.01), 'zoom 1.0002': rolled(a, zoom=1.0002),
                 'glints of the cure': np.where(near[..., None], c, a), 'glint cores of the cure': np.where(core[..., None], c, a), 'glints of the fold without one exposure': np.where(near[..., None], one, a), 'glints clipped at .8': np.minimum(a, .8), 'glints 1.2 times': np.where(core[..., None], a * 1.2, a),
                 'red 1.002': a * np.float32([1.002, 1, 1]), 'red 1.005': a * np.float32([1.005, 1, 1]), 'red 1.02': a * np.float32([1.02, 1, 1]), 'blue 1.005': a * np.float32([1, 1, 1.005]), 'veil .0002': a + np.float32(.0002), 'veil .001': a + np.float32(.001), 'light 1.0015': a * np.float32(1.0015),
                 'sharpened 3 %': a + .03 * (a - blur(a, 1.1)), 'sharpened 10 %': a + .1 * (a - blur(a, 1.1)), 'sharpened 25 %': a + .25 * (a - blur(a, 1.1)), 'blurred .2': blur(a, .25), 'blurred .35': blur(a, .35), 'noise .0003': a + np.float32(.0003) * r.standard_normal(a.shape).astype(np.float32), 'noise .001': a + np.float32(.001) * r.standard_normal(a.shape).astype(np.float32),
                 'half of the lift missing': a + .5 * (no - f), 'a fifth of the lift missing': a + .2 * (no - f), 'no one-exposure 60 px': put(one, 60), 'cure 60 px': put(c, 60), 'cure 30 px': put(c, 30), 'black 20 px': put(a * 0, 20), 'black 8 px': put(a * 0, 8), 'today': t}
        for k, v in cases.items():
            try: q = ask(v, w, g); said = (q.holds, q.kind, round(q.figures.get('filter') or 0, 2), round(q.figures['near'], 4))
            except Exception as e: said = (type(e).__name__, str(e)[:100])
            print(f'{n} {k:<42}', *said, flush=True); tally.setdefault(k, []).append(said[0])
    print('PASSED:', {k: sum(x is True for x in v) for k, v in tally.items() if any(x is True for x in v)})
