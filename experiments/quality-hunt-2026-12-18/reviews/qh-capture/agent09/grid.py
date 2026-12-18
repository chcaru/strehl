import math, sys

CLUSTER = 25
CSD = 0.2

def rnd(x):
    # Rust f64::round: half away from zero
    return math.floor(x + 0.5) if x >= 0 else -math.floor(-x + 0.5)

def survey_grid(rng, busiest, w0, reach=(1509, 63487)):
    near, far = reach
    clamp = lambda p: int(min(max(min(max(rnd(p), near), far), 0), 65535))
    lo, hi = rng[0] - 3 * w0, rng[1] + 2 * w0
    n = max(math.ceil((hi - lo) / w0), 1) + 1
    taken = []
    for i in range(n):
        p = clamp(lo + w0 * i)
        taken.append((p, 0, 'L'))
        if i % 2 == 0 or i + 1 == n:
            taken.append((p, 1, 'S'))
    sp = max(CSD * w0, 4.0)
    start = busiest - sp * (CLUSTER - 1) / 2
    for i in range(CLUSTER):
        taken.append((clamp(start + sp * i), 0, 'L'))
    taken = sorted(set(taken))
    return n, taken

def dense_run(singles):
    if len(singles) < 2:
        return singles
    min_gap = min(b - a for a, b in zip(singles, singles[1:]))
    best = (0, min(len(singles), 1)); start = 0
    for i in range(1, len(singles) + 1):
        br = i == len(singles) or singles[i] - singles[i - 1] > 2 * min_gap
        if br:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = i
    return singles[best[0]:best[1]], min_gap

def report(rng, busiest, w0):
    n, t = survey_grid(rng, busiest, w0)
    L = sum(1 for x in t if x[2] == 'L'); S = sum(1 for x in t if x[2] == 'S')
    pos = sorted({x[0] for x in t})
    by = {}
    for p, k, s in t:
        by.setdefault(p, set()).add(s)
    singles = [p for p in pos if by[p] == {'L'}]
    run, mg = dense_run(singles)
    print(f"range={rng} busiest={busiest} w0={w0}: grid n={n}, positions={len(pos)}, long={L}, short={S}, total={L+S}, "
          f"first={pos[0]} last={pos[-1]}; singles min gap={mg}, dense run len={len(run)} ({'cluster' if len(run)>=5 else 'ALL LONGS used'})")

busiest = 60990.0
for r1 in (62002.5, 62020.0, 62047.0):
    report((54082.0, r1), busiest, 45.0)
for r1 in (62002.5, 62020.0, 62021.0, 62047.0):
    report((54082.0, r1), busiest, 126.0)
for r1 in (62002.5, 62047.0):
    report((54082.0, r1), busiest, 121.0)
# sweep-only range quoted by the caller
report((55593.0, 62090.0), busiest, 45.0)
report((55593.0, 62090.0), busiest, 126.0)
# busiest sensitivity at 126
for b in range(60970, 61010, 3):
    report((54082.0, 62020.0), float(b), 126.0)
