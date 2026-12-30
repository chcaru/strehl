"""The pass lines B1 to B4 of round six, counted: which starts the guard then ends, and which leave another program under 0.

    python bursts.py <the scripts/bench folder of main 22e5ab584> bursts [step]      made bursts, at every phase in half minutes, at three speeds
    python bursts.py <the same> trace <a file: a line a second: seconds from 0, GB of room, GB free, seconds since the other heavy work computed>

Every rule is held against the others at the same room, burst and moment, and a start counts once: by the worst of what the job may truly take. That stands
in scripts/test-bench-fills.py, and neither rule knows it. Nothing is started, no shot is opened."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
try:
    import memguard
    memguard.limit(2.5)
except ImportError:
    pass
import collections
import gzip
import importlib.util
import pathlib
from unittest import mock

HERE = pathlib.Path(__file__).resolve()
SCRIPTS = HERE.parents[3] / 'scripts'
spec = importlib.util.spec_from_file_location('fills_test', SCRIPTS / 'test-bench-fills.py')
T = importlib.util.module_from_spec(spec)
sys.modules['fills_test'] = T
spec.loader.exec_module(T)
sys.path.insert(0, sys.argv[1])                                                 # main's own files, by their own names
import pace as main_pace                                                        # noqa: E402
import whole as main_whole                                                      # noqa: E402
assert 'slower' not in main_whole.Cost._fields, 'that is not the bench of main'
new_pace = T.pace


def costs():
    """{rule: (its pace.py, its forecast)}: this bench for a stack that the first real fill measured at the sparing pace, and for one that nobody measured; and main."""
    t = T.Fills('test_b1_it_starts_sooner')
    t.setUp()
    t.row()
    new, stranger, main = t.told(), t.told(stack=t.another()), main_whole.foretell(t.shots, T.FULL, 'fill', t.program, (800,))
    T.whole.floor, T.whole.beside = lambda root=None: 35., lambda root=None: ()     # the floor of this PC, said once and not read at each of a million looks
    asks = [(c.private, round(c.slower[0].private, 2), c.room, round(c.slower[0].room, 2), round(c.slower[0].least, 2)) for c in (new, stranger)]
    assert asks == [(34., 31.84, 49., 46.84, 34.84), (34., 32., 49., 49., 37.)] and (main.private, main.room, main.least) == (34., 45., 37.), (asks, main)
    return t, {'measured': (new_pace, new), 'nobody measured it': (new_pace, stranger), 'main': (main_pace, main)}


def how_of(s):
    return 'sparing' if getattr(s.cost, 'pace', T.FULL) == T.SPARING else 'full'


def begins(pace, cost, room, burst, phase, step):
    at, near = [0.], 0
    pace._forget()
    s = pace.Steady(cost)
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (room - T.taken(burst, 0, at[0], phase), 200.)), \
            mock.patch.object(pace, 'available', lambda: 64.):
        while at[0] < 1900 + 2 * (burst[1] or 1200):
            at[0] += step
            s.look()
            near = 0 if s.short() else near + 1
            if near == 3:
                return at[0], how_of(s)
    return None


BANDS = ('35 to 36.5', 35, 37), ('37 to 44.5', 37, 45), ('45 to 46.5', 45, 47), ('47 to 48.5', 47, 49), ('49 to 52', 49, 53)


def bursts(step=5):
    t, rules = costs()
    speeds = {'one stroke': 0, '11.8 GB in 2 s': T.FAST, 'slow': T.SLOW}
    guards = {'the guard as measured': T.GUARD_S, 'reckoned for 30 GB': T.RECKONED_S, '5 seconds late': T.GUARD_S + 5}
    for name, burst in T.BURSTS.items():
        tally = collections.Counter()
        for half in range(68, 105):
            room = half / 2
            band = next((b for b, low, high in BANDS if low <= room < high), 'under 35')
            for phase in range(0, burst[1] or 1200, 30):
                for rule, (pace, cost) in rules.items():
                    if not (got := begins(pace, cost, room, burst, phase, step)):
                        continue
                    when = 'at once' if got[0] < 60 else 'later'
                    tally[rule, band, when, 'starts'] += 1
                    for speed, v in speeds.items():
                        for guard, late in guards.items():
                            its = [T.plays(room, burst, v, got[0], phase, peak, late, 1.9 if got[1] == 'sparing' else 1.9 / 1.15) for peak in T.TRUE[got[1]]]
                            tally[rule, band, when, speed, guard, 'ended'] += any(e for e, _ in its)
                            tally[rule, band, when, speed, guard, 'under 0'] += any(u for _, u in its)
        for rule in rules:
            for band in ('under 35', *(b for b, *_ in BANDS)):
                for when in ('at once', 'later'):
                    if n := tally[rule, band, when, 'starts']:
                        its = {(s, g): [tally[rule, band, when, s, g, k] for k in ('ended', 'under 0')] for g in guards for s in speeds}
                        print(f'{name:24} | {rule:18} | {band:10} | {when:7} | {n:4} starts | ended, under 0: ' + '; '.join(
                            f'{g}: ' + ', '.join('{}/{}'.format(*its[s, g]) for s in speeds) for g in guards if any(map(any, (its[s, g] for s in speeds)))), flush=True)
    t.doCleanups()


def trace(file):
    rows = [[float(v) for v in line.split()] for line in (gzip.open(file, 'rt') if file.endswith('.gz') else open(file)) if len(line.split()) == 4]
    t, rules = costs()
    base = rows[0][0]
    room, rest = {}, {}
    for at, gb, _, since in rows:
        room[int(at - base)], rest[int(at - base)] = gb, since
    last = max(room)
    for s in range(last + 1):                                                   # a second that the recorder missed is like the one before
        room.setdefault(s, room[s - 1] if s else rows[0][1])
        rest.setdefault(s, rest[s - 1] if s else 0)
    back = [s for s in range(1, last + 1) if rest[s] < rest[s - 1] - 5]
    print(f'{last / 3600:.2f} hours, room {min(room.values()):.1f} to {max(room.values()):.1f} GB, at work in {sum(v < 60 for v in rest.values()) / len(rest):.0%} of the seconds')
    for need in (600, 1800):
        ends = [s for s in range(last + 1) if rest[s] >= need]
        came = [s for s in range(1, last + 1) if rest[s] < rest[s - 1] and rest[s - 1] >= need]
        within = sum(any(s <= b < s + 180 for b in came) for s in ends[::30])
        print(f'B4: after {need / 60:.0f} minutes of rest the work came back {len(came)} times; of {len(ends[::30])} moments with so long a rest it came within three minutes in {within}')
    print(f'the work came back {len(back)} times in all')
    for s in (1, 2, 3):
        falls = [k for k in range(s, last + 1) if room[k - s] - room[k] > 3]
        print(f'others took more than 3 GB within {s} s in {len(falls)} of {last} seconds; the most {max(room[k - s] - room[k] for k in range(s, last + 1)):.1f}')

    def moments(pace, cost, up, listed):
        """{second: pace} at each half minute where the rule starts, having looked on since the trace began."""
        at, got = [0.], {}
        pace._forget()
        s = pace.Steady(cost)
        with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (room[int(at[0])] + up, 200.)), mock.patch.object(pace, 'available', lambda: 64.):
            for k in range(last - 120):
                at[0] = float(k)
                s.look()
                if k % 30 == 0 and k > 3 and not (listed and rest[k] < 600) and not s.short():
                    got[k] = how_of(s)
        return got

    def play(k, up, peak, late):
        ended = None
        for tenth in range(1140):
            s = tenth / 10
            if ended is not None and s > ended + late:
                break
            left = room[min(last, k + int(s))] + up - peak * T.SHAPE[min(int(s) // 10, len(T.SHAPE) - 1)]
            if left < 0:
                return True, True
            if left < 3 and ended is None:
                ended = s
        return ended is not None, False
    for up in (0, 5, 10, 15, 20, 25):
        for listed in (False, True):
            out = {rule: moments(pace, cost, up, listed) for rule, (pace, cost) in rules.items()}
            for rule, its in out.items():
                for late in (T.GUARD_S, T.RECKONED_S):
                    harm = {k: [play(k, up, peak, late) for peak in T.TRUE[how]] for k, how in its.items()}
                    n = lambda what, where=lambda k: True: sum(any(p[what] for p in v) for k, v in harm.items() if where(k))
                    alone = lambda k: k not in out['main']
                    print(f'+{up:2} {"with the list" if listed else "without":13} {rule:18} guard {late:.2f} s: {len(its)} starts, ended {n(0)}, under 0 {n(1)}; '
                          f'where main does not start: {sum(map(alone, its))}, {n(0, alone)}, {n(1, alone)}')
    t.doCleanups()


{'bursts': bursts, 'trace': trace}[sys.argv[2]](*([int(sys.argv[3])] if sys.argv[2] == 'bursts' and len(sys.argv) > 3 else sys.argv[3:]))
