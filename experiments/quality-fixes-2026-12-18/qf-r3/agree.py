"""Line 1.0b: do the kept bare merge and the whole render agree at the squares that are asked?

    python -B agree.py card one | two       the kept bare merge of a window through the glint layer and the restoration,
                                            and once more without the layer; kept in the lane's scratch. No fold.
    python -B agree.py ask [CARDS.json]     in the 28 px box of every place: this against *restored*, both after the look

The call is the older lane's (qf-mends, setup.py `finished`), with its numbers. The passing files go to this lane's
store and not beside the kept window."""
import json
import sys

import states as t
from states import np, s

OUT = t.LOCAL / 'agree'
ARMS = {'with': t.both.AFTER, 'without the layer': {'STREHL_GLINT_LAYER': 'off'}}


def card(name):
    from bench import finish, render
    w = t.both.opened(name)
    w.store = t.G / 'store'
    light = np.load(t.both.OUT / f'base-{name}.npy')
    for arm, recipe in ARMS.items():
        with render.held('qf-r3', need=14):
            a = finish(w, recipe, light=light, measured=t.both.NUMBERS, camera=t.both.camera(w), filled_by=w.build)
        np.save(OUT / f'{name}-{arm}.npy', np.float32(a.light))
        print(name, arm, a.light.shape, 'at', w.where(0, 0), 'edge', a.edge, a.marks, flush=True)


def asked(what, window, x, y, half=14):
    """Px of the box off by over 1 step after the look, and the most, for both arms."""
    box, out = t.around(x, y), []
    if not t.reaches(window, box):
        print(what, (x, y), 'the bare merge does not reach there')
        return None
    c, (_, (x0, y0)) = s.square(box), s.bases[window]
    end = np.float32(t.look(t.restored(box), box)) / 257
    for arm in ARMS:
        v = np.load(OUT / f'{window}-{arm}.npy', mmap_mode='r')[c[0].start - y0:c[0].stop - y0, c[1].start - x0:c[1].stop - x0]
        off = np.abs(np.float32(t.look(v, box)) / 257 - end).max(-1)[50 - half:50 + half, 50 - half:50 + half]
        out.append((int((off > 1).sum()), round(float(off.max()), 2)))
    print(what, window, (x, y), '| px over 1 step, the most:', out[0], '| without the layer', out[1], '|', 'agrees' if not out[0][0] else 'MISSED', flush=True)
    return not out[0][0]


def glints(name, n=6):
    """The inputs that must fail: n glints by lot, by the older lanes' rule, whose square the bare merge reaches."""
    from states import cv2
    base, (x0, y0) = s.bases[name]
    c = np.s_[y0:y0 + base.shape[0], x0:x0 + base.shape[1]]
    k, _, stat, mid = cv2.connectedComponentsWithStats(np.uint8(np.asarray(s.mix[c]).max(-1) > 1), connectivity=8)
    some = [mid[q] for q in range(1, k) if stat[q, 4] >= 9]
    some = [(int(q[0]) + x0 + t.X, int(q[1]) + y0 + t.Y) for q in some]
    some = [q for q in some if t.reaches(name, t.around(*q))]
    return [some[q] for q in np.random.default_rng(1).permutation(len(some))[:n]]


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == 'card':
        card(sys.argv[2])
    elif len(sys.argv) > 2:
        some = json.loads(open(sys.argv[2], encoding='utf-8').read())
        said = {p['what']: bool(asked(p['what'], p['window'], *p['at'])) for p in some}
        (t.LOCAL / 'agrees.json').write_text(json.dumps(said), 'utf-8')
        print('squares', len(some), 'agree', sum(said.values()), 'missed', [n for n, v in said.items() if not v])
    else:
        for k, (x, y, w) in t.PLACES.items():
            asked(f'place {k}', w, x, y)
        for x, y in t.FOUR:
            for w in ('one', 'two'):
                if t.reaches(w, t.around(x, y)):
                    asked('line 2.1', w, x, y)
        asked('patch', 'one', *t.PATCH)
        asked('straight side', 'two', *t.CORNER)
        for w in ('one', 'two'):
            for x, y in glints(w):
                asked('a glint', w, x, y)
