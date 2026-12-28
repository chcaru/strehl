"""Second look: the rule at 5c3a458b9 on a clock of the reader's own. Looks each 2 s, the start after 13 good seconds, the guard each half second at 3 GB; its kill takes 1 s to give the memory back.
The job is the real render's trace with its peak at PRIVATE. What counts: the lowest that another program is left with."""
import sys, collections; from unittest import mock
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts/bench'); import pace
Cost = collections.namedtuple('Cost', 'private room free least'); T = [2.7, 26.1, 9.5, 26.5, 27.3, 26.7, 28.5, 28.8, 29.5, 30.6, 30.0, 16.1]
def run(over, other, phase, private=34., limit=3 * 3600):
    at = [0.]; pace._forget(); s = pace.Steady(Cost(private, private + 11, 27, private + 3)); near = 0; rest = private + over
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'available', lambda: 60.), mock.patch.object(pace, 'room', lambda: (rest - other(at[0] + phase), 72.)):
        while near < 7:
            if at[0] > limit: return None
            at[0] += 2; s.look(); near = 0 if s.short() else near + 1
    low, dead = 99, None
    for k in range(240):
        h = k / 2; i = int(h // 10); mine = 0 if dead is not None and h >= dead + 1 else T[i] * private / 30.6
        left = rest - other(at[0] + phase + h) - mine; low = min(low, left)
        if left < 3 and dead is None: dead = h
    return at[0], low, dead is not None
def every(gb, period, last=60): return lambda t: gb * (t % period < last)
def grows(t): n = int(t // 600); return min(2 * (n + 1), 14) * (t % 600 < 60)                           # each burst 2 GB higher than the last
def stairs(t): t %= 2700; return min(9, 2.9 * (1 + int(t / .5))) if t < 60 else 0                         # 2.9 GB each half second, up to 9; each 45 minutes
def two(t): return 4 * (t % 420 < 60) + 4 * (t % 660 < 60)
def again_higher(t): return 4 * (t % 420 < 60) + 5 * (t % 5400 < 120)
P = [('4 GB each 3 min', 180, every(4, 180)), ('4 GB each 7 min', 420, every(4, 420)), ('8 GB each 7 min', 420, every(8, 420)), ('4 GB once after 20 min', 1200, lambda t: 4 * (1200 <= t < 1260)),
     ('8 GB each 45 min', 2700, every(8, 2700)), ('NEW two programs, 4 GB each 7 and each 11 min', 4620, two), ('NEW each 10 min 2 GB higher than the last', 4200, grows), ('NEW a staircase to 9 GB, each 45 min', 2700, stairs), ('NEW 4 GB each 7 min, 5 more once in 90 min', 5400, again_higher)]
for name, period, f in P:
    out = collections.defaultdict(list)
    for over in (3.1, 7.1, 11.1):
        for phase in range(0, period, max(20, period // 45)): out[over].append(run(over, f, phase))
    print(name, '|', '; '.join(f'{o} over: starts {sum(r is not None for r in v)} of {len(v)}' + (f', ended {sum(r[2] for r in v if r)}, lowest {min(r[1] for r in v if r):.1f}, wait {min(r[0] for r in v if r) / 60:.0f}-{max(r[0] for r in v if r) / 60:.0f} min' if any(v) else '') for o, v in out.items()), flush=True)
