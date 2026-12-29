"""The five mends that stopped inside what they mend: python -B carry.py fold | look [scale]

fold: at each of choose.CUT the merge of its mend's own few planes once more, over 150 px, kept in out/carry.npz. look: beside each other the newer final's merge, the
mended merge, that merge of few planes, with the old edge, and the planes round it. choose.CARRY then says where a part goes on to; picture.state lays it in."""
from picture import *                                                           # noqa: F403
from choose import CUT
H = 75


def at(w, x, y, h=H):
    x0, y0 = w.where(0, 0)
    return np.s_[y - y0 - h:y - y0 + h, x - x0 - h:x - x0 + h]


if __name__ == '__main__':
    if sys.argv[1] == 'fold':
        kept = {}
        for name in WINDOWS:
            w, rows = opened(name), json.loads((OUT / f'mends-{name}-chosen.json').read_text())['rows']
            for (x, y), mend in CUT.get(name, {}).items():
                r = next(r for r in rows if (r['x'], r['y']) == mend)
                planes = range(r['planes'][0], r['planes'][1] + 1)
                kept[f'{x},{y}'] = np.asarray(merged(w, ONE, planes=[k for k in w.numbers if k in planes]).light, np.float32)[at(w, x, y)]
                print(name, (x, y), 'mend', mend, 'planes', planes, flush=True)
        np.savez(OUT / 'carry.npz', **kept)
    else:
        few, h, big = np.load(OUT / 'carry.npz'), 36, 5
        for name in WINDOWS:
            if name not in CUT:
                continue
            w, v = opened(name), base(name)
            light, m, who, rows = state(name)
            after = v + m[..., None] * (light - v)
            for (x, y), mend in CUT[name].items():
                c = at(w, x, y, h)
                shot = next(r['shot'] for r in rows if (r['x'], r['y']) == mend)
                k = w.numbers.index(shot)
                some = [v[c], after[c], few[f'{x},{y}'][H - h:H + h, H - h:H + h], after[c]] + [np.mean([np.asarray(w.planes[q][c], np.float32) for q in (k + d, k + d + 1)], 0) for d in (-16, -8, 0, 8, 16, 24, 32, 40)]
                white = np.percentile(some[1].max(-1), 97) + 1
                tiles = [np.pad((np.clip(np.sqrt(np.maximum(a, 0) / white * [1.6, 1, 1.4]), 0, 1) * 255).astype(np.uint8).repeat(big, 0).repeat(big, 1), ((0, 4), (0, 4), (0, 0))) for a in some]
                e = cv2.morphologyEx((m[c] > .5).astype(np.uint8).repeat(big, 0).repeat(big, 1), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) > 0
                tiles[3][:e.shape[0], :e.shape[1]][e] = 255
                for t in tiles:                                                 # a tick each 10 px from the middle
                    for s in range(h % 10, 2 * h, 10):
                        t[:4 + 4 * (s == h), s * big] = t[s * big, :4 + 4 * (s == h)] = 255
                cv2.imwrite(str(OUT / f'carry-{x}.png'), np.vstack([np.hstack(tiles[q:q + 4]) for q in range(0, 12, 4)])[..., ::-1])
