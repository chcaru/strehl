"""Before the lines of qf-r3 are fixed: what its speck finder, its bars for a hand and its ruler would do. My own lines; no state of the merge is read.   python -B before.py finder | alone | broad | control | hands | mine | ruler"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import contextlib
import io
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-lines-E-read\scripts')
G = 'G:/strehl-work/'
SHEETS = [('1-blocks', 4063, 4799), ('2-ribs', 4108, 4590), ('3-strokes', 2230, 2998), ('4-specks', 2209, 3070), ('5-slab', 2317, 2384), ('6-beads', 4396, 4188)]
yy, xx = np.mgrid[-7:8, -7:8]
RING = np.uint8((np.hypot(yy, xx) >= 4) & (np.hypot(yy, xx) <= 7))


def heights(v):
    """Of a picture in steps: at every px the light after a blur of .7 px less the middle of the ring 4 to 7 px off, for each colour."""
    b = np.dstack([cv2.GaussianBlur(np.float32(v[..., q]), (0, 0), .7) for q in range(v.shape[2])])
    p = np.pad(b, ((7, 7), (7, 7), (0, 0)), mode='reflect')
    i, j = np.nonzero(RING)
    ring = np.median(np.stack([p[a:a + b.shape[0], c:c + b.shape[1]] for a, c in zip(i, j)]), 0)
    return b, b - ring


def tops(v, floor, broad=False):
    """Tops of 3 x 3 px that stand `floor` or more in their strongest colour, 10 or more in a second, and are at most 7 px wide at half height."""
    b, h = heights(v)
    best = h.max(-1)
    top = (best == cv2.dilate(best, np.ones((3, 3), np.uint8))) & (best >= floor) & (np.sort(h, -1)[..., -2] >= 10)
    out = []
    for i, j in np.argwhere(top):
        if min(i, j) < 12 or i >= v.shape[0] - 12 or j >= v.shape[1] - 12:
            continue
        q = int(h[i, j].argmax())
        n, lab = cv2.connectedComponents(np.uint8(h[i - 6:i + 7, j - 6:j + 7, q] >= h[i, j, q] / 2))
        w = np.argwhere(lab == lab[6, 6])
        if (np.ptp(w, 0).max() + 1 > 7) == broad:
            out.append((i, j, float(best[i, j]), q))
    return out, h


def panes(name):
    """The finished square and the two shots of a sheet, at full size, wherever the row stands on it: the row whose first square is found again at three times below."""
    s = np.array(Image.open(f'{G}qf-n7/for-the-owner/{name}.png').convert('RGB'))
    t = next(t for t in range(60, 600) for u in range(t + 210, t + 330) if (s[t + 40, 12:212] == s[u + 121, 24:624:3]).all() and (s[t:t + 200, 12:212] == s[u + 1:u + 601:3, 25:625:3]).all() and s[t, 12:212].std() > 5)
    return [s[t:t + 200, 12 + 212 * k:212 + 212 * k] for k in range(3)]


def pairs(A, B, shift=(0, 0)):
    return [(a, b) for a in A for b in B if np.hypot(a[0] - b[0] - shift[0], a[1] - b[1] - shift[1]) <= 1.5]


def finder():
    """On the shots of the six sheets, after the look: true pairs, pairs of a shot moved by 9 px, and what the file keeps of them."""
    for floor in (15, 20, 30, 40):
        true, moved, said = 0, [], []
        for name, x, y in SHEETS:
            F, A, B = panes(name)
            (ta, _), (tb, _), (_, hf) = tops(A, floor), tops(B, floor), tops(F, floor)
            P = pairs(ta, tb)
            true += len(P)
            moved += [np.mean([len(pairs(ta, tb, d)) for d in ((9, 0), (-9, 0), (0, 9), (0, -9))])]
            if floor in (15, 30):
                box = [(a, b) for a, b in P if abs(a[0] - 100) <= 14 and abs(a[1] - 100) <= 14]
                keep = lambda a: round(float(hf[a[0] - 1:a[0] + 2, a[1] - 1:a[1] + 2, a[3]].max()), 0)
                said.append((name, len(P), 'lost', sum(keep(a) < min(a[2], b[2]) / 2 for a, b in P), '| between the ticks', [(a[1] + x - 100, a[0] + y - 100, round(a[2]), round(b[2]), keep(a)) for a, b in box]))
        print('floor', floor, 'pairs', true, 'moved by 9 px, mean', round(sum(moved), 1))
        for v in said:
            print('   ', *v)
    # and in sensor light, on the kept windows: the pair, a pair 30 planes off where nothing is sharp, and the two planes next to the pair as a state that nobody touched
    import bench
    for wn, folder in (('one', 'scarab'), ('two', '300be2a2eb35247acef07706')):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            w = bench.window(G + 'tb3-window/store3/' + folder).wide
        x0, y0 = w.where(0, 0)
        for name, x, y, p in [(n, x, y, p) for (n, x, y), p, k in zip(SHEETS, (143, 141, 124, 124, 112, 130), ('one', 'one', 'two', 'two', 'two', 'one')) if k == wn]:
            i, j = y + 81 - y0, x - 144 - x0
            c = lambda q: 12 * np.sqrt(np.maximum(np.array(w.planes[w.numbers.index(q)][i:i + 200, j:j + 200], np.float32), 0) + 4.5) / 12
            pic = {q: c(q) for q in (p - 1, p, p + 1, p + 2)}
            noise = np.median(np.abs(heights(pic[p] - pic[p + 1])[1].max(-1))) / .6745
            out = []
            for k in (3, 5, 8):
                scale = 30 / (k * noise)                                         # so that the floor of 30 stands at k times the grain
                ta, tb = tops(pic[p] * scale, 30)[0], tops(pic[p + 1] * scale, 30)[0]
                P = pairs(ta, tb)
                hs = heights((pic[p - 1] + pic[p + 2]) / 2 * scale)[1]
                gone = sum(hs[a[0] - 1:a[0] + 2, a[1] - 1:a[1] + 2, a[3]].max() < min(a[2], b[2]) / 2 for a, b in P)
                far = []
                for o in (-30, 30):
                    if p + o in w.numbers and p + o + 1 in w.numbers:
                        far.append(len(pairs(tops(c(p + o) * scale, 30)[0], tops(c(p + o + 1) * scale, 30)[0])))
                out.append((k, 'pairs', len(P), 'half lost in the mean of the two planes beside them', gone, 'pairs 30 planes off', far))
            print(name, *out, sep='\n    ')


STATES = 5                                                                      # shot, shot, bare, restored, file
TRUTH = {'held': (1, 1, 1, 1, 1), 'v0': (1, 1, 0, 0, 0), 'v1': (1, 1, 1, 0, 0), 'v2': (1, 1, 1, 1, 0), 'm0': (0, 0, 1, 1, 1), 'm1': (0, 0, 0, 1, 1), 'far': (0, 0, 1, 1, 1), 'skin': (0,) * 5}
MADE = ['held'] * 4 + ['v0'] * 2 + ['v1'] * 2 + ['v2'] * 2 + ['m0'] * 2 + ['m1'] * 2 + ['far'] * 3 + ['skin'] * 3


def broad():
    """The hole of the finder: lights of 30 steps in both shots that it refuses because they run into the drawing beside them. How many, and how many of either kind the file keeps under a quarter or a half of."""
    n = {}
    for name, x, y in SHEETS:
        F, A, B = panes(name)
        hf = heights(F)[1]
        for kind in (False, True):
            P = pairs(tops(A, 30, kind)[0], tops(B, 30, kind)[0])
            left = [hf[a[0] - 1:a[0] + 2, a[1] - 1:a[1] + 2, a[3]].max() / min(a[2], b[2]) for a, b in P]
            n.setdefault(kind, []).append((len(P), sum(v < .5 for v in left), sum(v < .25 for v in left)))
    for kind, v in n.items():
        print('run into others' if kind else 'free', 'six squares: found, under a half, under a quarter', v, 'in all', np.sum(v, 0).tolist())


def alone():
    """The two lost specks of places 4 and 6 by the rule for a speck that stands alone: every other light of 20 steps within 14 px, of any width, in each shot; and how far the ring 4 to 7 px off spreads, 10th to 90th in 100."""
    for name, x, y, at in (('4-specks', 2209, 3070, (2211, 3076)), ('6-beads', 4396, 4188, (4405, 4192))):
        F, *shots = panes(name)
        j, i = at[0] - x + 100, at[1] - y + 100
        for n, v in (('file', F), ('shot 1', shots[0]), ('shot 2', shots[1])):
            b, h = heights(v)
            best = h.max(-1)
            q = int(h[i - 1:i + 2, j - 1:j + 2].max((0, 1)).argmax())
            top = np.argwhere((best == cv2.dilate(best, np.ones((3, 3), np.uint8))) & (best >= 20))
            near = sorted((round(float(np.hypot(a - i, c - j)), 1), int(c - j), int(a - i), round(float(best[a, c]))) for a, c in top if 1.5 < np.hypot(a - i, c - j) <= 14)
            ring = b[i - 7:i + 8, j - 7:j + 8][RING > 0]
            print(name, at, n, 'height', round(float(h[i - 1:i + 2, j - 1:j + 2, q].max())), 'RGB'[q], '| ring, 10th to 90th, by colour', np.round(np.subtract(*np.percentile(ring, [90, 10], axis=0))).tolist(), '| other lights: px off, x, y, steps', near)


def control():
    """The author's kept lists: only the control, the mean of the two planes beside the pair. How much of it counts as lost by the rule that draws the lot."""
    import json
    some = [p for n in ('one', 'two') for p in json.load(open(f'{G}qf-r3/local/specks-{n}.json'))['specks']]
    some = [p for p in some if max(p['beside, before'], p['beside, after']) >= min(p['shots']) / 2]
    left = np.array([p['mean of the two beside'] / min(p['shots']) for p in some])
    print(len(some), 'specks; in the control under a half', int((left < .5).sum()), 'under a quarter', int((left < .25).sum()))
    draw = [p for p in some if p['file'] / min(p['shots']) < .25]
    both = sum(p['mean of the two beside'] / min(p['shots']) < .5 for p in draw)
    at = np.array([p['at'] for p in draw])
    free = []
    for q in at:
        if all(np.hypot(*(q - r)) >= 120 for r in free):
            free.append(q)
    print('to draw from: the file keeps under a quarter', len(draw), 'of them weak in the control too', both, '; apart by 120 px or more', len(free))


def hands():
    """Words: 1 there, .5 weaker, 0 not there, -1 cannot tell. The page's bars, and looser ones, on a true reader who slips and on hands that must fail."""
    rng = np.random.default_rng(1)
    word = lambda v: v if v < .5 else 1

    def step(a):
        """The page's rule on one card: the step of a loss or of a coming in, or None."""
        a = [word(v) for v in a]
        if -1 in a or a[0] != a[1]:
            return None
        if a[2:] == [a[0]] * 3:
            return 'none'
        for k in (2, 3, 4):
            if all(v == a[0] for v in a[:k]) and all(v == 1 - a[0] for v in a[k:]):
                return k
        return None

    def counts(ans, rest, bars):
        held, steps, bare, same = bars
        ok = lambda t, a: [word(v) for v in a] == list(TRUTH[t])
        got = {g: 0 for g in ('held', 'steps', 'bare')}
        for t, a in zip(MADE, ans):
            g = 'held' if t == 'held' else 'steps' if t[0] in 'vm' else 'bare'
            got[g] += (step(a) == step(TRUTH[t])) if g == 'steps' else ok(t, a)
        off = sum(a[3] != a[4] for a in rest) + sum(a[3] != a[4] for t, a in zip(MADE, ans) if t != 'v2')
        return got['held'] >= held and got['steps'] >= steps and got['bare'] >= bare and off <= same

    def slip(t, p):
        return [v if rng.random() > p else rng.choice([q for q in (1, .5, 0, -1) if q != v]) for v in t]

    real = [(1, 1, 0, 0, 0)] * 10 + [(1, 1, 1, .5, .5)] * 4 + [(0, 0, 1, 1, 1)] * 8
    bars = {'the page: 3 of 4, 8 of 10, 5 of 6, 2 off': (3, 8, 5, 2), 'less: 3, 7, 4, no bar on the same picture': (3, 7, 4, 99), '3, 6, 4, 5 off': (3, 6, 4, 5), '2, 6, 4, 6 off': (2, 6, 4, 6)}
    look = {'a true reader, a slip at 1 word in 20': lambda t: slip(t, .05), '1 in 40': lambda t: slip(t, .025), '1 in 10': lambda t: slip(t, .1), 'each word by lot': lambda t: list(rng.choice([1, .5, 0, -1], 5)),
            'there in the two with grain': lambda t: [1, 1, 0, 0, 0], 'there in the three smooth': lambda t: [0, 0, 1, 1, 1], 'there everywhere': lambda t: [1] * 5,
            'one of the possible steps by lot': lambda t: [[1, 1, 1, 1, 1], [1, 1, 0, 0, 0], [1, 1, 1, 0, 0], [1, 1, 1, 1, 0]][rng.integers(4)] if t[0] else [[0] * 5, [0, 0, 1, 1, 1], [0, 0, 0, 1, 1], [0, 0, 0, 0, 1]][rng.integers(4)],
            'right on every shot and by lot there or not in the three': lambda t: [*t[:2], *rng.choice([0, 1], 3)],
            'right, but half of the vanished-late ones called gone from the first': lambda t: [1, 1, 0, 0, 0] if t in ((1, 1, 1, 0, 0), (1, 1, 1, 1, 0)) and rng.random() < .5 else slip(t, .02)}
    for n, b in bars.items():
        print(n)
        for h, f in look.items():
            N = 4000
            print('   ', h, round(100 * sum(counts([f(TRUTH[t]) for t in MADE], [f(t) for t in real], b) for _ in range(N)) / N, 1), 'in 100')


def mine():
    """The deck and the bars that the paper proposes, on the same hands. Every made card is right only if its whole pattern is right, there and weaker alike."""
    rng = np.random.default_rng(2)
    word = lambda v: v if v < .5 else 1
    still = [(1,) * 5] * 6 + [(0,) * 5] * 4                                     # held specks 4, a mark that both shots have 2; skin asked for a light 2, for an olive patch 2
    moved = [(1, 1, 0, 0, 0)] * 2 + [(1, 1, 1, 0, 0)] * 3 + [(1, 1, 1, 1, 0)] * 3 + [(0, 0, 1, 1, 1)] * 2 + [(0, 0, 0, 1, 1)] * 2
    real = [(1, 1, 0, 0, 0)] * 10 + [(1, 1, 1, 0, 0)] * 4 + [(0, 0, 1, 1, 1)] * 10
    slip = lambda t, p: [v if rng.random() > p else rng.choice([q for q in (1, .5, 0, -1) if q != v]) for v in t]
    early = lambda t: (1, 1, 0, 0, 0) if t in moved[2:8] else t
    steps = {1: [(1, 1, 0, 0, 0), (1, 1, 1, 0, 0), (1, 1, 1, 1, 0), (1,) * 5], 0: [(0, 0, 1, 1, 1), (0, 0, 0, 1, 1), (0, 0, 0, 0, 1), (0,) * 5]}
    look = {**{f'a true reader who slips at {round(100 * p, 1)} words in 100': lambda t, p=p: slip(t, p) for p in (.025, .05, .1)}, 'by lot, each word': lambda t: list(rng.choice([1, .5, 0, -1], 5)),
            'there in the two with grain': lambda t: [1, 1, 0, 0, 0], 'there in the three smooth': lambda t: [0, 0, 1, 1, 1], 'a light is in the shots alone, a mark in the others alone': lambda t: [1, 1, 0, 0, 0] if t[0] else [0, 0, 1, 1, 1],
            'right on the shots, a step by lot': lambda t: list(steps[t[0]][rng.integers(4)]), 'calls every late loss early': lambda t: slip(early(t), .02), 'calls half of the late losses early': lambda t: slip(early(t) if rng.random() < .5 else t, .02)}
    for bars in ((7, 8, 1, 4), (7, 7, 1, 5), (6, 7, 1, 6)):
        print('unchanging', bars[0], 'of 10, changing', bars[1], 'of 12, late called early at most', bars[2], 'of 6, same picture otherwise at most', bars[3])
        for h, f in look.items():
            n = 0
            for _ in range(5000):
                S, M, Q = ([[word(v) for v in f(t)] for t in g] for g in (still, moved, real))
                n += (sum(a == list(t) for a, t in zip(S, still)) >= bars[0] and sum(a == list(t) for a, t in zip(M, moved)) >= bars[1] and sum(a == [1, 1, 0, 0, 0] for a in M[2:8]) <= bars[2]
                      and sum(a[3] != a[4] for a in S + Q + M[:5] + M[8:]) <= bars[3])
            print('   ', h, round(n / 50, 1), 'in 100')


def ruler():
    """The slab in the four pictures of the kept page, by the page's two figures, in green and in the mean of the colours, with and without a blur of three rows."""
    p = np.array(Image.open(G + 'qf-n7/local/try-which.png').convert('RGB'))
    names = ['file', 'no mend', 'less 13', 'less 50', 'less 72', 'shot 112', 'shot 113']
    c = {n: np.float32(p[27 + 220 * (k // 4):27 + 220 * (k // 4) + 180:3, 6 + 190 * (k % 4):6 + 190 * (k % 4) + 180:3]) for k, n in enumerate(names)}
    for what, of in (('green', lambda v: v[..., 1]), ('mean of the colours', lambda v: v.mean(-1))):
        for rows in (3, 1):
            print(what, 'rows blurred', rows)
            for n in ('less 50', 'file', 'shot 112', 'shot 113'):
                g = cv2.GaussianBlur(of(c[n]), (1, rows), 0) if rows > 1 else of(c[n])
                at, high = [], []
                for r in range(17, 43):
                    half = (np.median(g[r, 14:26]) + np.median(g[r, 42:50])) / 2
                    q = next(q for q in range(24, 46) if g[r, q] < half)
                    at.append(q - (half - g[r, q]) / max(g[r, q - 1] - g[r, q], 1e-3))
                    high.append(-np.diff(of(c[n])[r, 26:42]).min())
                at, k = np.array(at), np.arange(26)
                best = lambda m: min(float(np.median(np.abs(np.diff(at[a:a + m] - np.polyval(np.polyfit(k[:m], at[a:a + m], 1), k[:m]))))) for a in range(27 - m))
                d = np.diff(at - np.polyval(np.polyfit(k, at, 1), k))
                off = lambda a, m: np.abs(at[a:a + m] - np.polyval(np.polyfit(k[:m], at[a:a + m], 1), k[:m])).max()
                run = {bar: max((m for m in range(4, 27) for a in range(27 - m) if off(a, m) <= bar), default=0) for bar in (.3, .4, .5)}
                print('   ', n, 'wander: standard deviation of the jumps', round(float(d.std()), 2), '| their middle size', round(float(np.median(np.abs(d))), 2), '| the straightest 8 rows', round(best(8), 2), '| most rows within .3, .4, .5 px of a straight line', list(run.values()), '| step, middle of the rows', round(float(np.median(high)), 1))


{'finder': finder, 'alone': alone, 'broad': broad, 'control': control, 'hands': hands, 'mine': mine, 'ruler': ruler}[sys.argv[1]]()
