"""Pages for a reader who is not told which is which: two merges of one place, and the shot between them, all through one finish. One page a place.

FIXED BEFORE ANY PAGE IS MADE, and no page is looked at to choose it. Cells of 16 px with green at 16 or more, the sharp shot in place and the same shot in both windows, 150 px or more inside the window, and no px that the
finish itself had filled or covered. Twelve: where the first merge loses most L* over the second in the chosen picture's curve (lead.py, at every light), the most first. Twelve more by lot from
all such cells, seed 29. No two of the 24 within 64 px. The pages are dealt by lot, and so is the side of each merge; the shot is always in the middle.
A page: 200 px of the picture at 3 times, one px a square of 3 x 3, and under each the same at 1 time. All three lack the glint layer and the restoration alike: a shot cannot have them.

Run: python -B deck.py <first.npz> <second.npz> <folder of the first window> <folder of the second> <finish> <its master> <new folder for the pages> <new folder for the key> [<first fold> <second fold>]
With two kept folds of the second window, light [i, j, 3] less 256 px at each edge, these are the two merges; the cells are chosen from the same saved counts, 100 px or more inside the folds, seed 31.
Added after page 1 of the first deck was looked at: its two windows part in the program and in the repair of struck sites too. The rule for choosing is as it was.
I took red specks in one merge for struck sites, and that was wrong: they stand in the second deck as well, where only the haze rule differs."""
import hashlib
import json
import pathlib
import pickle
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import lead

SIDE, ZOOM, APART, MANY, ROUND, CUT = 200, 3, 64, 12, 150, 256      # px, times, px, places of a kind, px round a place's middle that are the shot's, px that a fold lacks at each edge


def choose(first, second, drawn, rim, seed):
    a, b = lead.faint(first), lead.faint(second)
    lost = []
    for v in (a, b):
        gone = (1 - v['kept']) * np.sqrt(np.maximum(v['best'], 0)) * lead.BAND * np.sqrt(lead.DARK + lead.SLOPE * v['light'])
        lost.append(lead.chosen(v['light'], gone))
    here, c = a['sharp'] == b['sharp'], -(-rim // 16)
    for v in (a, b):
        here &= v['asked'] & (v['place'] == 0) & (v['best'] >= 16) & ~drawn
    inner = np.zeros(here.shape, bool)
    inner[c:-c, c:-c] = True
    cells = np.argwhere(here & inner)
    more = (lost[0] - lost[1])[tuple(cells.T)]
    lot, some = np.random.default_rng(seed), []
    for kind, order in (('most', np.argsort(-more, kind='stable')), ('by lot', lot.permutation(len(cells)))):
        n = 0
        for q in order:
            i, j = (int(v) for v in cells[q])
            if all(max(abs(i - s['cell'][0]), abs(j - s['cell'][1])) * 16 > APART for s in some):
                some.append(dict(kind=kind, cell=[i, j], plane=int(a['sharp'][i, j]), t=round(float(a['best'][i, j]), 1), light=round(float(a['light'][i, j])),
                                 lost=[round(float(v[i, j]), 2) for v in lost], kept=[round(float(v['kept'][i, j]), 3) for v in (a, b)]))
                n += 1
            if n == MANY:
                break
    return [some[q] for q in lot.permutation(len(some))], lot, len(cells)


def main(first, second, one, two, finish, master, pages, key, *folds):
    from bench import Window, stack, through
    pages, key = pathlib.Path(pages), pathlib.Path(key)
    assert not pages.exists() and not key.exists(), 'a folder is there already'
    v, w = Window(one).wide, Window(two).wide
    t = through(finish, on=stack(master))
    x0, y0 = w.where(0, 0)
    (h, wide), light = w.shape, [np.asarray(u.whole, np.float32) for u in (v, w)]
    assert light[0].shape == light[1].shape == (h, wide, 3) and tuple(v.where(0, 0)) == (x0, y0)
    for q, file in enumerate(folds):
        light[q] = light[1].copy() if q == 0 else light[q].copy()
        light[q][CUT:-CUT, CUT:-CUT] = np.asarray(pickle.loads(pathlib.Path(file).read_bytes())['light'], np.float32)
    own = np.load(t._folder / 'drawn.npy', mmap_mode='r')[y0:y0 + h, x0:x0 + wide]
    grid = h // 16, wide // 16
    some, lot, of = choose(first, second, cv2.resize(np.float32(own[:grid[0] * 16, :grid[1] * 16]), grid[::-1], interpolation=cv2.INTER_AREA) > 0,
                           *((CUT + SIDE // 2, 31) if folds else (150, 29)))
    spots, runs = [(16 * s['cell'][0] + 8, 16 * s['cell'][1] + 8) for s in some], []
    for q, (y, x) in enumerate(spots):                          # shots that do not touch go through the finish together
        for run in runs:
            if all(max(abs(y - spots[p][0]), abs(x - spots[p][1])) >= 2 * ROUND for p in run):
                run.append(q)
                break
        else:
            runs.append([q])
    part = lambda its: np.array(its.codes[y0 - its.corner[1]:y0 - its.corner[1] + h, x0 - its.corner[0]:x0 - its.corner[0] + wide])
    print(f'{of} cells to choose from, {len(some)} places, {len(runs)} runs for the shots', flush=True)
    merges, shots = [part(t.lay((w, u), bare=True)) for u in light], {}
    for run in runs:
        u = light[1].copy()
        for q in run:
            y, x = spots[q]
            at = np.s_[max(y - ROUND, 0):y + ROUND, max(x - ROUND, 0):x + ROUND]
            u[at] = np.asarray(w.planes[some[q]['plane']], np.float32)[at]
        its = part(t.lay((w, u), bare=True))
        for q in run:
            y, x = spots[q]
            shots[q] = its[y - SIDE // 2:y + SIDE // 2, x - SIDE // 2:x + SIDE // 2].copy()
        print('a run of shots is through', flush=True)
    pages.mkdir(parents=True)
    key.mkdir(parents=True)
    told, names = [], []
    for q, s in enumerate(some):
        y, x = spots[q]
        two_ = [u[y - SIDE // 2:y + SIDE // 2, x - SIDE // 2:x + SIDE // 2] for u in merges]
        flip = bool(lot.integers(2))                            # then the second merge is on the left
        trio = [two_[flip], shots[q], two_[not flip]]
        big = [np.pad(np.repeat(np.repeat(np.uint8(u // 257), ZOOM, 0), ZOOM, 1), ((0, 12), (0, 12), (0, 0)), constant_values=40) for u in trio]
        small = [np.pad(np.uint8(u // 257), ((0, 12), (0, big[0].shape[1] - SIDE), (0, 0)), constant_values=40) for u in trio]
        file = pages / f'{q + 1:02d}.png'
        file.write_bytes(cv2.imencode('.png', np.vstack([np.hstack(big), np.hstack(small)])[..., ::-1])[1].tobytes())
        names.append(f'{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.name}')
        unlike = np.abs(two_[0].astype(int) - two_[1]).max(2) / 257
        told.append(dict(page=q + 1, left='second' if flip else 'first', right='first' if flip else 'second', at=[x0 + x, y0 + y], **s, differ=[round(float(np.median(unlike)), 1), round(float(np.percentile(unlike, 99)), 1)]))
    (pages / 'pages.sha256').write_text('\n'.join(names) + '\n', 'utf-8', newline='\n')
    (key / 'key.json').write_text(json.dumps(dict(first=str(folds[0] if folds else one), second=str(folds[1] if folds else two), finish=finish, pages=told), indent=1) + '\n', 'utf-8', newline='\n')
    for f in (pages / 'pages.sha256', key / 'key.json'):
        print(f, hashlib.sha256(f.read_bytes()).hexdigest())


if __name__ == '__main__':
    main(*sys.argv[1:])
