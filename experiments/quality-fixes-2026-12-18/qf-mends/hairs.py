"""Hairs that the planes hold and the merge of the newer final lost: python -B hairs.py <one|two|three>

`lost` names points first; a lost hair stands far down its list. So lines are asked for by themselves: over 27 px each of three thirds must stand over
both sides, which a point of light does not do; two planes that follow each other must both have it, and ten planes away it must be gone. The rim of a glint's blurred
disc does all that too, and the first form of this named little else. A hair is grey and a glint of this beetle is green, so only grey lines are named."""
from setup import *                                                             # noqa: F403
from bench.drawing import _blur
from mend import picture

LONG, SIDE, TURNS, MOST, GREY = 27, 4.5, 12, 36, .5                            # GREY: the least of the three colours over the most, at least


def kernels():
    """Of each turn: the mean over a third of the line, and where the thirds and their two sides lie, in whole px."""
    i, j = (v - 6. for v in np.mgrid[:13, :13])
    for t in np.arange(TURNS) * np.pi / TURNS:
        p = ((np.abs(j * np.cos(t) + i * np.sin(t)) <= LONG / 6) & (np.abs(-j * np.sin(t) + i * np.cos(t)) <= .9)).astype(np.float32)
        at = lambda along, off: (int(round(along * np.sin(t) + off * np.cos(t))), int(round(along * np.cos(t) - off * np.sin(t))))
        yield p / p.sum(), [[at(third * LONG / 3, off) for off in (0, -SIDE, SIDE)] for third in (-1, 0, 1)]


KERNELS, R = list(kernels()), 20


def height(g, turn=None):
    """How far the weakest third of the best line through each px stands over the higher of its sides, and its turn."""
    best, which = np.full(g.shape, -np.inf, np.float32), np.zeros(g.shape, np.int8)
    for n, (p, three) in enumerate(KERNELS):
        v = cv2.copyMakeBorder(cv2.filter2D(g, -1, p), R, R, R, R, cv2.BORDER_REPLICATE)
        at = lambda a: v[R + a[0]:R + a[0] + g.shape[0], R + a[1]:R + a[1] + g.shape[1]]
        low = np.full(g.shape, np.inf, np.float32)
        for mid, a, b in three:
            np.minimum(low, at(mid) - np.maximum(at(a), at(b)), out=low)
        m = (low > best) if turn is None else (turn == n)
        best[m], which[m] = low[m], n
    return best, which


if __name__ == '__main__':
    name = sys.argv[1]
    w, inner = opened(name), opened(name, 480)
    (x0, y0), (x1, y1) = w.where(0, 0), inner.where(0, 0)
    v = base(name)[y1 - y0:y1 - y0 + inner.shape[0], x1 - x0:x1 - x0 + inner.shape[1]]
    bend = lambda a: np.ascontiguousarray(np.sqrt(np.maximum(a, 0) + 4.5), np.float32)      # the root of the light: grain is alike everywhere
    n = len(w.numbers)
    H, grey = {}, np.zeros(inner.shape, np.float32)
    top, plane, turn = np.full(inner.shape, -np.inf, np.float32), np.zeros(inner.shape, np.int16), np.zeros(inner.shape, np.int8)
    for k in range(0, n):
        light, spread = inner._both(k)
        g = bend(light[..., 1])
        h, t = height(g)
        h /= np.sqrt(_blur(spread, 3.)) / (2 * _blur(g, 3.))                    # over the noise of one px
        if k:
            both = np.minimum(h, last)
            m = both > top
            top[m], plane[m], turn[m] = both[m], k - 1, t[m]
            soft = np.stack([_blur(np.ascontiguousarray(light[..., c]), 1.) for c in range(3)], 2)
            grey[m] = (soft.min(2) / np.maximum(soft.max(2), 1))[m]
        last = h
        H[k] = h[::4, ::4].astype(np.float32)
    m, _ = height(bend(v[..., 1]), turn)
    grain = np.sqrt(_blur(spread, 3.)) / (2 * _blur(bend(v[..., 1]), 3.))
    kept = m / grain / np.maximum(top, 1e-6)
    a, b = np.indices(top.shape, sparse=True)
    far = np.zeros(top.shape, bool)
    s = np.stack([H[k] for k in range(n)])
    i, j = np.indices(s.shape[1:])
    p = plane[::4, ::4]
    away = np.maximum(s[np.clip(p - 10, 0, n - 1), i, j], s[np.clip(p + 10, 0, n - 1), i, j])
    away = cv2.resize(away, top.shape[::-1], interpolation=cv2.INTER_NEAREST)
    np.savez(OUT / f'hairs-{name}.npz', top=top, plane=plane, turn=turn, kept=kept, away=away, grey=grey, at=(x1, y1))
    score = np.where((grey >= GREY) & (top > 4) & (kept < .5) & (away < top / 2), top * (1 - np.maximum(kept, 0)), 0)
    score[:20], score[-20:], score[:, :20], score[:, -20:] = 0, 0, 0, 0
    print(name, 'px on a grey line that was lost', int((score > 0).sum()), 'of', int(((top > 4) & (grey >= GREY)).sum()), 'on a grey line', flush=True)
    rows, left = [], score.copy()
    while len(rows) < MOST and left.max() > 0:
        i, j = np.unravel_index(int(left.argmax()), left.shape)
        left[max(i - 30, 0):i + 31, max(j - 30, 0):j + 31] = 0
        rows.append({'x': int(j + x1), 'y': int(i + y1), 'plane': int(w.numbers[plane[i, j]]), 'turn': int(turn[i, j]) * 180 // TURNS, 'height': round(float(top[i, j]), 1), 'kept': round(float(kept[i, j]), 2)})
        print(rows[-1], flush=True)
    (OUT / f'hairs-{name}.json').write_text(json.dumps(rows))
    page, h = [], 48
    for r in rows:
        i, j = r['y'] - y0, r['x'] - x0
        c = np.s_[i - h:i + h, j - h:j + h]
        some = [np.asarray(w.planes[w.numbers.index(r['plane'])][c]), base(name)[c]]
        white = float(np.percentile(some[0].max(-1), 99)) + 1
        t = np.hstack([picture(a, white, 3) for a in some])
        t = np.pad(t, ((18, 2), (0, 6), (0, 0)))
        cv2.putText(t, f'{r["x"]},{r["y"]} plane {r["plane"]} turn {r["turn"]} height {r["height"]} kept {r["kept"]}', (3, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA)
        page.append(t)
    page += [page[0] * 0] * (-len(page) % 3) if page else []
    for at in range(0, len(page), 12):
        cv2.imwrite(str(OUT / f'hairs-{name}-{at // 12}.png'), np.vstack([np.hstack(page[k:k + 3]) for k in range(at, min(at + 12, len(page)), 3)])[..., ::-1])
