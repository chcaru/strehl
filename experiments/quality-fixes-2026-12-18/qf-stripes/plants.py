"""Pass line 1: grids planted into the newer final of the scarab and into the merge under it.   python plants.py [seed]"""
from common import *
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 11
SIDE, PATCH = 96, 24
for name, file in (('newer final', FINISHED['scarab newer'][0]), ('its merge', MERGES['scarab merge, newer'])):
    read, rng = light(file), np.random.default_rng(seed)
    w, h = read.size
    ask = lambda v: stripes((v ** 2).astype(np.float32), white=1.)
    a0 = (SIDE - PATCH) // 2
    p = np.s_[a0:a0 + PATCH, a0:a0 + PATCH]
    lots = {'a': [], 'b': []}
    while min(map(len, lots.values())) < 60:
        x, y = int(rng.integers(0, w - SIDE)), int(rng.integers(0, h - SIDE))
        v = read.root(read.cut(x, y, SIDE, SIDE))
        L = float(v[p].max(2).mean())
        if L < T.DIM * 1.5 or v[p].max(2).min() < T.DIM / 2:
            continue                                            # not lit, or across the outline
        if ask(v).count:
            continue
        rough = max(float(np.sqrt((T._step(v.max(2), k)[p] ** 2).mean())) for k in (0, 1)) / L
        lot = 'b' if len(lots['b']) < 60 else 'a'               # b first, so that nothing is picked out of it
        if lot == 'b' or rough < .035:
            lots[lot].append((v, rough))

    def found(v, k, s):
        g = [T._turned(0, v.shape[:2]), T._turned(1, v.shape[:2]), (T._turned(0, v.shape[:2]) + T._turned(1, v.shape[:2]))][k % 3]
        u = v.copy()
        u[p] *= (1 + s * g[p])[..., None]
        return any(a0 - 4 <= c['x'] < a0 + PATCH + 4 and a0 - 4 <= c['y'] < a0 + PATCH + 4 for c in ask(u).cells)
    say = {}
    for lot, strength in (('a', .035), ('b', .035), ('b', .15), ('a', .0035), ('b', .0035), ('a', .02), ('b', .06)):
        say[f'{lot} at {strength:.2%}'] = sum(found(v, k, strength) for k, (v, _) in enumerate(lots[lot]))
    print(f'{name}: of 60', say, '; roughness of lot b, quarters', np.percentile([q for _, q in lots['b']], [25, 50, 75]).round(3), flush=True)
