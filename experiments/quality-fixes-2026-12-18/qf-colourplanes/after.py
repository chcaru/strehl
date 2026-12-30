"""Two questions after the reads of the 22 pages and of the four suspects (reads/). Nothing is judged; nothing is folded.

Run: python -B after.py pages <beetle.npz> <folder of the window> <fold without> <fold with> <cost.py's reading> <key of the 22 pages>
     python -B after.py signed <name> <count file> <folder of the window> <fold without> <fold with> <cost.py's reading> [... the next of the same animal, all six again]
     python -B after.py middles <beetle.npz> <folder of the window> <cost.py's reading> <key of the four pages>

PAGES. The reader answered of 400 px and the cells that named the places are 16 px wide. So: of all cells in place on each page, how many are farther from the sharp shot with the rule than without, and how many nearer?
By 10 points of broad light, the colour that is most off, and by the L* of broad.py: 1 L* or more off and .5 farther. And the marked cell by itself.
MIDDLES. The reader saw nothing sharp in the middle shot of any of the four. What is that shot? For the marked cell: `t` of green for each pair of planes, where it is highest, and how many peaks of a quarter of that or
more stand 4 planes or more from each other; the fine detail in 100 of the light; the sharp shots of the 24 cells round it; and in which plane the brightest px within 32 px is highest, and how high it stands there and in
the middle shot. "In place" (lead.py) asks whether neighbours agree on the plane, and a disc of blurred light 100 px wide makes them agree: this is asked, not taken for granted.
SIGNED, the reader's thirteenth section, C: the merge's broad light over the sharp shot's, signed, at 10, 50 and 90 of 100 cells in place, both arms, lit (100 steps and more in green) and dark apart. SAID BEFOREHAND by him: on the
scarab the arm with the rule lies lower at the median by a point or so, on the beetle's dark cells not; if the median does not move, he is wrong. Beside it the arm with the rule over the arm without."""
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import broad
import cost
import measure as m


def key_of(file):
    return json.loads(pathlib.Path(file).read_text('utf-8'))['pages']


def pages(count, folder, without, with_rule, read, key):
    from bench import Window
    w, d = Window(folder).wide, cost.given(count, read, cost.CUT)
    base, shot = d['place'] & d['inner'] & d['asked'], np.maximum(d['broad'], 1e-3)
    e, l, own = [], [], broad.looks(d['broad'][..., 1])
    for v in cost.folds(w, (without, with_rule)):
        b = m.cells(m.blur(v, 8.))
        e.append(np.abs(b / shot - 1).max(2))
        l.append(np.abs(broad.looks(b[..., 1]) - own))
    far, near = e[1] - e[0] >= .1, e[0] - e[1] >= .1
    lfar, lnear = (l[1] >= 1) & (l[1] - l[0] >= .5), (l[0] >= 1) & (l[0] - l[1] >= .5)
    for s in key_of(key):
        (x, y), (i, j) = s['corner'], (s['at'][1] // 16, s['at'][0] // 16)
        at = np.s_[y // 16 + 1:(y + broad.SIDE) // 16, x // 16 + 1:(x + broad.SIDE) // 16]
        b = base[at]
        print(f"{s['page']:02d} {s['kind']:15} cells in place {b.sum():3}; by 10 points farther {(far[at] & b).sum():3}, nearer {(near[at] & b).sum():3}; by L* farther {(lfar[at] & b).sum():3}, nearer {(lnear[at] & b).sum():3};"
              f" the marked cell: off by {e[0][i, j]:.0%} without and {e[1][i, j]:.0%} with, {l[0][i, j]:.2f} and {l[1][i, j]:.2f} L*")


def signed(*every):
    from bench import Window
    got = []
    for n in range(0, len(every), 6):
        name, count, folder, without, with_rule, read = every[n:n + 6]
        w, d = Window(folder).wide, cost.given(count, read, cost.CUT)
        base = d['place'] & d['inner'] & d['asked']
        got.append((name, d['broad'][base], *(m.cells(m.blur(v, 8.))[base] for v in cost.folds(w, (without, with_rule)))))
    for name, its in [(g[0], [g]) for g in got] + ([('all together', got)] if len(got) > 1 else []):
        shot, off, on = (np.concatenate([g[k] for g in its]) for k in (1, 2, 3))
        for word, p in (('lit', shot[:, 1] >= 100), ('dark', shot[:, 1] < 100), ('all', np.ones(len(shot), bool))):
            print(f'{name}, {word}, {p.sum()} cells')
            for what, a, b in (('without the rule, over the shot', off, shot), ('with it, over the shot', on, shot), ('with it, over without', on, off)):
                q = 100 * np.percentile(a[p] / np.maximum(b[p], 1e-3) - 1, (10, 50, 90), axis=0)
                print(f'   {what:32} green {q[:, 1].round(2).tolist()}, red {q[:, 0].round(2).tolist()}, blue {q[:, 2].round(2).tolist()} in 100')


def middles(count, folder, read, key):
    from bench import Window
    w, d = Window(folder).wide, cost.given(count, read, cost.CUT)
    with np.load(pathlib.Path(count).with_suffix('.drawing.npz')) as z:
        t = z['t'][..., 1]
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    for s in key_of(key):
        (x, y), k = s['at'], s['plane']
        i, j = y // 16, x // 16
        c = t[:, i, j]
        peaks = []
        for q in np.argsort(-c):
            if c[q] >= c.max() / 4 and all(abs(q - p) >= 4 for p in peaks):
                peaks.append(int(q))
        high = [float(m.blur(np.array(w.planes[q][y - 48:y + 48, x - 48:x + 48], np.float32), 1.)[16:-16, 16:-16, 1].max()) for q in range(len(w.numbers))]
        top = int(np.argmax(high))
        near = sharp[i - 2:i + 3, j - 2:j + 3].ravel()
        light = float(d['broad'][i, j, 1])
        print(f"page {s['page']}: the middle shot is plane {k}, the cell's sharpest by green at {'its' if abs(int(c.argmax()) - k) < 2 else 'NOT its'} pair {int(c.argmax())}; t there {c.max():.1f}, light {light:.0f} steps")
        print(f'   t of the pairs from {max(k - 12, 0)} on, every second: {c[max(k - 12, 0):k + 24:2].round(1).tolist()}')
        print(f'   peaks of a quarter or more, 4 planes apart: {[(p, round(float(c[p]), 1)) for p in peaks]}')
        print(f'   the sharp shots of the 25 cells round it: {np.percentile(near, (0, 25, 50, 75, 100)).astype(int).tolist()}; in place by the neighbours: {bool(d["place"][i, j])}')
        print(f'   the brightest px within 32 px: highest in plane {top}, {top - k:+d} from the middle shot, {high[top]:.0f} steps there and {high[k]:.0f} in the middle shot, {high[top] / high[k]:.0f} times')


if __name__ == '__main__':
    dict(pages=pages, middles=middles, signed=signed)[sys.argv[1]](*sys.argv[2:])
