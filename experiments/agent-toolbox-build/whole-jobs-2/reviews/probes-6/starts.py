"""When a whole job starts, by this round's rule and by main's, and whom a burst harms.

    python run.py starts.py <a checkout's scripts folder> <the scripts/bench folder of main 22e5ab584> [table|seen|unseen|stacks|irregular]

Played room and a planted clock, as in the author's bursts.py, whose helpers (`plays`, `taken`, `SHAPE`) are used from his test file.
What is new here: bursts over 8 GB, the 11.8 GB in two seconds that this round's own trace holds, and jobs that take more than the first fill did."""
import contextlib
import importlib.util
import pathlib
import sys
from unittest import mock

SCRIPTS, MAIN = pathlib.Path(sys.argv[1]), sys.argv[2]
WHAT = sys.argv[3:] or ['table', 'seen', 'unseen', 'stacks']
spec = importlib.util.spec_from_file_location('fills_test', SCRIPTS / 'test-bench-fills.py')
T = importlib.util.module_from_spec(spec)
sys.modules['fills_test'] = T
sys.argv = sys.argv[:1]
spec.loader.exec_module(T)
sys.path.insert(0, MAIN)
import pace as main_pace                                                        # noqa: E402
import whole as main_whole                                                      # noqa: E402
assert 'slower' not in main_whole.Cost._fields, 'that is not the bench of main'
t = T.Fills('test_b1_it_starts_sooner')
t.setUp()
new_told = lambda **k: t.told(**k)
main_told = lambda: main_whole.foretell(t.shots, T.FULL, 'fill', t.program, (16,))


def clear():
    t.forget()
    (t.locks / 'floor.txt').unlink(missing_ok=True)


@contextlib.contextmanager
def once():
    """The keeper's file is read once a start, and not at each of its looks."""
    lowest = T.whole.floor()
    with mock.patch.object(T.whole, 'floor', lambda root=None: lowest), mock.patch.object(T.whole, 'beside', lambda root=None: ()):
        yield


def begins(pace, cost, room, burst, phase, until=None, step=5):
    """(the second of the start, the pace), None where it does not start."""
    at, near = [0.], 0
    pace._forget()
    s = pace.Steady(cost)
    with once(), mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (room - T.taken(burst, 0, at[0], phase), 200.)), \
            mock.patch.object(pace, 'available', lambda: 64.):
        while at[0] < (until or 1900 + 2 * (burst[1] or 1200)):
            at[0] += step
            s.look()
            near = 0 if s.short() else near + 1
            if near == 3:
                return at[0], 'sparing' if getattr(s.cost, 'pace', T.FULL) == T.SPARING else 'full'
    return None


def least(pace, cost, until=None):
    """The least steady room, in half GB, with which it starts at all, the pace then, and the least with which it starts at once."""
    got = {r / 2: begins(pace, cost, r / 2, (0, 60), 0) for r in range(50, 110)}
    any_ = next((r for r, g in got.items() if g), None)
    return any_, got[any_][1], next((r for r, g in got.items() if g and g[0] < 60), None)


def table():
    print('THE LEAST ROOM: (after looking on, its pace, at once)')
    rows = {'nobody measured this stack, nor this program': (), 'another stack measured, sparing 29.8': ('other', 29.84, T.SPARING), 'this stack, sparing 29.8': (None, 29.84, T.SPARING),
            'this stack, full 30.8': (None, 30.8, T.FULL), 'this stack, full 28 (a light one)': (None, 28., T.FULL)}
    for name, row in rows.items():
        clear()
        if row:
            stack = t.another() if row[0] else None
            t.row(row[1], row[2], stack=stack, arguments=(16,))
        c = new_told()
        print(f'  {name:46} forecasts {[round(x.private, 2) for x in (c, *c.slower)]}: this round {least(T.pace, c)}   main {least(main_pace, main_told())}', flush=True)
        if row and row[0]:
            T.shutil.rmtree(t.root / 'others')
    clear()


def count(pace, cost, rooms, burst, speed, peaks, guard):
    out = [0, 0, 0]
    for room in rooms:
        for phase in range(0, burst[1], 30):
            if got := begins(pace, cost, room, burst, phase):
                for peak in peaks[got[1]] if isinstance(peaks, dict) else peaks:
                    for k, v in enumerate((1, *T.plays(room, burst, speed, got[0], phase, peak, guard, 1.9 if got[1] == 'sparing' else 1.9 / 1.15))):
                        out[k] += v
    return out


def rules():
    """This round with the first fill's row and the floor of 35; main as it forecasts that stack."""
    clear()
    t.row(arguments=(16,))
    (t.locks / 'floor.txt').write_text('35')
    stranger = t.told(stack=t.root / 'others' if (t.root / 'others').exists() else t.another())
    return ('this round', T.pace, new_told()), ('this round, unmeasured', T.pace, stranger), ('main', main_pace, main_told())


def seen():
    print('\nBURSTS THAT THE HALF HOUR HAS SEEN: [starts, ended by the guard, another program under 0]. Rooms 40 to 60 GB')
    for gb, every in ((8, 420), (10, 420), (12, 420), (14, 420), (16, 420), (12, 1200), (16, 1200)):
        for name, pace, cost in rules():
            rooms = [r / 2 for r in range(80, 121, 2)]
            first = [(r, begins(pace, cost, r, (gb, every), 0)) for r in rooms]
            print(f'  {gb:2} GB each {every // 60:2} minutes  {name:10}', *(f'{w} {count(pace, cost, rooms, (gb, every), v, T.TRUE, T.GUARD_S)}' for w, v in (('stroke', 0), ('5.9 GB/s', 5.9))),
                  'least room with a start', next((r for r, g in first if g), None), flush=True)


def unseen():
    print('\nA BURST EACH 45 MINUTES, WHICH NO HALF HOUR SEES. This round at 35 to 36.5, main at the same rooms, main at 37 to 38.5')
    for gb in (8, 12):
        for guard, late in (('0.64 s', T.GUARD_S), ('2.8 s', T.RECKONED_S)):
            for w, v in (('stroke', 0), ('4.2 GB/s', 4.2), ('5.9 GB/s', 5.9)):
                (_, p, new), _, (_, q, main) = rules()
                same = [35., 35.5, 36., 36.5]
                print(f'  {gb:2} GB, {w:8}, guard {guard}: this round {count(p, new, same, (gb, 2700), v, T.TRUE, late)}  main there {count(q, main, same, (gb, 2700), v, T.TRUE, late)}  '
                      f'main 2 GB higher {count(q, main, [r + 2 for r in same], (gb, 2700), v, T.TRUE, late)}', flush=True)


def stacks():
    print('\nA STACK THAT NOBODY MEASURED, which takes more than the first one. This round starts it from its table; a quiet PC and a burst of 4 GB that nobody saw')
    clear()
    (t.locks / 'floor.txt').write_text('35')
    new, main = new_told(), main_told()
    for peak in (29.8, 31.8, 32.5, 33.5, 34.5, 35.7):
        for name, pace, cost, rooms in (('this round, 35 to 36.5', T.pace, new, (35., 35.5, 36., 36.5)), ('main, 37 to 38.5', main_pace, main, (37., 37.5, 38., 38.5))):
            print(f'  peak {peak}  {name:22}', *(f'{w} {count(pace, cost, rooms, b, 0, (peak,), T.GUARD_S)}' for w, b in (('quiet', (0, 60)), ('4 GB each 45 min', (4, 2700)))), flush=True)




def irregular():
    """Bursts at no fixed time: 4 to 16 GB, 20 to 90 seconds long, 5 minutes apart on average, 3 hours, each history by its own number. The author's come like a clock, so a
    job that starts when one has gone is through before the next. A start counts apart where a burst had been seen before it. One start a history, room and rule."""
    import random
    print('\nIRREGULAR BURSTS: [starts, ended by the guard, another program under 0], of 80 histories')

    def history(n):
        r, at, out = random.Random(n), 0., []
        while at < 10800:
            at += r.expovariate(1 / 300)
            out.append((at, r.uniform(20, 90), r.uniform(4, 16)))
            at += out[-1][1]
        return out

    def held(h, t):
        return sum(min(gb, 5.9 * (t - a)) for a, long, gb in h if a <= t < a + long)

    def one(pace, cost, room, h):
        at, near = [0.], 0
        pace._forget()
        s = pace.Steady(cost)
        with once(), mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (room - held(h, at[0]), 200.)), mock.patch.object(pace, 'available', lambda: 64.):
            while at[0] < 9000:
                at[0] += 5
                s.look()
                near = 0 if s.short() else near + 1
                if near == 3:
                    return at[0], 'sparing' if getattr(s.cost, 'pace', T.FULL) == T.SPARING else 'full'

    def play(h, room, start, peak, minutes, guard):
        ended = None
        for k in range(int(minutes * 600)):
            t = k / 10
            if ended is not None and t > ended + guard:
                break
            left = room - peak * T.SHAPE[min(int(t * 1.9 / minutes) // 10, len(T.SHAPE) - 1)] - held(h, start + t)
            if left < 0:
                return True, True
            if left < 3 and ended is None:
                ended = t
        return ended is not None, False

    for rooms in ((35., 36.5), (37., 38.5), (45., 47.), (49., 51.)):
        for name, pace, cost in rules():
            seen_, not_ = [0, 0, 0], [0, 0, 0]
            for n in range(80):
                h = history(n)
                for room in rooms:
                    if got := one(pace, cost, room, h):
                        to = seen_ if h[0][0] < got[0] else not_
                        for peak in T.TRUE[got[1]]:
                            for k, v in enumerate((1, *play(h, room, got[0], peak, 1.9 if got[1] == 'sparing' else 1.9 / 1.15, T.GUARD_S))):
                                to[k] += v
            print(f'  room {rooms}  {name:20} after a burst was seen {seen_}   before any {not_}', flush=True)


for name in WHAT:
    globals()[name]()
t.doCleanups()
