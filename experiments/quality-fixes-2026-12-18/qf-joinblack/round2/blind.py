"""The review's 28 blind places again (its key names the places), with round 2 in: today, round 1 and round 2 in an order kept in a key that is not read before the answers are written.
    python -B blind.py make <light of round 2: .npy or engine:two> | tell <answers.json>
answers.json: for each place [best, worst] of A, B, C, or null where they are alike. Written to G:/strehl-work/qf-joinblack/eye/blind2-*.png."""
import cv2

from merge import *
from mine import guard
import win

guard(6)
OUT = G / 'eye'
KEY = OUT / 'blind2-key.json'
M = np.array([[18.3, -2.05, -.32], [-2.16, 11.12, -2.68], [-3.46, -8.2, 24.77]]) * 1e-5


def show(v, gain):
    v = np.maximum(v @ M, 0) * gain
    return (255 * np.clip(v / (1 + v * .35) * 1.35, 0, 1) ** (1 / 2.2)).astype('u1')


def laid(v):
    a = np.empty((2 * v.shape[1], 2 * v.shape[2], 3), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        a[dy::2, dx::2, c] = p
    return a


if sys.argv[1] == 'make':
    r = np.random.default_rng(58)
    A = {'today': laid(engine('today')), 'round 1': laid(engine('mend')), 'round 2': laid(engine(sys.argv[2][7:]) if sys.argv[2].startswith('engine:') else np.load(sys.argv[2]))}
    key, rows = [], []
    for k, (what, x, y, *_) in enumerate(json.load(open(HERE.parents[2] / 'reviews/qf-joinblack/blind-key.json'))):
        a, b = x - CORNER[0], 2 * win.w - 1 - (y - CORNER[1])
        cut = {n: v[a - 40:a + 40, b - 40:b + 40] for n, v in A.items()}
        top = .8 / max(np.percentile(np.maximum(cut['today'] @ M, 0), 90 if what == 'glint' else 93), .004)
        order = [list(A)[i] for i in r.permutation(3)]
        key.append([what, x, y, *order])
        half = [np.hstack([z for n in order for z in (np.rot90(show(cut[n], g)).repeat(3, 0).repeat(3, 1), np.full((240, 6, 3), 90, 'u1'))]) for g in ((top, top / 5) if what == 'glint' else (top,))]
        im = np.hstack(half).copy()
        cv2.putText(im, '%d %s  A B C%s' % (k + 1, what, ' | darker' if len(half) > 1 else ''), (6, 16), 0, .5, (255, 255, 0), 1)
        rows.append(im)
    json.dump(key, open(KEY, 'w'))
    for name, some in (('1', rows[:6]), ('2', rows[6:12])):
        cv2.imwrite(str(OUT / ('blind2-%s.png' % name)), np.vstack(some)[..., ::-1])
    rest = rows[12:]
    for s in range(0, 16, 8):
        cv2.imwrite(str(OUT / ('blind2-%d.png' % (3 + s // 8))), np.vstack([np.hstack(rest[i:i + 2]) for i in range(s, s + 8, 2)])[..., ::-1])
else:
    key, said, best, worst = json.load(open(KEY)), json.load(open(sys.argv[2])), {}, {}
    for (what, x, y, *order), a in zip(key, said):
        words = 'alike'
        if a:
            b, w = (order['ABC'.index(c)] for c in a)
            best[b], worst[w], words = best.get(b, 0) + 1, worst.get(w, 0) + 1, 'best %s, worst %s' % (b, w)
        print(what, x, y, words)
    print('best', best, 'worst', worst, 'alike', sum(a is None for a in said))
