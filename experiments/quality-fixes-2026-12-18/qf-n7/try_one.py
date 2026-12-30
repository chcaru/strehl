"""Line 4f: one mend of the finished file left out at 2317,2384 of the file, beside the file as it is.

    WALK=walk-lots python -B try_one.py which TO        the mends within 60 px of the slab, each left out by itself; try.json, and TO/try-which.png for the author

    WALK=walk-lots python -B try_one.py numbers TO     what the candidate moves, and lines 4.4 and 4.5

The look of a square alone is the finished file's to the px (`steps.py prove`), so no whole finish is run."""
import json
import sys

import cards as k_
import steps as s
from lots import W, X, Y, cv2, np
from steps import alpha, blur, grid, lay, shown, square, through, up
from walk import both

PLACE, OUT = (2317 - X, 2384 - Y), W.HERE / 'try.json'


def box_of(x, y, n):
    return x - n // 2 + s.BOX, y - n // 2 + s.BOX, n - 2 * s.BOX, n - 2 * s.BOX


def side(v, x0=26, x1=41):
    """Of the finished square of 60 px round the slab: rows with a step of over 12 between two columns where the slab ends, and the longest run of them."""
    g = np.abs(np.diff(v.mean(-1), axis=1)) > 12
    j = x0 + int(g.sum(0)[x0:x1].argmax())
    return {'column': j, 'rows': int(g[:, j].sum()), 'longest run': max((len(t) for t in ''.join('x' if o else ' ' for o in g[:, j]).split()), default=0)}


def which(to):
    (x, y), out = PLACE, {}
    z = np.load(both.OUT / 'light-two.npz')
    light, m, who, rows = both.state('two')
    x0, y0 = int(z['at'][0]), int(z['at'][1])
    i, j = np.ogrid[:m.shape[0], :m.shape[1]]
    d = np.hypot(i + y0 - y, j + x0 - x)
    here = sorted({int(n) for n in np.unique(who[(d < 60) & (m > 0)])})
    print('type of the rows', type(rows), 'of one', rows[here[0]] if not isinstance(rows, dict) else list(rows.items())[:1], flush=True)
    b = box_of(x, y, 60)
    c = square(b)
    base = lay(up[c], c, grid)
    files = {'file': np.float32(shown(b)) / 257, 'no mend at all': np.float32(through(base, b)) / 257}
    for n in here:
        files[f'without mend {n}'] = np.float32(through(lay(base, c, W.mends([('two', n)])), b)) / 257
        px = (who == n) & (m > 0)
        a = np.argwhere(px)
        out[f'mend {n}'] = {'px': int(px.sum()), 'x and y from, to, of the merge': [int(a[:, 1].min()) + x0, int(a[:, 1].max()) + x0, int(a[:, 0].min()) + y0, int(a[:, 0].max()) + y0], 'px within 30 px of the slab': int((px & (d <= 30)).sum()),
                            'its own record': repr(rows[n])[:900] if not isinstance(rows, dict) else repr(rows.get(n))[:900]}
    for n, v in files.items():
        e = np.abs(v - files['file']).max(-1)
        out[n] = {'the side': side(v), 'px of 3,600 off the file by over half a step': int((e > .5).sum()), 'over 10': int((e > 10).sum()), 'most': round(float(e.max()), 1)}
    print(json.dumps(out, indent=1))
    pair = {f'shot {p}': np.float32(through(s.plane('two', b, p), b)) / 257 for p in (112, 113)}
    cells = [k_.cell(np.uint8(np.clip(v, 0, 255)), (0, 0, 60, 60), 60, n) for n, v in (files | pair).items()]
    cv2.imwrite(str(W.pathlib.Path(to) / 'try-which.png'), k_.page(cells, 4, -(-len(cells) // 4))[..., ::-1])
    return {'which': out}


def numbers(to):
    """The candidate: mend 50 of window two left out, in a square that holds all that moves; and lines 4.4 and 4.5 by the calls of the bench, each with its must-fail."""
    import bench
    n = 184
    x, y = 2252, 2568                                                           # the middle of the mend
    b = box_of(x, y, n)
    c = square(b)
    base = lay(up[c], c, grid)
    after = {'with': through(lay(base, c, W.mends()), b), 'without': through(lay(base, c, W.mends([('two', 50)])), b)}
    file, corner = shown(b), (x - n // 2, y - n // 2)
    _, m, who, _ = both.state('two')
    x0, y0 = (int(v) for v in np.load(both.OUT / 'light-two.npz')['at'])
    mask = ((who == 50) & (m > 0))[corner[1] - y0:corner[1] - y0 + n, corner[0] - x0:corner[0] - x0 + n]
    new = after['without']
    off, far = np.abs(new.astype(int) - file).max(-1) / 257, cv2.distanceTransform(np.uint8(~mask), cv2.DIST_L2, 5)
    out = {'px of the square off the file with nothing left out': int((after['with'] != file).any(-1).sum()), 'px of the mask': int(mask.sum()), 'px that differ': int((off > 0).sum()), 'over 1 step': int((off > 1).sum()), 'over 10': int((off > 10).sum()),
           'most, steps after the look': round(float(off.max()), 1), 'the farthest from the mask, px': round(float(far[off > 0].max()), 1), 'most outside the mask': round(float(off[~mask].max()), 1), 'px to the rim of the square': int(min(np.argwhere(off > 0).min(), n - 1 - np.argwhere(off > 0).max()))}
    ground = np.asarray(alpha[corner[1]:corner[1] + n, corner[0]:corner[0] + n]) == 0
    out['black ground in the square, px'] = int(ground.sum())
    shots = {p: through(s.plane('two', b, p), b) for p in (110, 111, 112, 113, 114)}
    tell = lambda e: {'hidden blocks found': [sum(bool(h.found) for h in e.hidden), len(e.hidden)], 'new edges': e.count, 'sides': e.sides, 'each': [[int(v.x), int(v.y), int(v.sides), round(float(v.step), 1)] for v in e.edges][:12]}
    more = dict(sharp=shots[112], planes=[shots[p] for p in (111, 113)], corner=corner)
    print(out, flush=True)
    out['4.4 the candidate for the file, against the shots'] = tell(bench.new_edges(file, new, **more))
    out['4.4 the candidate for the file, against the file alone'] = tell(bench.new_edges(file, new, corner=corner, sharp=file))
    out['told beside it: the mend itself, the file for the candidate, against the shots'] = tell(bench.new_edges(new, file, **more))
    hard = np.where(mask[..., None], np.clip(new.astype(int) + 25 * 257, 0, 65535), new).astype(np.uint16)
    out['must fail: the candidate with a hard rim of 25 steps round the mask'] = tell(bench.new_edges(file, hard, **more))
    print(json.dumps({k: v for k, v in out.items() if '4.4' in k or ':' in k}, indent=1), flush=True)
    w = s.windows['two']
    says = lambda f: {'counts': dict(f.counts), 'fell and is real': [[int(v.x), int(v.y), v.colour, round(float(v.before), 1), round(float(v.after), 1), v.plane] for v in f.against if v.says.startswith('fell')][:30],
                      'added and is false': [[int(v.x), int(v.y), v.colour, round(float(v.before), 1), round(float(v.after), 1), v.plane] for v in f.against if v.says.startswith('added')][:30]}
    out['4.5 the candidate for the file'] = says(bench.fallen(file, new, shots=w, corner=corner))
    out['told beside it: 4.5, the file for the candidate'] = says(bench.fallen(new, file, shots=w, corner=corner))
    g = np.float32(shots[112]).min(-1)                                          # the must-fail: the brightest small light of the shot that both pictures have, wiped by hand
    top = g - cv2.GaussianBlur(g, (0, 0), 4)
    top[:30], top[-30:], top[:, :30], top[:, -30:] = 0, 0, 0, 0
    i, j = np.unravel_index(int(np.argmax(np.minimum(top, np.float32(new).min(-1) - cv2.GaussianBlur(np.float32(new).min(-1), (0, 0), 4)))), g.shape)
    wiped = new.copy()
    wiped[i - 4:i + 5, j - 4:j + 5] = np.median(new[i - 8:i + 9, j - 8:j + 9], (0, 1)).astype(np.uint16)
    f = bench.fallen(new, wiped, shots=w, corner=corner)
    out['must fail: a light wiped by hand'] = {'at': [int(j) + corner[0], int(i) + corner[1]], 'named within 6 px': sorted({v.says for v in f.all if np.hypot(v.x - j - corner[0], v.y - i - corner[1]) <= 6})}
    print(json.dumps({k: v for k, v in out.items() if '4.5' in k or 'wiped' in k}, indent=1), flush=True)
    return {'numbers': out}


def moved(to):
    """What leaving out mend 50 moves, against the same square made with every mend (5 px of that square, under a disc, are not the look's), and where the straight side and the named edges lie."""
    n, (x, y) = 184, (2252, 2568)
    b = box_of(x, y, n)
    c = square(b)
    base = lay(up[c], c, grid)
    a, e = (through(lay(base, c, W.mends(q)), b).astype(int) for q in ((), [('two', 50)]))
    _, m, who, _ = both.state('two')
    x0, y0 = (int(v) for v in np.load(both.OUT / 'light-two.npz')['at'])
    mask = ((who == 50) & (m > 0))[y - n // 2 - y0:y + n // 2 - y0, x - n // 2 - x0:x + n // 2 - x0]
    off, far = np.abs(a - e).max(-1) / 257, cv2.distanceTransform(np.uint8(~mask), cv2.DIST_L2, 5)
    i, j = np.argwhere((a != shown(b)).any(-1)).T
    out = {'px that differ': int((off > 0).sum()), 'over 1 step': int((off > 1).sum()), 'over 10': int((off > 10).sum()), 'most': round(float(off.max()), 1), 'the farthest from the mask, px': round(float(far[off > 0].max()), 1),
           'most outside the mask': round(float(off[~mask].max()), 2), 'px off the file with every mend in, merge': [[int(q) + x - n // 2, int(p) + y - n // 2] for p, q in zip(i, j)]}
    print(json.dumps(out, indent=1))
    return {'moved': out}


if __name__ == '__main__':
    kept = json.loads(OUT.read_text('utf-8')) if OUT.exists() else {}
    kept |= {'which': which, 'numbers': numbers, 'moved': moved}[sys.argv[1]](*sys.argv[2:])
    import rests
    OUT.write_text(rests.lines(json.dumps(kept, indent=1)) + '\n', 'utf-8', newline='\n')
