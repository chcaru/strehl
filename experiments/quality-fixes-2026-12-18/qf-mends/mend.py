"""One window: its worst lost places are named, mended, measured in the merge and drawn for the eye: python -B mend.py <one|two|three> [first|second|chosen|soft]

first: the worst places of `lost`. second: those after the fortieth. chosen: only those that choose.py keeps, and
the hairs that it names. soft: those that choose.py has mended on purpose, to see that the figure refuses them.
Kept: out/mends-NAME-WHICH.npz (the merge with its mends, the mask, which place each px belongs to), .json (a line for each place) and sheets."""
from setup import *                                                             # noqa: F403
from bench.drawing import FLOOR, _band, _blur, _finest
from bench.grid import SOFT

WORST = {'one': 40, 'two': 80, 'three': 80}                                     # so many of the worst places are asked for
AROUND = 14                     # px about a place's own that are kept of every plane


def root(v):
    return np.sqrt(np.maximum(v, 0))


class Shots:
    """The planes of a window at some places. .green[q] [plane, i, j] and .variance[q], of every plane; .rgb[q, plane] of those that `load` was asked for;
    .box[q], rows and columns of the place."""

    def __init__(self, w, places):
        self.w, (x0, y0) = w, w.where(0, 0)
        self.box = [np.s_[max(int(y - y0 - r) - AROUND, 0):min(int(y - y0 + r) + AROUND + 1, w.shape[0]),
                    max(int(x - x0 - r) - AROUND, 0):min(int(x - x0 + r) + AROUND + 1, w.shape[1])] for x, y, r in places]
        size, n, self.rgb = [(b[0].stop - b[0].start, b[1].stop - b[1].start) for b in self.box], len(w.numbers), {}
        self.green, self.variance = ([np.zeros((n, *s), np.float32) for s in size] for _ in range(2))
        for k in range(n):
            light, spread = w._both(k)
            for q, b in enumerate(self.box):
                self.green[q][k], self.variance[q][k] = light[b][..., 1], spread[b]

    def sharpest(self, q, part):
        """The first plane, counted from 0, of the pair that shares the most finest detail in a part."""
        fine, light = [_finest(g) for g in self.green[q]], [_blur(g, 3.) for g in self.green[q]]
        return int(np.argmax([float((a * b * part / (np.maximum((u + v) / 2, 0) + FLOOR)).sum()) for a, b, u, v in zip(fine, fine[1:], light, light[1:])]))

    def load(self, want):
        """The colours of [(place, plane counted from 0)]."""
        for k in sorted({k for _, k in want}):
            v = self.w.planes[k]
            for q, one in want:
                if one == k:
                    self.rgb[q, k] = np.array(v[self.box[q]], np.float32)


def owner(w, near, laid):
    """Which place each px of the mask belongs to: the one that it lies deepest in, -1 for none."""
    x0, y0 = w.where(0, 0)
    best, who = np.full(w.shape, np.inf, np.float32), np.full(w.shape, -1, np.int16)
    for q, n in enumerate(near):
        i, j = np.ogrid[:w.shape[0], :w.shape[1]]
        a = np.s_[max(int(n.y - y0 - n.r) - 2, 0):int(n.y - y0 + n.r) + 3, max(int(n.x - x0 - n.r) - 2, 0):int(n.x - x0 + n.r) + 3]
        d = np.float32(np.hypot(i[a[0]] + y0 - n.y, j[:, a[1]] + x0 - n.x) - n.r)
        here = d < best[a]
        best[a][here], who[a][here] = d[here], q
    who[laid <= 0] = -1
    return who


def told(shots, q, k, part, before, after):
    """The figures of one place in the merge, in the root of the light, against the sharp shot of its own part."""
    b, shot, var = shots.box[q], shots.rgb[q, k], shots.variance[q][k]
    grain = float((var[part] / (4 * (np.maximum(shot[..., 1], 0) + FLOOR)[part])).mean())
    old, new = (float(((root(v[b]) - root(shot)) ** 2)[part].mean()) for v in (before, after))
    f = _finest(np.ascontiguousarray(shot[..., 1]))
    fine = [float((_finest(np.ascontiguousarray(v[b][..., 1])) * f)[part].sum() / max((f * f)[part].sum(), 1e-9)) for v in (before, after)]
    return {'shot': shots.w.numbers[k], 'q': round(float(np.sqrt(new / old)), 3), 'gain over grain': round((old - new) / max(grain, 1e-9), 1), 'finest before': round(fine[0], 2),
            'finest after': round(fine[1], 2), 'px': int(part.sum())}


def picture(v, white, times=3):
    a = np.clip(np.sqrt(np.maximum(v, 0) / white), 0, 1)
    return (a * 255).astype(np.uint8).repeat(times, 0).repeat(times, 1)


def sheets(name, which, shots, rows, near, base, light, laid, each=8):
    """Shot, the merge of the newer final, mended, mended with the edge drawn; 80 px at 3 times, one white a row, two places beside each other."""
    files = []
    x0, y0 = shots.w.where(0, 0)
    for at in range(0, len(rows), each):
        page = []
        for r in rows[at:at + each]:
            q, n, b = r['n'], near[r['n']], shots.box[r['n']]
            i, j, h = int(n.y - y0) - b[0].start, int(n.x - x0) - b[1].start, 40
            c = np.s_[max(i - h, 0):i + h, max(j - h, 0):j + h]
            some = [shots.rgb[q, shots.w.numbers.index(r['shot'])][c], base[b][c], light[b][c]]
            white = float(np.percentile(some[0].max(-1), 99.5)) + 1
            tiles = [picture(v * [1., 1., 1.], white) for v in (*some, some[2])]
            e = (laid[b][c] > .5).astype(np.uint8).repeat(3, 0).repeat(3, 1)
            e = cv2.morphologyEx(e, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) > 0
            tiles[3][e] = 255
            row = np.zeros((h * 6 + 20, 4 * (h * 6 + 4), 3), np.uint8)
            for t, v in enumerate(tiles):
                row[20:20 + v.shape[0], t * (h * 6 + 4):t * (h * 6 + 4) + v.shape[1]] = v
            cv2.putText(row, f'{q}: {n.x:g},{n.y:g} planes {n.planes[0]}-{n.planes[-1]} shot {r["shot"]}' if which == 'soft' else f'{q}: {n.x:g},{n.y:g} r{n.r:g} {r["kind"]} planes {n.planes[0]}-{n.planes[-1]} shot {r["shot"]} q {r["q"]} gain {r["gain over grain"]} finest {r["finest before"]}>{r["finest after"]}', (3, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
            page.append(row)
        files.append(str(OUT / f'sheet-{name}-{which}-{at // each}.png'))
        page += [page[0] * 0] * (len(page) % 2)
        cv2.imwrite(files[-1], np.vstack([np.hstack(page[k:k + 2]) for k in range(0, len(page), 2)])[..., ::-1])
    return files


if __name__ == '__main__':
    name, which = sys.argv[1], (sys.argv[2:] + ['first'])[0]
    w, v = opened(name), base(name)
    worst, every = lost(w, at='grid', master=v, most=WORST[name]), lost(w, at='grid', master=v, most=None)
    print(name, len(every.all), 'places lost;', len(every.cells), 'cells of', every.asked, 'that hold drawing;', sum(p.crisp < .12 for p in every.all), 'places soft', flush=True)
    kind = {p: 'worst' for p in worst.places}
    hairs = []
    if which in ('chosen', 'soft'):
        import choose
        if which == 'chosen':
            kind, hairs = {p: 'glint' for p in every.places if (p.x, p.y) in choose.KEPT[name]}, choose.HAIRS[name]
            assert len(kind) == len(choose.KEPT[name]), f'{len(kind)} of {len(choose.KEPT[name])} places found again'
        else:                                                                   # by lot, away from each other and from what was seen before
            kind, some = {}, [p for p in every.places if p.crisp < SOFT and all(np.hypot(p.x - x, p.y - y) > 80 for x, y in choose.SEEN[name])]
            for k in np.random.default_rng(20261228).permutation(len(some)):
                if len(kind) < 4 and all(np.hypot(some[k].x - p.x, some[k].y - p.y) > 120 for p in kind):
                    kind[some[k]] = 'soft'
    if which == 'second':
        kind = {p: 'worst' for p in worst.places[40:]}
    ask = every.only(*[k for k, p in enumerate(every.places) if p in kind])
    spots = list(ask.places)
    ask.inside = [*ask.inside, *hairs]                                          # the answer itself is handed over, for then fold spares what was held
    a = merged(w, ONE, inside=ask, into=v)
    light, laid = np.asarray(a.light, np.float32), np.asarray(a.laid, np.float32)
    who = owner(w, a.near, laid)
    shots, rows = Shots(w, [n[:3] for n in a.near]), []
    parts = [who[b] == q for q, b in enumerate(shots.box)]
    ks = [shots.sharpest(q, p) if p.sum() > 50 else w.numbers.index(int(a.near[q].planes[0])) for q, p in enumerate(parts)]
    shots.load(list(enumerate(ks)))
    for q, n in enumerate(a.near):
        row = {'n': q, 'x': n.x, 'y': n.y, 'r': round(float(n.r), 1), 'kind': 'hair', 'plane': int(n.best), 'planes': [int(n.planes[0]), int(n.planes[-1])], 'sure': n.sure}
        if q < len(spots):
            p = spots[q]
            row |= {'x': p.x, 'y': p.y, 'kind': kind[p], 'plane': p.plane, 'kept': p.kept, 'strength': p.strength, 'crisp': p.crisp}
        rows.append(row | (told(shots, q, ks[q], parts[q], v, light) if parts[q].sum() > 50 else {'shot': row['plane'], 'q': 9., 'gain over grain': 0., 'finest before': 0., 'finest after': 0., 'px': int(parts[q].sum())}))
        print(rows[-1] if which != 'soft' else (row['x'], row['y'], 'no figure is shown before the eye has spoken'), flush=True)
    after = lost(w, at='grid', master=light, most=None)
    had = {c[:2] for c in every.cells}
    new = [c for c in after.cells if c[:2] not in had]
    print(f'{name}: cells lost before {len(every.cells)}, after {len(after.cells)}, newly lost {len(new)}', new[:8], '| places', len(every.all), len(after.all))
    np.savez(OUT / f'mends-{name}-{which}.npz', light=light, laid=laid, who=who)
    (OUT / f'mends-{name}-{which}.json').write_text(json.dumps({'rows': rows, 'cells': [len(every.cells), len(after.cells), len(new)], 'places': [len(every.all), len(after.all)], 'asked': every.asked}, indent=0))
    print(sheets(name, which, shots, rows, a.near, v, light, laid))
