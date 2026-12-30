"""The deck of line 1.2: the finished square beside both sharp shots.   WALK=walk-lots python -B see.py DECK KEYS   Written: DECK/hand-1 and hand-2 with a READ-ME; the keys into KEYS; a sheet for the author.

Seventeen cards: the five, six calm places and six made ones (doubles.json). The thing lies 15 to 40 px off the middle, by lot (seed 403). Made: a flat square, a soft light and a true light painted out, at 40
steps; and three weak ones, a flat square and a soft light at the height of the weakest of the five and a true thread dulled. A height is reckoned as for the five in line 1.1, whole: the light before the look, its
calm part taken off, in steps of the file, after a blur of 1 px. The deck is counted by count.py, committed before a key exists."""
import json
import sys

import cards as k_
import rests
import steps as s
from cards import cell, codes8, oval, reach, write
from count import SENSE
from steps import THINGS, W, X, Y, blur, cv2, grid, lay, mends, np, plane, square, through, up

N, WEAK, STRONG, Z = 120, 12.4, 40, 3
LOCAL, D = W.pathlib.Path('G:/strehl-work/qf-n7/local'), json.loads((W.HERE / 'doubles.json').read_text('utf-8'))['doubles']
rng = np.random.default_rng(403)
# By eye, from the finished squares of the made places: a true thread and a true point of light, px of the square of 120 px round the place
THREAD, POINT = ('blocks', [(30, 44), (35, 55), (38, 67)]), ('streak', [(35, 73, 5), (22, 80, 5), (7, 94, 5), (91, 98, 5), (107, 47, 5)])     # points: of these the one whose whole height is nearest to 40 steps and not under it


def final(b):
    q = square(b)
    return lay(lay(up[q], q, grid), q, mends)


def frame(box):
    """The square whose look is 120 px a side, the thing 15 to 40 px off its middle."""
    while True:
        r, w = rng.uniform(15, 40), rng.uniform(0, 2 * np.pi)
        x, y = box[0] + box[2] / 2 + r * np.cos(w), box[1] + box[3] / 2 + r * np.sin(w)
        b = (int(round(x)) - N // 2 + s.BOX, int(round(y)) - N // 2 + s.BOX, N - 2 * s.BOX, N - 2 * s.BOX)
        at = [box[0] - b[0] + s.BOX, box[1] - b[1] + s.BOX, box[2], box[3]]      # the box in the square
        if min(at[:2]) >= 6 and at[0] + at[2] <= N - 6 and at[1] + at[3] <= N - 6:
            return b, at


def whole(new, old, b, box, slopes):
    """The height of a change as line 1.1 has it."""
    e, x, y = rests.EDGE, box[0] - b[0] + s.OFF, box[1] - b[1] + s.OFF
    c = np.s_[max(y - e, 0):y + box[3] + e, max(x - e, 0):x + box[2] + e]
    return rests.height(rests.inner(rests.calm(new[c]) - rests.calm(old[c])), rests.inner(old[c]), slopes)


def carried(L, m8):
    """The light beside the px of m8, carried in: (its soft edge, the light)."""
    clean = 1 - np.float32(cv2.dilate(m8, np.ones((3, 3), np.uint8)))[..., None]
    return blur(m8)[..., None], cv2.GaussianBlur(L * clean, (0, 0), 4) / np.maximum(cv2.GaussianBlur(clean, (0, 0), 4), 1e-3)[..., None]


def paint(p, r):
    """How far the whole height of a point of light lies from 40 steps, over it, and the height."""
    x, y = r['box'][0] + r['box'][2] // 2 - N // 2 + p[0], r['box'][1] + r['box'][3] // 2 - N // 2 + p[1]
    box = (x - p[2], y - p[2], 2 * p[2] + 1, 2 * p[2] + 1)
    f = (x - 54, y - 54, 108, 108)
    L, m8 = final(f), np.zeros((108 + 2 * s.OFF,) * 2, np.uint8)
    cv2.circle(m8, (54 + s.OFF, 54 + s.OFF), p[2], 1, -1)
    m, beside = carried(L, m8)
    h = whole(np.float32(L + m * (beside - L)), L, f, box, s.slopes(L[43:-43, 43:-43], s.shown(f)))
    return (h - STRONG if h >= STRONG else 1e3 - h), h


def strips(some, size):
    """Three pictures side by side at full size and at three times, with a tick at every tenth."""
    small = [cv2.copyMakeBorder(v, 26, 14, 125, 125, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for _, v in some]
    large = []
    for name, v in some:
        v = cell(v, (0, 0, size, size), size, name)
        for q in range(1, 10):
            for a, b in (((5 + 36 * q, 20), (5 + 36 * q, 25)), ((5 + 36 * q, v.shape[0] - 13), (5 + 36 * q, v.shape[0] - 9)), ((0, 26 + 36 * q), (4, 26 + 36 * q)), ((v.shape[1] - 5, 26 + 36 * q), (v.shape[1] - 1, 26 + 36 * q))):
                cv2.line(v, a, b, (200, 200, 200), 1)
        large.append(v)
    return np.vstack([np.hstack(small), np.hstack(large)])


def main(deck, keys):
    some = []

    def card(what, kind, window, pair, box, b, at, light=None, high=None, sense=()):
        end = s.shown(b) if light is None else through(light, b)
        shots = [codes8(through(plane(window, b, n), b)) for n in pair]
        some.append({'pictures': [codes8(end), *shots], 'under': [], 'key': {'what': what, 'kind': kind, 'planes': list(pair), 'box': at, 'steps high': high, 'sense': list(sense)}})

    for n, (w, a, b, c, e) in THINGS.items():
        box = (a - X, c - Y, b - a + 1, e - c + 1)
        f, at = frame(box)
        card(n, 'five', w, k_.PAIRS[n], box, f, at, sense=SENSE[n])
    for k, r in enumerate(r for r in D if r['role'] == 'calm'):
        f, at = frame(r['box'])
        card(f'calm {k}', 'calm', r['window'], r['planes'], r['box'], f, at)
    made = [r for r in D if r['role'] == 'made']
    thread, point = (next(r for r in made if r['double of'] == n) for n in (THREAD[0], POINT[0]))
    rest = [r for r in made if r is not thread and r is not point]
    rest = [rest[int(k)] for k in rng.permutation(4)]
    corner = lambda r: (r['box'][0] + r['box'][2] // 2 - N // 2, r['box'][1] + r['box'][3] // 2 - N // 2)
    plan = [('flat', STRONG, rest[0]), ('light', STRONG, rest[1]), ('point', STRONG, point), ('flat', WEAK, rest[2]), ('light', WEAK, rest[3]), ('thread', None, thread)]
    for what, high, r in plan:
        x0, y0 = corner(r)
        x, y, a, b = r['box']
        if what == 'thread':
            on = np.array(THREAD[1])
            box = (x0 + int(on[:, 0].min()) - 3, y0 + int(on[:, 1].min()) - 3, int(np.ptp(on[:, 0])) + 7, int(np.ptp(on[:, 1])) + 7)
        elif what == 'point':
            u, v, q = min(POINT[1], key=lambda p: paint(p, r)[0])
            print('points of light, whole:', [(p, round(paint(p, r)[1], 1)) for p in POINT[1]])
            box = (x0 + u - q, y0 + v - q, 2 * q + 1, 2 * q + 1)
        else:
            w = 10 if what == 'flat' else 16
            box = (x + a // 2 - w // 2, y + b // 2 - w // 2, w, w)
        f, at = frame(box)
        L = final(f)
        k = s.slopes(L[43:-43, 43:-43], s.shown(f))
        i, j = box[1] - f[1] + s.OFF, box[0] - f[0] + s.OFF
        m = np.zeros(L.shape[:2], np.float32)
        if what == 'flat':
            m[i:i + 10, j:j + 10] = 1
            m = cv2.GaussianBlur(m, (0, 0), .7)[..., None]
            put = lambda t: (np.cbrt(np.maximum(L, 0)) + m * t * STRONG / k) ** 3
        elif what == 'light':                                                   # its form is that of a true light of the picture, by line 2.5's hand
            z, (u, v, q) = k_.A['line 2.5'][9]['box'], k_.SOFT[9]
            src = final((z[0] + z[2] // 2 - 60 + u - 8, z[1] + z[3] // 2 - 60 + v - 8, 16, 16))[s.OFF - 8:-s.OFF + 8, s.OFF - 8:-s.OFF + 8]
            g = np.cbrt(np.maximum(src, 0))
            o = oval((32, 32), (8, 8, 16, 16), (0, 0), 2)
            g = blur(np.maximum(g - np.quantile(g[o > .5], .1, axis=0), 0)) * o[..., None]
            m = np.zeros(L.shape, np.float32)
            m[i - 8:i + 24, j - 8:j + 24] = g / g.max()
            put = lambda t: (np.cbrt(np.maximum(L, 0)) + m * t * STRONG / k) ** 3
        else:
            m8 = np.zeros(L.shape[:2], np.uint8)
            if what == 'thread':
                cv2.polylines(m8, [(on + (x0 - f[0] + s.OFF, y0 - f[1] + s.OFF)).astype(np.int32)], False, 1, 5)
            else:
                cv2.circle(m8, (j + box[2] // 2, i + box[3] // 2), box[2] // 2, 1, -1)
            m, round_it = carried(L, m8)
            put = lambda t: L + m * min(t, 1) * (round_it - L)
        stands = lambda t: whole(np.float32(put(t)), L, f, box, k)
        full = stands(1)
        if what == 'thread':
            t = 1 if full <= 61 else reach(stands, 61)
        else:
            if what == 'point' and full < high:
                sys.exit(f'that point of light stands at {full:.1f} steps only')
            t = 1 if what == 'point' else reach(stands, high)                      # painted out is gone, not dimmed
        print(what, r['double of'], 'planes', r['planes'], 'strength', round(t, 2), 'stands at', round(stands(t), 1), 'steps; through the look, the mean of its colours', round(k_.height(through(np.float32(put(t)), f), s.shown(f), (0, 0, 100, 100), N, grey=True), 1), flush=True)
        card(f'{what} {"strong" if high == STRONG else "weak"}', 'strong' if high == STRONG else 'weak', r['window'], r['planes'], box, f, at, np.float32(put(t)), round(stands(t), 1),
             ('missing', 'other colour') if what in ('point', 'thread') else ('more', 'other colour'))

    def pages(c, labels, lot):
        two = [1, 2] if lot.integers(2) else [2, 1]
        show = [('SHOT 1', c['pictures'][two[0]]), ('SHOT 2', c['pictures'][two[1]])]
        show.insert(int(lot.integers(3)), ('FINISHED', c['pictures'][0]))
        return [strips(show, N)]

    readme = """17 cards, card-1 to card-17. Each card shows one small piece of the back of a beetle three times: FINISHED is a finished picture, SHOT 1 and SHOT 2 are single shots of the same place. Above at full size, below at three times.
The finished picture was made from many shots. SHOT 1 and SHOT 2 are those that are sharp there.

One question for each card:
What does the finished picture have that neither shot has, and what do both shots have that it lacks or shows in another colour? For each: where, in words and in tenths of the square; what; plain or faint at full size; seen only at 3 times. Or: nothing. A shot is noisier and is out of focus in part: that is no answer. The finished picture may be a little crisper and has less grain. That is no answer.

Tenths of the square: x runs from 0 at the left to 10 at the right, y from 0 at the top to 10 at the bottom. The small ticks round the large pictures stand at the tenths.
Look at every card by eye. "Nothing" is a full answer, an empty list. Take it where it is true.
Write the answers to a file. "is" is one of "more" (the finished picture has it, neither shot), "missing" (both shots have it, the finished picture lacks it or has it weaker) and "other colour"; "seen" is one of "plain", "faint" and "only at 3 times":
{"1": [{"x": 3.5, "y": 6, "is": "more", "what": "a small dark bar", "where": "left of the yellow patch", "seen": "faint"}], "2": [], ...}
"""
    for hand in (1, 2):
        write(deck, keys, hand, pages, some, lambda lot, n: [], readme, 'see')
    rows = []
    for c in some:
        if c['key']['kind'] in ('strong', 'weak'):
            v = [cell(p, (0, 0, N, N), N, n) for p, n in zip(c['pictures'], ('FINISHED', 'shot', 'shot'))]
            cv2.putText(v[0], c['key']['what'], (130, 19), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1)
            x, y, a, b = c['key']['box']
            cv2.line(v[0], (5 + Z * x, 20), (5 + Z * (x + a), 20), (0, 255, 0), 3)
            cv2.line(v[0], (2, 26 + Z * y), (2, 26 + Z * (y + b)), (0, 255, 0), 3)
            rows.append(np.hstack(v))
    for n in (0, 1):
        cv2.imwrite(str(LOCAL / f'sheets/see-{n}.png'), np.vstack(rows[3 * n:3 * n + 3])[..., ::-1])


if __name__ == '__main__':
    main(*sys.argv[1:])
