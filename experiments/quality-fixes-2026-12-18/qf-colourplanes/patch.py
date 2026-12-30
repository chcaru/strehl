"""What the dragonfly's patch is in the picture: the window's own merge, today's fold of the same recipe, and sharp shots, side by side. For the record, and for no reader. Nothing is folded and nothing is judged.

Run: python -B patch.py <folder of the window> <fold in its own recipe> <count file> <cost.py's reading> <master, for its colours> <new folder>

The patch: cells whose broad light parts by 2 in 100 or more between the two merges, joined over gaps of 3 cells; the largest such place. Told: where it lies in the picture, how many cells, which merge stands nearer to the
sharp shot in `kept` and in broad light, which planes are sharp there against the cells round it, and how many of the window's planes part. Pictures: an overview of the window at an eighth with the patch's box; the box at half
size, three beside each other; and the four squares of 300 px in which the two part most, at native size, the sharp shot of the square's middle cell in the middle. Plain light: +1.02 stops, the curve of sRGB.
WHAT IT CANNOT TELL: whether two programs merge the patch differently or the kept planes are not, there, what the whole render merged. The window's merge was cut from a render of the whole stack."""
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import cost
import dragonfly
import measure as m


def main(folder, file, count, read, master, to):
    from bench import Window
    to, w, d = pathlib.Path(to), Window(folder).wide, cost.given(count, read, cost.CUT)
    to.mkdir(parents=True)
    whole, now = np.array(w.whole, np.float32, order='C'), cost.folds(w, (file,))[0]
    a, b = cost.Merge(whole, d), cost.Merge(now, d)
    e = np.abs(b.broad / np.maximum(a.broad, 1e-3) - 1).max(2)
    n, which, stat, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(np.uint8(e >= .02), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), connectivity=8)
    q = 1 + int(stat[1:, 4].argmax())
    x, y, wide, high = (int(v) * 16 for v in stat[q, :4])
    here, (x0, y0) = (which == q) & (e >= .02), w.where(0, 0)
    base = d['place'] & d['inner'] & d['asked'] & here
    print(f'{n - 1} places; the largest: {int(here.sum())} cells, a box of {wide} x {high} px at {x},{y} of the window, {x0 + x},{y0 + y} of the picture; cells over 2 in 100 outside it {int((e >= .02).sum() - here.sum())}')
    print(f'   strong cells in it {(base & (d["best"] >= 16)).sum()}: kept, all together, the window {(a.kept * d["have"])[base].sum() / d["have"][base].sum():.3f}, today {(b.kept * d["have"])[base].sum() / d["have"][base].sum():.3f}; better by .1 today, worse: {cost.worse(a, b, base)[1:]}')
    far = [np.abs(v.broad / np.maximum(d['broad'], 1e-3) - 1).max(2)[base] for v in (a, b)]
    print(f'   broad light from the sharp shot at 50, 90 in 100: the window {(100 * np.percentile(far[0], (50, 90))).round(1).tolist()}, today {(100 * np.percentile(far[1], (50, 90))).round(1).tolist()} in 100; brighter today in {(b.broad[..., 1] > a.broad[..., 1])[base].sum()} of {base.sum()}')
    sharp = np.load(count)['sharp'][..., 1].astype(int)
    print(f'   sharp planes in it at 0, 10, 50, 90, 100: {np.percentile(sharp[base], (0, 10, 50, 90, 100)).astype(int).tolist()}; in all of the window {np.percentile(sharp[d["place"] & d["asked"]], (0, 10, 50, 90, 100)).astype(int).tolist()}')
    colour = dragonfly.crops(w, (master, master))[1]
    show = lambda v: dragonfly.shown(np.asarray(v, np.float32) @ colour)

    def save(name, v):
        assert max(v.shape) <= 1900, v.shape
        (to / name).write_bytes(cv2.imencode('.jpg', v[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes())
    small = cv2.resize(show(whole), None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)
    cv2.rectangle(small, (x // 8, y // 8), ((x + wide) // 8, (y + high) // 8), (255, 255, 255), 1)
    save('1-the-window.jpg', small)
    mid = int(np.median(sharp[base]))
    box, part = np.s_[y:y + high, x:x + wide], min(.5, 1880 / high, 1880 / (3 * wide + 24))
    three = [np.pad(cv2.resize(show(v[box]), None, fx=part, fy=part, interpolation=cv2.INTER_AREA), ((0, 0), (0, 8), (0, 0)), constant_values=40) for v in (whole, np.asarray(w.planes[mid]), now)]
    save('2-the-patch.jpg', np.hstack(three))
    print(f'   2-the-patch: the window\'s merge, plane {mid}, today\'s fold; {part:.2f} of native size')
    left, some = np.where(base, e, 0), []
    while len(some) < 4 and left.max() > 0:
        i, j = np.unravel_index(left.argmax(), left.shape)
        some.append((i, j))
        left[max(i - 19, 0):i + 20, max(j - 19, 0):j + 20] = 0
    for n, (i, j) in enumerate(some, 1):
        cy, cx = (int(np.clip(16 * v + 8 - 150, 0, s - 300)) for v, s in zip((i, j), w.shape))
        cut = np.s_[cy:cy + 300, cx:cx + 300]
        save(f'3-square-{n}.jpg', np.hstack([np.pad(show(v[cut]), ((0, 0), (0, 8), (0, 0)), constant_values=40) for v in (whole, np.asarray(w.planes[sharp[i, j]]), now)]))
        print(f'   3-square-{n}: at {x0 + cx + 150},{y0 + cy + 150} of the picture, plane {sharp[i, j]} in the middle; the marked cell: light {d["broad"][i, j, 1]:.0f} in the shot, {a.broad[i, j, 1]:.0f} in the window\'s merge, {b.broad[i, j, 1]:.0f} today; kept {a.kept[i, j]:.2f} and {b.kept[i, j]:.2f}')


if __name__ == '__main__':
    main(*sys.argv[1:])
