"""Part 4, steps 1 to 3: the far planes taken out, what the haze rule leaves of them, and the choice by red. Lines: pass-lines-4.md. A test and no cure; for these photographs only.

    python -B step1.py beetle          the places that stood at the eye check (told/4-stands-beetle.json). Two folds, the replay's own
    python -B step1.py red FILE STEP1  counts step 3, once the word on step 1 is committed

`step1-drawn.py` tries all of it on two drawn stacks. The merge is the bench's `replay`. The guard of memory is 8 GB, set by the launcher."""
import sys

import fall as A                                                                # first: the guard of memory, the scratch folders and the look for a flag
import hashlib
import json
import pathlib
import threading
import time

import cv2
import numpy as np

import bench
import lot as L

R = sys.modules['bench.replay']
HERE, SEALED = pathlib.Path(__file__).resolve().parent, pathlib.Path('G:/strehl-work/root-look/sealed')
FAR, GROUP, ROUND, BESIDE = 8, 800, 100, (3, 16)                               # planes from the sharp pair; px between two places of one group; px kept round a place; other cuts, told beside it
FIFTH, OVER, STILL = .2, 1.25, .02                                              # comes back: lacks so much of it at the most, in no colour over so many times the pair; a quiet place moves by more than so much
CUTS = {'2 and 4 px': (0, 1), '8 to 64 px': (2, 3, 4, 5), '128 px and up': (6, 7)}
TODAY, OUT, BARE, NEAR, WRONG = 'today', 'far planes out', "the average off, the engine's own weights", 'near planes out', 'far out round a wrong depth'
GREEN = R.SLOTS[1]
THING, CHOICE = "the bright thing's colour", 'the choice by green'


# ---- the places ------------------------------------------------------------------------------------

def px_of(name, places):
    """Gives each place its px in the window's picture: the piece it was drawn from, or the disc of 8 px."""
    total, low, high, pair, depth, own, (X, Y), _ = L.arrays(name)
    which = cv2.connectedComponentsWithStats(np.uint8(((low - total) > np.maximum(L.FALL, L.PART * low)).any(2) & (pair[..., 1] > L.LIT)), connectivity=8)[1]
    for p in places:
        p['in'] = np.nonzero(which == p['q'] if 'q' in p else A.disc((p['x'], p['y']), (X, Y), which.shape, A.MIDDLE))
        assert 'q' not in p or len(p['in'][0]) == p['px'], p
        if 'first' not in p:
            p['first'] = int(np.median(depth[p['in']]))
        c = np.s_[max(p['y'] - Y - 60, 0):p['y'] - Y + 60, max(p['x'] - X - 60, 0):p['x'] - X + 60]
        i, j = np.unravel_index(np.asarray(high[c])[..., 1].argmax(), high[c].shape[:2])
        p['bright'] = {'x': c[1].start + int(j) + X, 'y': c[0].start + int(i) + Y, 'DN of green': float(high[c][i, j, 1]), 'its plane': int(own[c][i, j])}


def grouped(places):
    """Places of one group lie 800 px or more apart; each sample goes by the nearest of them."""
    out = []
    for p in places:
        for g in out:
            if all(np.hypot(p['x'] - q['x'], p['y'] - q['y']) >= GROUP for q in g):
                g.append(p)
                break
        else:
            out.append([p])
    return out


# ---- the taking out --------------------------------------------------------------------------------

def depths(h, group, key):
    """{size: the place in the row of the sharp pair's first plane, at each sample}"""
    at = [h.numbers.index(p.get(key) if p.get(key) is not None else p['first']) for p in group]
    out = {}
    for s in range(len(h.sizes)):
        x, y = h.at(s)
        out[s] = np.asarray(at)[np.argmin([np.hypot(x - p['x'], y - p['y']) for p in group], 0)]
    return out


def only(h, group, far, near=True, key='first'):
    """`vote`: the planes near the pair alone, or the far ones alone. Where none of them has weight, the pair, or all of the far ones alike."""
    out = {}
    for s, d in depths(h, group, key).items():
        w = h.weights[s]
        on = (lambda q, d=d: (q >= d - far) & (q <= d + 1 + far)) if near else (lambda q, d=d: (q < d - far) | (q > d + 1 + far))
        some = np.zeros(d.shape, bool)
        for q in range(len(h.numbers)):
            some |= on(q) & (w[q] > 0)
        rest = (lambda q, d=d: (q == d) | (q == d + 1)) if near else on
        out[s] = lambda q, w=w, on=on, rest=rest, some=some: np.where(some, w[q] * on(q), rest(q) * 1.)
    return out


def chosen(h):
    """`choose`: every size takes planes by their weight alone, and none averages."""
    return {s: 1. for s in range(len(h.sizes))}


def middle(v, p):
    return np.median(v[p['in']], 0)


def back(pair, old, new):
    """Does the light come back? By the middles, red green blue."""
    lost, left = pair - old, pair - new
    return bool((lost > 0).all() and (left <= FIFTH * lost).all() and (new <= OVER * pair).all())


# ---- the account -----------------------------------------------------------------------------------

def spread(shapes):
    """For each axis and size the matrix that brings samples of that size to the grid, by the merge's own `expand`."""
    out = []
    for axis in (0, 1):
        rows = [np.eye(shapes[0][axis])]
        for big, small in zip(shapes, shapes[1:]):
            n, m = big[axis], small[axis]
            rows.append(rows[-1] @ R.expand(np.eye(m)[:, :, None], (n, 1))[..., 0].T)
        out.append(rows)
    return out


def reach(m, w, places):
    """What each sample of each size counts for the mean green over a place's px: [place][size] = (rows, columns, [4 sites, i, j])."""
    n, (high, wide) = m.grid, m.shapes[0]
    code = np.zeros((m.sites, high, wide), np.float32)
    for k, slot in enumerate(GREEN):
        code[slot] = (np.arange(n) + k * n).reshape(high, wide)
    code = m.shown(w, code)[..., 1]
    rows, out = spread(m.shapes), []
    for p in places:
        c = code[p['in']].astype(np.int64)
        part = np.zeros((4, high, wide))
        i, j = np.divmod(c % n, wide)
        k, one = c // n, 1 / len(c)
        x, y = np.where(k % 2, 1, -1), np.where(k // 2, 1, -1)
        for q, v in enumerate((np.ones(len(c)), x, y, x * y)):
            np.add.at(part[q], (i, j), v * one)
        for a, b, v in ((0, 1, x / 8), (0, -1, -x / 8), (1, 0, y / 8), (-1, 0, -y / 8), (1, 1, x * y / 64), (1, -1, -x * y / 64), (-1, 1, -x * y / 64), (-1, -1, x * y / 64)):
            np.add.at(part[0], (i + a, j + b), v * one)                         # the slopes that the merge takes from the mean of four sites
        got = []
        for s in range(m.bands + 1):
            f = np.array([rows[0][s].T @ (q @ rows[1][s]) for q in part])
            a, b = (np.nonzero(np.abs(f).sum(t) > 0)[0] for t in ((0, 2), (0, 1)))
            a, b = slice(a[0], a[-1] + 1), slice(b[0], b[-1] + 1)
            got.append((a, b, f[:, a, b]))
        out.append(got)
    return out


def account(m, w, places):
    """[place, size, plane]: the green that each plane keeps away from the mean over the place, against the sharp pair. Its sum is the missing green."""
    where = reach(m, w, places)
    first = [m.w.numbers.index(p['first']) for p in places]
    part = [[None] * (m.bands + 1) for _ in places]
    for f, got in enumerate(where):
        for s, (a, b, _) in enumerate(got):
            v = m.weights[s][:, a, b].astype(np.float64)
            den, on = v.sum(0), m.chosen[s]
            on = np.ones(den.shape) if on is None else on[a, b].astype(np.float64)
            part[f][s] = np.where(den > 0, on * v / np.where(den > 0, den, 1) + (1 - on) / m.n, 1 / m.n)

    def cut(q):
        sites = R.lifted(m.w._read(q)[:-1])[list(GREEN)]
        lv = [np.array(v) for v in zip(*(R.differences(R.gaussian(site, m.bands)) for site in sites))]
        return [[lv[s][:, a, b].astype(np.float64) for s, (a, b, _) in enumerate(got)] for got in where]
    pair = {d: cut(d) for d in sorted({*first, *(d + 1 for d in first)})}
    out = np.zeros((len(places), m.bands + 1, m.n))

    def take(q, mine):
        for f, d in enumerate(first):
            for s, (_, _, c) in enumerate(where[f]):
                out[f, s, q] = (part[f][s][q] * (c * ((pair[d][f][s] + pair[d + 1][f][s]) / 2 - mine[f][s])).sum(0)).sum()
    R._in_order(cut, m.n, take)
    return out


def adds_up(row):
    a = row['account']
    return abs(a['the account adds up to'] - a['missing green, mean']) <= .01 * abs(a['missing green, mean'])


# ---- the choice once more: by green again, which must give the same, and by red ----------------------

class Seen:
    """A window whose planes stand as another colour's in the place of green, for the choice alone."""

    def __init__(self, w, red):
        self._w, self._red, self.off = w, red, []

    def __getattr__(self, name):
        return getattr(self._w, name)

    def _read(self, q):
        data = self._w._read(q)
        if self._red:
            light = .5 * (data[1] + data[2])
            slope, dark = np.polyfit(light[::7, ::7].ravel().astype(np.float64), data[-1][::7, ::7].ravel().astype(np.float64), 1)
            self.off.append(float(np.percentile(np.abs(dark + slope * light - data[-1]) / np.maximum(data[-1], 1e-6), 99)))
            least = data[-1].min()
            data[1], data[2] = data[R.SLOTS[0][1]].copy(), data[R.SLOTS[0][2]].copy()
            data[-1] = np.maximum(dark + slope * .5 * (data[1] + data[2]), least)
        return data


class Again(R.Merge):
    """The engine's first pass once more. It writes down the evidence at one sample of each size by each place."""

    def __init__(self, m, red=False, at=None):
        self.__dict__.update(m.__dict__)
        self.w, self._at, self._now = Seen(m.w, red), at, threading.local()
        self.seen = {}
        self._first()

    def _beta(self, q):
        self._now.q = q
        return super()._beta(q)

    def _evidence(self, fine, beta, noise, light):
        e = super()._evidence(fine, beta, noise, light)
        if self._at:
            s = self.shapes.index(e.shape)
            self.seen[s, self._now.q] = [float(e[at[s]]) for at in self._at]
        return e


def nearest(m, h, places):
    """For each place its nearest sample of each size, on the merge's grid as it lies."""
    grid = [tuple(m.lying(v) for v in h.at(s)) for s in range(m.bands + 1)]
    return [[np.unravel_index(np.hypot(x - p['x'], y - p['y']).argmin(), x.shape) for x, y in grid] for p in places]


def left_by_rule(m, again, places, far):
    """Step 2: at each place and size the greatest evidence and its plane, and the far planes' share of the weight without the rule and with it."""
    out = []
    for f, p in enumerate(places):
        d, rows = m.w.numbers.index(p['first']), {}
        for s in sorted({s for s, _ in again.seen}):
            e = np.float32([again.seen[s, q][f] for q in range(m.n)])
            most = np.maximum(e.max(), np.float32(1 / 16))
            left = np.asarray(R._haze_share(e, np.full(e.shape, most, np.float32)), np.float64)
            now = m.weights[s][(slice(None), *again._at[f][s])].astype(np.float64)
            was, q = now / left, np.arange(m.n)
            away = (q < d - far) | (q > d + 1 + far)
            share = lambda v: None if v.sum() == 0 else round(float(v[away].sum() / v.sum()), 3)
            rows[str(m.w.sizes[s])] = {'greatest evidence': round(float(most), 1), 'its plane': m.w.numbers[int(e.argmax())], 'the pair has': round(float(e[d:d + 2].max()), 1),
                                       'far, share without the rule': share(was), 'with it': share(now)}
        out.append(rows)
    return out


# ---- the run ---------------------------------------------------------------------------------------

def run(w, places, recipe, far, **how):
    """All arms at all places. Gives today's merge, what is told by place, the crops, and whether the choice by green came out the same once more."""
    t0 = time.time()

    def go(**k):
        return bench.replay(w, recipe, on='processor', **how, **k)
    today = go()
    m, (X, Y) = today._m, w.where(0, 0)
    print('the replay stands after', round(time.time() - t0), 's; off the engine by', today.off, today.off_total)
    keep, crops = [{} for _ in places], {}
    planes = {q: np.asarray(w.planes[w.numbers.index(q)], np.float32) for q in sorted({p['first'] + k for p in places for k in (0, 1)})}
    for k, p in enumerate(places):
        two = (planes[p['first']][p['in']] + planes[p['first'] + 1][p['in']]) / 2
        p |= {'k': k, 'pair of one depth': np.median(two, 0), 'mean missing': float((two - today.total[p['in']])[:, 1].mean())}
    del planes

    def note(arm, total, light, some):
        for p in some:
            keep[p['k']][arm] = middle(total, p), middle(light, p)
            i, j = p['y'] - Y, p['x'] - X
            crops[f"{p['k']}|{arm}"] = total[max(i - ROUND, 0):i + ROUND, max(j - ROUND, 0):j + ROUND].copy()
    note(TODAY, today.total, today.light, places)
    a = go(choose=chosen)
    note(BARE, a.total, a.light, places)
    groups = grouped(places)
    for g in groups:
        a = go(vote=lambda h: only(h, g, far), choose=chosen)
        note(OUT, a.total, a.light, g)
        for cut, sizes in CUTS.items():
            total = m.shown(w, m.total([a._levels[s] if s in sizes else m.levels[s] for s in range(m.bands + 1)]))
            note(f'{OUT} at {cut}', total, np.clip(total, a.low, a.high), g)
        if all(p['role'] == 'quiet' for p in g):
            continue                                                            # the controls and the other cuts ask nothing of them
        for cut in BESIDE:
            a = go(vote=lambda h: only(h, g, cut), choose=chosen)
            note(f"{OUT}, far as over {cut}", a.total, a.light, g)
        a = go(vote=lambda h: only(h, g, far, near=False), choose=chosen)
        note(NEAR, a.total, a.light, g)
        a = go(vote=lambda h: only(h, g, far, key='wrong'), choose=chosen)
        note(WRONG, a.total, a.light, g)
    del a
    print(len(groups), 'groups of', [len(g) for g in groups], 'places; the arms are made after', round(time.time() - t0), 's')
    book = account(m, w, places)
    again = Again(m, at=nearest(m, today._sizes, places))
    same = all(np.array_equal(a, b) for a, b in zip(again.weights, m.weights)) and all((a is None and b is None) or np.array_equal(a, b) for a, b in zip(again.chosen, m.chosen))
    print('MUST PASS: the choice made once more by green gives the weights back to the bit:', same)
    rule = left_by_rule(m, again, places, far)
    del again
    told, q = [], np.arange(m.n)
    by_size = lambda v: {str(s): round(float(x), 2) for s, x in zip(m.w.sizes, v)}
    for k, p in enumerate(places):
        d = m.w.numbers.index(p['first'])
        away = (q < d - far) | (q > d + 1 + far)
        whole, by = float(book[k].sum()), book[k].sum(0)
        pair, old = p['pair of one depth'], keep[k][TODAY][0]
        row = {n: p.get(n) for n in ('x', 'y', 'px', 'role', 'sort', 'first', 'wrong', 'bright')}
        row |= {'pair': pair.round(3).tolist(), 'today': old.round(3).tolist(), 'missing': (pair - old).round(3).tolist(), 'arms': {}}
        for arm, (total, light) in keep[k].items():
            row['arms'][arm] = {'sum': total.round(3).tolist(), 'light': light.round(3).tolist(), 'comes back': back(pair, old, total), 'moved by': round(float(np.abs(total / old - 1).max()), 4)}
        row['account'] = {'missing green, mean': round(p['mean missing'], 4), 'the account adds up to': round(whole, 4), 'far planes': round(float(by[away].sum() / whole), 3), 'by size': by_size(book[k].sum(1)),
                          'far planes by size': by_size(book[k][:, away].sum(1)), 'the six planes that keep most away': {str(m.w.numbers[int(n)]): round(float(by[n]), 2) for n in np.argsort(-by)[:6]}}
        row['the rule'] = rule[k]
        told.append(row)
    return today, told, crops, same


def word(told, same):
    """The words of the page, by its bars: the first row that is met (k1-lines-read.md, third section, 9)."""
    lot = [t for t in told if t['role'] == 'lot']
    if len(lot) != 10 or any(t['wrong'] is None for t in lot):
        return f'STOP: there are no ten places with a wrong depth ({len(lot)})'
    n = {arm: sum(t['arms'][arm]['comes back'] for t in lot) for arm in lot[0]['arms']}
    quiet = [t for t in told if t['role'] == 'quiet']
    moved = {arm: [(t['x'], t['y'], t['arms'][arm]['moved by']) for t in quiet if t['arms'][arm]['moved by'] > STILL] for arm in (OUT, BARE)}
    share = float(np.median([t['account']['far planes'] for t in lot]))
    print('come back, of the ten by lot', n)
    other = [t for t in told if t['role'] == 'other half']
    print('come back in the other half', sum(t['arms'][OUT]['comes back'] for t in other), 'of', len(other), '(no bar)')
    print('the account adds up at each of the ten', all(map(adds_up, lot)), '; quiet places that move by over 2 in 100', moved, '; the far planes hold of the missing green, the middle of the ten', round(share, 3))
    if not (same and all(map(adds_up, lot))) or moved[OUT]:
        return 'cannot tell: the tool itself fails'
    if n[OUT] < 5:
        return 'not the far planes' + ('; planes within 8 of the sharp one bear it' if n[WRONG] >= 8 else '')
    if n[NEAR] >= 3:
        return 'cannot tell: the near planes out bring the light back too'
    if share < .5:
        return 'cannot tell: the taking out and the account contradict each other'
    if n[WRONG] >= 3:
        return 'not told apart'
    if n[OUT] < 8:
        return 'part of the cause'
    return 'holds; the far planes, ' + ('by the choice' if n[BARE] <= 2 else 'in part by the average')


# ---- step 3 ----------------------------------------------------------------------------------------

def by_red(w, today, places, recipe, **how):
    """The merge with the planes chosen by red, with red's own noise. The middles alone, and no word on them."""
    from bench import render
    m, free = today._m, render.available()
    if free < 13:
        return {'not made': f'{free:.1f} GB of room, 13 asked'}
    red = Again(m, red=True)
    a = bench.replay(w, recipe, on='processor', **how, vote=lambda h: {s: lambda q, s=s: m.up(red.weights[s][q]) for s in range(m.bands + 1)},
                     choose=lambda h: {s: 1. if red.chosen[s] is None else m.up(red.chosen[s]) for s in range(m.bands + 1)})
    return {"red's noise by a straight line: off green's own by at most, 99 in 100 values, the worst plane": max(red.w.off),
            'places': [{n: p.get(n) for n in ('x', 'y', 'role', 'sort')} | {'pair': p['pair of one depth'].tolist(), 'by green': middle(today.total, p).tolist(), 'by red': middle(a.total, p).tolist()} for p in places]}


def seal(f, told, same):
    """Writes step 3 and says nothing of what is in it."""
    assert not f.exists(), f
    f.write_text(json.dumps(told, indent=1), 'utf-8')
    b = f.read_bytes()
    print('STEP 3, sealed:', f.name, len(b), 'bytes, SHA-256', hashlib.sha256(b).hexdigest(), '; the check to the bit was met:', same)


def answered(pair, green, by):
    """The answer at one place, by the table of the page. Red falls most when it lacks the greatest part of its own light."""
    was, now = pair - green, pair - by
    thing = bool(now[0] > 0 and now[1] > 0 and was[0] > 0 and was[1] > 0 and abs(now[0] / now[1] / (was[0] / was[1]) - 1) <= .2)
    choice = bool((now / pair).argmax() == 0 and now[0] > 0 and now[1] <= was[1] / 2)
    return 'both or between' if thing == choice else THING if thing else CHOICE


def red(f, step1):
    """The count of step 3. A place where the average alone brings the light back is not asked, if there are three of them or more."""
    told, one = (json.loads(pathlib.Path(p).read_text('utf-8')) for p in (f, step1))
    print('SHA-256', hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest(), {k: v for k, v in told.items() if k != 'places'})
    bare = {(t['x'], t['y']) for t in one['places'] if t['role'] == 'lot' and t['arms'][BARE]['comes back']}
    count = {}
    for p in told.get('places', []):
        pair, green, by = (np.float64(p[k]) for k in ('pair', 'by green', 'by red'))
        answer = answered(pair, green, by)
        if p['role'] == 'lot':
            if len(bare) >= 3 and (p['x'], p['y']) in bare:
                answer = 'not asked'
            count[answer] = count.get(answer, 0) + 1
        print('  ', p['role'], p['x'], p['y'], p['sort'] or '', 'missing by green', (pair - green).round(1).tolist(), 'by red', (pair - by).round(1).tolist(), '->', answer)
    print('STEP 3:', count, '; one answer at 8 of 10:', next((k for k in (THING, CHOICE) if count.get(k, 0) >= 8), 'none'))
    return count


def beetle(name='beetle'):
    told = json.loads((HERE / f'told/4-stands-{name}.json').read_text('utf-8'))
    places = told['places'] + told['other half'] + told['quiet'] + [{'x': x, 'y': y, 'role': 'spot'} for x, y in A.SPOTS.values()]
    px_of(name, places)
    w = A.opened()
    f = A.OUT / f'step1-{name}.json'
    assert not f.exists(), 'step 1 stands there'
    with A.held('part 4, step 1', 20):                                          # the card's queue is kept for the two folds alone
        bench.replay(w, A.HAZE, on='processor', filled_by=w.build)
    today, rows, crops, same = run(w, places, A.HAZE, FAR, filled_by=w.build)
    said = word(rows, same)
    f.write_text(json.dumps({'word': said, 'places': rows}, indent=1), 'utf-8')
    np.savez(A.OUT / f'step1-{name}.npz', **crops)
    print('STEP 1:', said)
    for t in rows:
        print('  ', t['role'], t['x'], t['y'], 'pair', t['pair'], 'missing', t['missing'], 'back', [n for n, a in t['arms'].items() if a['comes back']], 'far planes', t['account']['far planes'])
    sys.stdout.flush()
    if said.startswith('holds'):
        seal(SEALED / f'step3-{name}.json', by_red(w, today, [p for p in places if p['role'] in ('lot', 'spot')], A.HAZE, filled_by=w.build), same)


if __name__ == '__main__':
    {'beetle': beetle, 'red': red}[sys.argv[1]](*sys.argv[2:])
    A.peak()
