"""The haze rule on the dragonfly, from two whole masters that were kept: one program, one placement, one depth map; the rule is the one switch that parts them. Nothing is folded or rendered.

Run: python -B dragonfly.py check <folder of the window> <master without> <master with>
     python -B dragonfly.py deck <count file> <folder of the window> <master without> <master with> <fold without> <fold with> <cost.py's reading> <new folder, first reader> <new folder, second reader> <new folder for the key>

FIXED BEFORE ANY OF IT RUNS.
CHECK. Same warp maps say that the masters agree with each other, not with the kept window. The master without the rule, cut to the window and brought to the camera's colours, is held to the window's own merge, which has
the rule off. STOP at a shift of .1 px or more, or at broad light (a blur of 8 px, by cells, any colour) apart by 2 in 100 or more at the median (the reader's limits). The shift: the two numbers along x and y that lead
the fine green of the one to that of the other by its own slopes, in each square of 256 px, their median and their spread. Must fail: the same with the master moved by .1 px.
SIX. CHECK stopped, and the reader let the stop stand (ninth section, C): the lines are not counted on the masters but on two folds of the window, folds.py.
THE DECK. Its places come from the count on the folds, its pictures are the masters, and the shot has not quite their light (ninth section). It is the reader's second one (sixth section, C). Thirty pages, no two sharing a px: 10 strong cells by lot; 6 flat cells by lot; 6 beside strong glints by lot; 4 by lot from the cells that line 3 calls worse;
4 false: the same picture twice, two times; the side with the rule blurred by 1.2 px; the same side with the grain of one shot added. The false ones lie at strong cells by lot. Places lie in the kept window, for only
there are single shots at hand: it speaks for that window. On half of the pages the shot is the other one of the pair. Three files a page: -1 the two sides at 1 time, -2 at 3 times, -3 with the shot in the middle, 3 times
and 1. The second folder has the same places with the sides turned round, in another order. Display: linear light, +1.02 stops (the exposure that was saved for this picture before), the curve of sRGB. Both sides are whole
masters with glint layer and restoration; the shot has neither. Seed 31."""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import measure as m

STOPS, SIDE, ZOOM, SEED, SHIFT, LIGHT = 1.02, 200, 3, 31, .1, .02


def fitted(a, b):
    """The matrix that leads light a [n, 3] to b, by the three fifths that follow it best."""
    s, use = 1 / np.maximum(a.mean(1, keepdims=True), 5), np.ones(len(a), bool)
    for _ in range(6):
        to = np.linalg.lstsq((a * s)[use].astype(np.float64), (b * s)[use].astype(np.float64), rcond=None)[0]
        off = np.abs(a @ to - b).max(1) / np.maximum(np.abs(b).mean(1), 1e-9)
        use = off <= np.quantile(off, .6)
    return to


def crops(w, masters):
    """Both masters over the window's place, in the camera's colours, and the one matrix to the masters' light, fitted to both alike."""
    from bench import photograph as ph
    (x0, y0), (h, wide), parts = w.where(0, 0), w.shape, []
    for f in masters:                                                           # one whole master open at a time
        parts.append(np.array(np.rot90(ph.opened(pathlib.Path(f)), w.turn)[y0:y0 + h, x0:x0 + wide]))
    few = np.asarray(w.whole, np.float32)[::7, ::7].reshape(-1, 3)
    to = fitted(np.concatenate([few, few]), np.concatenate([p[::7, ::7].reshape(-1, 3) for p in parts]))
    back = np.linalg.inv(to).astype(np.float32)
    return [np.ascontiguousarray(p @ back) for p in parts], to.astype(np.float32)


def moved(a, b, size=256):
    """How far b lies from a, x and y in px: by squares, from the slopes of a."""
    gx, gy, d = cv2.Sobel(a, -1, 1, 0, ksize=1, scale=.5), cv2.Sobel(a, -1, 0, 1, ksize=1, scale=.5), a - b
    out = []
    for i in range(0, a.shape[0] - size + 1, size):
        for j in range(0, a.shape[1] - size + 1, size):
            x, y, v = (q[i:i + size, j:j + size].ravel().astype(np.float64) for q in (gx, gy, d))
            out.append(np.linalg.solve([[x @ x, x @ y], [x @ y, y @ y]], [x @ v, y @ v]))
    return np.array(out)


def check(folder, without, with_rule):
    from bench import Window
    w = Window(folder).wide
    whole = np.asarray(w.whole, np.float32)
    (off, _), to = crops(w, (without, with_rule))
    print('the camera\'s colours to the masters\', times 14848:', (to * m.FULL).round(3).tolist())
    bent = lambda v: m.fine(np.log2(np.maximum(v[..., 1], 0) + 8))
    a, b = bent(whole), bent(off)
    pushed = cv2.warpAffine(off, np.float32([[1, 0, .1], [0, 1, 0]]), (off.shape[1], off.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    got = {}
    for name, v in (('as it is', b), ('moved by .1 px along x', bent(pushed))):
        s = moved(a, v)
        got[name] = np.median(s, 0)
        print(f'   {name}: x, y at the median of {len(s)} squares {got[name].round(3).tolist()} px; 10 and 90 of 100: {np.percentile(s, 10, 0).round(3).tolist()}, {np.percentile(s, 90, 0).round(3).tolist()}; squares off by {SHIFT} or more: {(np.abs(s).max(1) >= SHIFT).sum()}')
    seen = got['moved by .1 px along x'][0] - got['as it is'][0]
    print(f'   the planted .1 px reads {seen:.3f}')
    x, y = (m.cells(m.blur(v, 8.)) for v in (whole, off))
    d = np.abs(y / np.maximum(x, 1e-3) - 1).max(2)
    print(f'   broad light apart, any colour, at 50, 90, 99 of 100 cells: {(100 * np.percentile(d, (50, 90, 99))).round(2).tolist()} in 100; by colour at the median {(100 * np.median(np.abs(y / np.maximum(x, 1e-3) - 1), (0, 1))).round(2).tolist()}')
    lit = x[..., 1] >= 100
    print(f'      in cells of 100 steps or more {100 * np.median(d[lit]):.2f}, under {100 * np.median(d[~lit]):.2f}')
    p = np.abs(off[..., 1] / np.maximum(whole[..., 1], 1) - 1)
    print(f'   green by px, at 50, 99 of 100: {(100 * np.percentile(p, (50, 99))).round(1).tolist()} in 100')
    bad = [n for n, q in (('the shift', np.abs(got['as it is']).max() >= SHIFT), ('broad light', np.median(d) >= LIGHT), ('the planted shift is not seen', abs(seen) < .07)) if q]
    print('STOP: ' + ', '.join(bad) if bad else 'GO ON: neither limit is reached')



def shown(v):
    v = np.clip(v * 2 ** STOPS, 0, 1)
    return np.uint8(np.rint(255 * np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)))


def deck(count, folder, without, with_rule, fold_without, fold_with, read, first, second, key):
    from bench import Window
    import cost
    first, second, key = (pathlib.Path(p) for p in (first, second, key))
    assert not any(p.exists() for p in (first, second, key)), 'a folder is there already'
    w = Window(folder).wide
    light, to = crops(w, (without, with_rule))
    d, merged = cost.given(count, read, cost.CUT), cost.folds(w, (fold_without, fold_with))
    keep = [m.cells(m.fine(m.steady(np.ascontiguousarray(v[..., 1]), *d['noise'])) * d['ref']) / d['unit'] / d['have'] for v in merged]
    inner = d['inner']                                                          # where the folds have light; 100 px of picture round the middle of a cell lie well inside the window
    drawn = (d['all'] >= 4).any(2)
    strong = d['place'] & d['asked'] & (d['best'] >= 16) & inner
    hot = np.maximum(merged[0].max(2), merged[1].max(2)) > m.BRIGHT * m.FULL
    del merged
    close = m.cells(cv2.dilate(np.float32(hot), np.ones((65, 65), np.uint8))) > 0
    kinds = (('worse', 4, strong & (keep[1] - keep[0] <= -cost.STEP)), ('beside a glint', 6, d['place'] & d['asked'] & close & inner), ('flat', 6, ~drawn & inner), ('strong', 10, strong),
             ('false: twice the same', 2, strong), ('false: blurred', 1, strong), ('false: grain', 1, strong))
    lot, some = np.random.default_rng(SEED), []
    for kind, many, here in kinds:                                              # the rarest first, so that room is left for them
        n, cells = 0, np.argwhere(here)
        for i, j in cells[lot.permutation(len(cells))].tolist():
            if n < many and all(max(abs(i - s['cell'][0]), abs(j - s['cell'][1])) * m.CELL >= SIDE for s in some):
                some.append(dict(kind=kind, cell=[i, j], t=round(float(d['best'][i, j]), 1), kept=[round(float(v[i, j]), 3) for v in keep]))
                n += 1
        print(f'{kind}: {n} of {many} pages, from {len(cells)} cells', flush=True)
    with np.load(pathlib.Path(count).with_suffix('.drawing.npz')) as z:
        pair = z['t'][..., 1].argmax(0)
    sharp = np.load(count)['sharp'][..., 1].astype(int)
    of_pair = lot.permutation(len(some)) < len(some) // 2
    grain = np.dstack([m.GRAIN[0][q] * m.grainy(lot, (SIDE, SIDE)) for q in range(3)])
    x0, y0 = w.where(0, 0)
    pages = []
    for q, s in enumerate(some):
        i, j = s['cell']
        s['plane'] = int(2 * pair[i, j] + 1 - sharp[i, j] if of_pair[q] else sharp[i, j])
        s['the other shot of the pair'] = bool(of_pair[q])
        y, x = m.CELL * i + 8 - SIDE // 2, m.CELL * j + 8 - SIDE // 2
        at = np.s_[y:y + SIDE, x:x + SIDE]
        s['at'] = [int(x0 + x + SIDE // 2), int(y0 + y + SIDE // 2)]
        a, b = light[0][at], light[1][at]
        if s['kind'] == 'false: twice the same':
            a = b
        elif s['kind'] == 'false: blurred':
            a = m.blur(light[1], 1.2)[at]
        elif s['kind'] == 'false: grain':
            a = b + grain * np.sqrt(np.maximum(d['noise'][0] + d['noise'][1] * np.maximum(b, 0), 0))
        pages.append([shown(np.asarray(v, np.float32) @ to) for v in (a, b, np.asarray(w.planes[s['plane']])[at])])
    big = lambda v: np.repeat(np.repeat(v, ZOOM, 0), ZOOM, 1)
    gap = lambda v: np.pad(v, ((0, 12), (0, 12), (0, 0)), constant_values=40)
    wide = lambda v: np.pad(gap(v), ((0, 0), (0, (ZOOM - 1) * SIDE), (0, 0)), constant_values=40)
    flip, told = lot.integers(2, size=len(some)).astype(bool), {}
    key.mkdir(parents=True)
    for name, folder_, turned in (('first reader', first, flip), ('second reader', second, ~flip)):
        folder_.mkdir(parents=True)
        told[name], names = [], []
        for n, q in enumerate(lot.permutation(len(some)).tolist(), 1):
            a, b, shot = pages[q]
            left, right = (b, a) if turned[q] else (a, b)
            files = {'1': np.hstack([gap(left), gap(right)]), '2': np.hstack([gap(big(left)), gap(big(right))]),
                     '3': np.vstack([np.hstack([gap(big(v)) for v in (left, shot, right)]), np.hstack([wide(v) for v in (left, shot, right)])])}
            for part, v in files.items():
                f = folder_ / f'{n:02d}-{part}.png'
                f.write_bytes(cv2.imencode('.png', v[..., ::-1])[1].tobytes())
                names.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}')
            told[name].append(dict(page=n, left='on' if turned[q] else 'off', right='off' if turned[q] else 'on', **some[q]))
        (folder_ / 'pages.sha256').write_text('\n'.join(names) + '\n', 'utf-8', newline='\n')
        print(folder_ / 'pages.sha256', hashlib.sha256((folder_ / 'pages.sha256').read_bytes()).hexdigest())
    (key / 'key.json').write_text(json.dumps(dict(words='on, off: the haze rule. On a false page "off" is the side that was changed, or the same picture', pages=told), indent=1) + '\n', 'utf-8', newline='\n')
    print(key / 'key.json', hashlib.sha256((key / 'key.json').read_bytes()).hexdigest())


if __name__ == '__main__':
    {'check': check, 'deck': deck}[sys.argv[1]](*sys.argv[2:])
