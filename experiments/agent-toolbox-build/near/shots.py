"""Done-line 3: planes laid into the merge, right ones and wrong ones, through the finish of the green scarab, read blind.

    python -B shots.py deck                 the numbers that must hold first, and the deck
    python -B shots.py count answers.json   {card: answer} of a reader who saw nothing but the deck"""
from setup import *                                                             # noqa: F403
import json
import cv2
from bench import near, through, stack
from bench.drawing import _drawn

SEED, EACH, OFF, R, APART = 20261227, 12, 12, 70, 240
MASTER = os.environ.get('NEAR_MASTER', 'G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff')
DECK, PLAN = OUT / 'deck', OUT / 'shots.json'


def drawn_by_lot(windows, S):
    """24 places on the animal, 500 px or more from a cut edge, where two planes hold drawing that counts, so that a right plane is there. Of
    each the plane that a card shows, its better neighbour, and a plane 12 away."""
    shots = sys.modules['bench.judge']._Shots
    lot, some = np.random.default_rng(SEED), []
    for n, w in enumerate(windows):
        some += [(n, *w.where(i * 40 + 20, j * 40 + 20)) for i, j in np.argwhere(_drawn(w, 40).real & _drawn(w, 40).inside)]
    out = []
    for q in lot.permutation(len(some)):
        n, x, y = some[q]
        if len(out) < 2 * EACH and all(max(abs(x - o['x']), abs(y - o['y'])) >= APART for o in out):
            out.append({'window': n, 'x': int(x), 'y': int(y)})
    for n, w in enumerate(windows):
        here = [o for o in out if o['window'] == n]
        got = shots(w, [(o['x'], o['y']) for o in here], cells=False)
        shared = near.sharp(w, [(at := near._box(w, o['x'], o['y'], 24), near.disc(w, o['x'], o['y'], 24, at)) for o in here]) if here else []
        for o, (k, _), s in zip(here, got.planes, shared):
            last = len(w.numbers) - 1
            beside = [q for q in (k - 1, k + 1) if 0 <= q <= last]
            right = max(beside, key=lambda q: s[1, min(q, k)])
            away = [q for q in (k - OFF, k + OFF) if 0 <= q <= last]
            o |= {'shown': w.numbers[k], 'right': w.numbers[right], 'wrong': w.numbers[away[int(lot.integers(len(away)))]]}
    kinds = lot.permutation(['right'] * EACH + ['wrong'] * EACH)
    return [o | {'kind': str(k)} for o, k in zip(out, kinds)]


def deck():
    S = stack(MASTER)
    t = through('green-scarab-a2', on=S)
    print(t, flush=True)
    assert t.same, 'not the pixels that were chosen'
    windows = [opened(n, 0) for n in SCARAB]
    up = np.rot90(sys.modules['bench.photograph'].opened(S.master), S.turn)
    own = []
    for w in windows:
        x, y = w.where(0, 0)
        own.append((y, x, np.array(up[y:y + w.shape[0], x:x + w.shape[1]], np.float32), np.ones(w.shape, np.float32)))
    codes, kept = t.run(own)
    print(f'must hold: the merge\'s own light over three windows gives the finished picture, {int((codes != t.codes).any(-1).sum())} px differ', flush=True)
    del codes, own
    places = drawn_by_lot(windows, S)
    print(len(places), 'places:', [sum(o['window'] == n for o in places) for n in range(3)], 'in the three windows', flush=True)
    lay = lambda which, some: t.lay(*[(windows[o['window']], o[which], (o['x'], o['y'], R)) for o in some], bare=True)
    wrongs = [o for o in places if o['kind'] == 'wrong']
    shot, right, wrong = lay('shown', places), lay('right', places), lay('wrong', wrongs)
    soft = lambda p, o: cv2.GaussianBlur(p.at(o['x'], o['y'], 90).astype(np.float32) / 257, (0, 0), 1.2)
    off = lambda p, o: float(np.sqrt(((soft(p, o) - soft(shot, o)) ** 2).mean()))
    for o in places:
        o |= {'off right': round(off(right, o), 2), 'off finished': round(off(t, o), 2)} | ({'off wrong': round(off(wrong, o), 2)} if o in wrongs else {})
    wrongs = [o for o in places if o['kind'] == 'wrong']
    print(f"must hold: by numbers the wrong plane is farther than the right one at {sum(o['off wrong'] > o['off right'] for o in wrongs)} of {len(wrongs)}")
    print(f"told besides: farther than the finished picture: the wrong plane at {sum(o['off wrong'] > o['off finished'] for o in wrongs)} of {len(wrongs)}, "
          f"the right one at {sum(o['off right'] > o['off finished'] for o in places)} of {len(places)}", flush=True)
    given = t.lay(*[(windows[o['window']], o[o['kind']], (o['x'], o['y'], R)) for o in places], bare=True)
    PLAN.write_text(json.dumps(places, indent=1))
    d = judge(DECK, {'finished': t, 'with planes laid in': given}, shots=windows, picked=[('a place', (o['x'], o['y'])) for o in places],
              many={'by lot': 1, 'largest': 0, 'flat dark': 0, 'the ground': 0, 'outside': 0}, lot=None)
    print(d, d.page, sep='\n')


def count(file):
    places = json.loads(PLAN.read_text())
    d = judge(DECK)
    r = d.read({int(k): v for k, v in json.loads(pathlib.Path(file).read_text('utf-8')).items()}, by='a fresh reader', before=0)
    print(r)
    if not r.passed:
        return print('(c) FAILED: the reader did not pass the hidden checks')
    for o in places:
        row = next(q for q in r.rows if q['x'] == o['x'] and q['y'] == o['y'] and not q['check'])
        o['read'], o['why'] = row['new is'], row['why']
        print(f"  {o['kind']:<5} {o['x']}, {o['y']}: plane {o['shown']} shown, {o[o['kind']]} laid in: {o['read']}. {o['why']}")
    of = lambda kind: sum(o['kind'] == kind and o['read'] == 'farther' for o in places)
    print(f"(a) the wrong plane reads farther at {of('wrong')} of {EACH}. (b) the right plane reads farther at {of('right')} of {EACH}")


if __name__ == '__main__':
    deck() if sys.argv[1] == 'deck' else count(sys.argv[2])
