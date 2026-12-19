"""Reviewer qf-review-survey: the author's growing cluster finder (`dense_run` at 452e5c033), ported,
on the kept journals as recorded and perturbed as a real host could return them.

    python -I grow_check.py GRID_DIR
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import replay_classify as rc  # noqa: E402

SLACK = 2


def dense_grow(singles):
    if len(singles) < 2:
        return singles
    gaps = [b - a for a, b in zip(singles, singles[1:])]
    g0 = min(gaps)

    def grow(a, b):
        while True:
            if b - a < 2:
                return a, b
            inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
            limit = 2 * inner[(len(inner) - 1) // 2] + SLACK
            a0, b0 = a, b
            while a > 0 and singles[a] - singles[a - 1] <= limit:
                a -= 1
            while b < len(singles) and singles[b] - singles[b - 1] <= limit:
                b += 1
            if (a, b) == (a0, b0):
                return a, b

    first = rc.run_within(singles, 2 * g0 + SLACK)
    if first[1] - first[0] >= 5:
        a, b = grow(*first)
        return singles[a:b]
    for g in sorted(set(gaps)):
        if g <= g0:
            continue
        a, b = rc.run_within(singles, 2 * g + SLACK)
        if b - a < 5:
            continue
        inner = sorted(y - x for x, y in zip(singles[a:b], singles[a + 1:b]))
        if 2 * inner[(len(inner) - 1) // 2] <= 3 * g:
            a, b = grow(a, b)
            return singles[a:b]
    return singles[first[0]:first[1]]


PLANNED = {'pass1': (55, 119.3 / 4.5), 'pass2': (55, 137.5 / 4.5), 'pass3': (41, 116.1 / 4),
           'ap-pass1': (55, 118.7 / 4.5), 'ap-pass2': (41, 114.1 / 4), 'ap-pass3': (41, 146.3 / 4),
           'n11': (25, 9.0), 'd10': (25, 9.0)}


_cache = {}


def planned_cluster(longs, count, s0):
    key = (tuple(longs), count, s0)
    if key in _cache:
        return _cache[key]
    best = (0, None)
    k = -12
    while k <= 12:
        lat = _planned_cluster(longs, count, s0 + 0.005 * k)
        m = sum(p in set(longs) for p in lat)
        if m > best[0]:
            best = (m, lat)
        k += 1
    _cache[key] = best[1]
    return best[1]


def _planned_cluster(longs, count, s):
    best = None
    ls = set(longs)
    # Coarse over the travel, then fine around the best.
    lo, hi = min(longs), max(longs)
    c = lo
    while c <= hi:
        lat = [int(c + s * i + 0.5) for i in range(count)]
        m = sum(p in ls for p in lat)
        if best is None or m > best[0]:
            best = (m, lat, c)
        c += 1.0
    c0 = best[2]
    c = c0 - 2.0
    while c <= c0 + 2.0:
        lat = [int(c + s * i + 0.5) for i in range(count)]
        m = sum(p in ls for p in lat)
        if m > best[0]:
            best = (m, lat, c)
        c += 0.01
    return best[1]


def judge(positions, codes, plan, s):
    _, pairs, longs, singles = rc.classify(positions, codes)
    pairset = {p for p, _, _ in pairs}
    want = [p for p in plan if p not in pairset and p in set(longs)]
    dense = dense_grow(singles)
    missing = [p for p in want if p not in dense]
    reach = 2 * int(-(-s // 1)) + 2
    extra = [f for f in dense if f not in plan and not (plan[0] - reach <= f <= plan[-1] + reach)]
    return len(dense), len(want), missing, extra


grid_dir = pathlib.Path(sys.argv[1])
worst = {}
for name, (count, s) in PLANNED.items():
    g = json.loads((grid_dir / f'{name}.json').read_text(encoding='utf-8'))
    P, C = g['positions'], g['codes']
    _, _, longs0, _ = rc.classify(P, C)
    PLAN = planned_cluster(longs0, count, s)
    n, w, miss, extra = judge(P, C, PLAN, s)
    print(f'{name}: planned {count} at {s} (lattice matched {sum(p in set(longs0) for p in PLAN)}); singles of it {w}; dense {n}; missing {len(miss)}; beyond {len(extra)}')
    _, pairs, longs, singles = rc.classify(P, C)
    plan = PLAN
    idx = [i for i, p in enumerate(P) if p in set(plan) and C[i] == max(set(C), key=C.count)]
    res = {'drop1': [0, 0], 'drop2': [0, 0], 'retake': [0, 0], 'jitter2': [0, 0], 'clamp_end': [0, 0]}

    def run(tag, P2, C2, allowed):
        n2, w2, m2, e2 = judge(P2, C2, PLAN, s)
        res[tag][0] = max(res[tag][0], len(m2) - allowed)
        res[tag][1] = max(res[tag][1], len(e2))

    for i in idx:
        run('drop1', P[:i] + P[i + 1:], C[:i] + C[i + 1:], 1)
        P2, C2 = P + [P[i]], C + [C[i]]
        run('retake', P2, C2, 0)
    for a, b in zip(idx, idx[1:]):
        run('drop2', [p for k, p in enumerate(P) if k not in (a, b)], [c for k, c in enumerate(C) if k not in (a, b)], 2)
    import random
    rng = random.Random(7)
    for _ in range(40):
        P2 = [p + (rng.choice([-2, -1, 0, 1, 2]) if p in set(plan) else 0) for p in P]
        run('jitter2', P2, C, 0)
    for frac in (0.25, 0.5, 0.75):
        end = plan[int(frac * (len(plan) - 1))]
        P2 = [min(p, end) for p in P]
        n2 = judge(P2, C, PLAN, s)
        res['clamp_end'][1] = max(res['clamp_end'][1], len(n2[3]))
        res['clamp_end'][0] = max(res['clamp_end'][0], 0 if n2[0] >= 5 else 99)
    print('   perturbed (worst missing beyond the frames dropped, worst beyond):', res)
