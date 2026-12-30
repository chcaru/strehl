"""A sheet of the places where the count says most fine red or blue is lost with too little green beside it. Every px of the scene is a square of 4 x 4. Windows are read only.

Run: python -B sheet.py <out.png> <how many> <file of count.py>=<folder of its window> [...]
A row is a place of 96 px: the merge, the sharp shot of the plane that holds the detail, the same two in that colour alone as grey. One display for each pair: both go through the same lines."""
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

SIDE, APART, ZOOM = 96, 48, 4
WHITE = np.float32([1.78, 1, 2.57])


def ranked(file):
    """[(what was lost, i, j, layer, plane, t, kept, green's t near it)] of the cells that are asked with green under 4, the most first."""
    with np.load(file) as z:
        kinds, asked, best, sharp = z['kinds'], z['why'] == 0, z['best'], z['sharp']
        kept = z['up'] / z['have']
    out = []
    for c in (0, 2):
        lost = np.sqrt(np.maximum(best[..., c], 0)) * (1 - kept[..., c])
        here = asked[..., c] & (kinds[..., c] < 3) & (asked[..., 4] if c == 2 else True)       # blue only where both tellings ask it
        out += [(float(lost[i, j]), int(i), int(j), c, int(sharp[i, j, c]), float(best[i, j, c]), float(kept[i, j, c]), int(kinds[i, j, c])) for i, j in np.argwhere(here)]
    some = []
    for a in sorted(out, reverse=True):
        if all(max(abs(a[1] - b[1]), abs(a[2] - b[2])) * m.CELL >= APART for b in some):
            some.append(a)
        if len(some) == 40:
            break
    return some


def show(a, low, high):
    v = np.clip((a - low) / max(high - low, 1e-6), 0, 1) ** (1 / 2.2)
    v = np.uint8(np.rint(255 * v))
    v = v if v.ndim == 3 else np.repeat(v[..., None], 3, 2)
    return np.repeat(np.repeat(v, ZOOM, 0), ZOOM, 1)


def main(out, many, pairs):
    from bench import Window
    places = []
    for file, folder in (p.split('=') for p in pairs):
        with np.load(file) as z:
            name = str(z['animal'])
        places += [(a, name, folder) for a in ranked(file)]
    places.sort(reverse=True)
    rows, told = [], []
    for (lost, i, j, c, k, t, kept, kind), name, folder in places[:int(many)]:
        w = Window(folder).wide
        whole, shot = w.whole, np.asarray(w.planes[k])
        y, x = (int(np.clip(v * m.CELL + m.CELL // 2 - SIDE // 2, 0, n - SIDE)) for v, n in zip((i, j), whole.shape))
        a, b = (np.float32(v[y:y + SIDE, x:x + SIDE]) for v in (whole, shot))
        colour = np.stack([a, b]) * WHITE
        top = np.percentile(colour, 99.5)
        low, high = np.percentile(np.stack([a, b])[..., c], (.5, 99.5))
        rows.append(np.hstack([np.pad(v, ((0, 12), (0, 12), (0, 0)), constant_values=40) for v in (show(a * WHITE, 0, top), show(b * WHITE, 0, top), show(a[..., c], low, high), show(b[..., c], low, high))]))
        told.append(dict(row=len(told) + 1, animal=name, colour='red' if c == 0 else 'blue', plane=k, t=round(t, 1), kept=round(kept, 3), kind=m.KINDS[kind], lost=round(lost, 2), at=[x, y]))
        print(told[-1])
    cv2.imwrite(out, np.vstack(rows)[..., ::-1])
    pathlib.Path(out).with_suffix('.json').write_text(json.dumps(told, indent=1) + '\n', 'utf-8')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
