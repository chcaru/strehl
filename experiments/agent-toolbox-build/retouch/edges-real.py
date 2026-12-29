"""What `new_edges` must find on real pictures, and where it must find nothing: the controls of the lines R8, R8b and R8c.

    python -B experiments/agent-toolbox-build/retouch/edges-real.py KEPT OLD TURNED-DOWN OTHER

KEPT: the folder of arrays that the lane of the mends keeps (beetle-shot-free.npy, beetle-plane-N.npy, beetle-mask.npz). OLD: the chosen picture of the black jewel beetle. TURNED-DOWN: the candidate that was
not taken. OTHER: the finished picture of the Cyphogastra. All are read only, and nothing is written.

Fixed before the first run, where the line leaves it open. A place is the middle of a square of 40 px by lot, 60 px or more from the last, whose darkest tenth of px is over 20 steps of 255: skin, no ground.
With a shot: the places lie in the mends, where a freed shot was kept; the faults are planted in the freed shot itself, and old and shot are both it. Without a shot: planted in the finished picture, which is the only reference.
Lowered and lifted by turns. Faded: the light falls off evenly over 8 px round the shape. Moved: the whole picture, by Lanczos, asked in the square of 40 px. Named: any edge in the answer.

Fixed before the second lot, seed 20261230. A plant lies blind where half of the sides of its rim or more are blind, worked out here from the picture before the plant and by a reckoning that shares no code with the call.
A side is blind where the reference steps, within 1 px and in the direction of the rim, by over 15 in EVERY colour: a block lifts all three, and the call counts a side by the colour that is most beyond. Old and reference are one
picture here, so no old edge can hide a side. The first lot, seed 20261229, is run again beside it and stays what it was.

Fixed before the third lot, seed 20261231, line R8c. The px that are asked are the mends of the beetle, and one square of 2048 px of the Cyphogastra, by lot, more than half of it lit; its picture is handed in as its own shot.
The blocks from outside obey the same words as the call's own: whole within the px that are asked, off ground that is cut (2 of 255 or darker), and where the full step fits in every colour; three shapes, half lighter, half darker, no two
over each other. Each is laid alone and asked for by itself. Where the call's own blocks lay is read here from the picture. Then twice what must fail: the call with 22 steps in place of 10, and a call that lays its blocks on black."""
import pathlib
import sys
import time
from unittest import mock

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                         # noqa: E402
memguard.limit(2.5)
import cv2                                              # noqa: E402
import numpy as np                                      # noqa: E402
import tifffile                                         # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import new_edges                             # noqa: E402
E = sys.modules['bench.edges']

SHAPES, HALF = ((6, 7), (8, 8), (5, 16)), 20
kept, old, down, other = (pathlib.Path(a) for a in sys.argv[1:5])
codes = lambda a: np.uint16(np.clip(a, 0, 65535) + .5)


def places(a, allowed, lot, many=40):
    out, k = [], 0
    ys, xs = np.nonzero(allowed)
    for q in lot.permutation(len(ys)):
        y, x = int(ys[q]), int(xs[q])
        if HALF + 12 <= y < a.shape[0] - HALF - 12 and HALF + 12 <= x < a.shape[1] - HALF - 12 and all(np.hypot(y - v, x - u) >= 60 for v, u in out):
            s = np.asarray(a[y - HALF:y + HALF, x - HALF:x + HALF, :3], np.float32).max(-1) / 257
            if np.percentile(s, 10) > 20 and allowed[y - HALF:y + HALF, x - HALF:x + HALF].all():
                out.append((y, x))
                if len(out) == many:
                    return out
        k += 1
        if k > 400000:
            break
    return out


def rim_blind(v, m, up):
    """The share of the rim's sides where the picture itself steps by over 15 of 255 in every colour, the same way, within 1 px."""
    v, blind, sides = v / 257, 0, 0
    for i, j in np.argwhere(m > 0):
        for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            if m[i + di, j + dj]:
                continue
            sides += 1                                  # the light goes up by the block from outside to inside, or down
            steps = [up * (v[i + a, j + b] - v[i + di + a, j + dj + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            blind += np.max(steps, 0).min() > 15
    return blind / sides


def found(*what, **more):
    """Whether an edge is named. A call that could not look refuses to say none: here a plant was not named then, and that is what is counted."""
    try:
        return bool(new_edges(*what, **more))
    except ValueError as why:
        if not str(why).startswith('Not known: no sharp shot'):
            raise
        return False


def controls(name, a, allowed, seed, shot):
    lot = np.random.default_rng(seed)
    at = places(a, allowed, lot)
    said = {'planted, 25 steps': 0, 'the same faded over 8 px': 0, 'moved by half a px': 0, 'moved by 2 px': 0}
    blind, silent = 0, []
    for k, (y, x) in enumerate(at):
        c = np.s_[y - HALF - 12:y + HALF + 12, x - HALF - 12:x + HALF + 12]
        v = np.asarray(a[c][..., :3], np.float32)
        h, w = SHAPES[k % 3]
        m = np.zeros(v.shape[:2], np.float32)
        m[32 - h // 2:32 - h // 2 + h, 32 - w // 2:32 - w // 2 + w] = 1
        soft = np.clip(1 - cv2.distanceTransform((m == 0).astype(np.uint8), cv2.DIST_L2, 5) / 8, 0, 1)
        up = 25 * 257 * (1 if k % 2 else -1)
        move = lambda by: cv2.warpAffine(v, np.float32([[1, 0, by], [0, 1, by]]), v.shape[1::-1], flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        on = np.zeros(v.shape[:2], bool)
        on[12:-12, 12:-12] = True
        more = {'sharp': codes(v)} if shot else {}
        for what, new in zip(said, (v + up * m[..., None], v + up * soft[..., None], move(.5), move(2))):
            hit = found(codes(v), codes(new), inside=on, **more)
            said[what] += hit
            if what.startswith('planted'):
                share = rim_blind(v, m, np.sign(up))
                blind += share >= .5
                if not hit:
                    silent.append(f'({x}, {y}) {h} x {w}, rim blind at {100 * share:.0f} %' + ('' if share >= .5 else ', NOT BLIND'))
    print(f'{name}, seed {seed}: of {len(at)} places by lot named {said}; plants that lie blind {blind}', flush=True)
    print('   missed:', '; '.join(silent) or 'none', flush=True)


def own_blocks(name, a, asked, seed):
    """R8c. `a`: codes, its own shot; `asked`: which px."""
    lot, v = np.random.default_rng(seed), a.astype(np.float32) / 257
    top, low = v.max(-1), v.min(-1)
    begun = time.perf_counter()
    r = new_edges(a, a, a, inside=asked)
    took = time.perf_counter() - begun
    with mock.patch.object(E, 'MANY', 0):
        begun = time.perf_counter()
        new_edges(a, a, a, inside=asked)
        bare = time.perf_counter() - begun
    said = sum(h.found for h in r.hidden)
    fair = lambda blocks: all(asked[c].all() and (top[c] > 2).all() and low[c].min() + h.step >= 0 and top[c].max() + h.step <= 255 for h in blocks for c in [np.s_[h.y:h.y + h.height, h.x:h.x + h.width]])
    out, taken, named = [], np.zeros(asked.shape, bool), 0
    while len(out) < 40:
        h, w = SHAPES[len(out) % 3]
        step = 25 if len(out) % 2 else -25
        y, x = int(lot.integers(0, a.shape[0] - h)), int(lot.integers(0, a.shape[1] - w))
        c = np.s_[y:y + h, x:x + w]
        if not asked[c].all() or taken[c].any() or (top[c] <= 2).any() or low[c].min() + step < 0 or top[c].max() + step > 255:
            continue
        taken[c] = True
        t, l = max(y - 32, 0), max(x - 32, 0)
        part = np.s_[t:y + h + 32, l:x + w + 32]
        new = v[part].copy()
        new[y - t:y - t + h, x - l:x - l + w] += step
        with mock.patch.object(E, 'MANY', 0):                                   # asked for as anybody asks; the call's own blocks are not laid once more
            hit = new_edges(a[part], codes(new * 257), a[part])
        named += any(e.box[0] - 1 <= x - l + w and e.box[0] + e.box[2] + 1 >= x - l and e.box[1] - 1 <= y - t + h and e.box[1] + e.box[3] + 1 >= y - t for e in hit)
        out.append((x, y))
    print(f'{name}, seed {seed}: the call says {said} of {len(r.hidden)}, from outside {named} of 40 are named: {abs(said - named)} apart. Its blocks lay as the line asks: {fair(r.hidden)}. '
          f'With them {took:.1f} s, without {bare:.1f} s', flush=True)
    print('   ' + repr(r).splitlines()[0])
    with mock.patch.object(E, 'STEP', 22.):
        print('   with 22 steps: ' + repr(new_edges(a, a, a, inside=asked)).splitlines()[0])
    black = a.copy()
    y, x = (int(q) for q in np.argwhere(asked)[len(np.argwhere(asked)) // 2])
    black[max(y - 200, 0):y + 200, max(x - 200, 0):x + 200] = 0
    top, low = black.max(-1) / 257, black.min(-1) / 257
    on_black = [(i, j, 8, 8, 25.) for i in range(max(y - 190, 0), y + 180, 30) for j in range(max(x - 190, 0), x + 180, 30)][:40]
    with mock.patch.object(E, 'hide', lambda *_: on_black):
        bad = new_edges(black, black, black, inside=asked)
    print(f'   blocks laid on flat black: found {sum(h.found for h in bad.hidden)} of {len(bad.hidden)}, and by where they lay the test calls it fair: {fair(bad.hidden)}', flush=True)


def main():
    z = np.load(kept / 'beetle-mask.npz')
    (x0, y0), laid = (int(v) for v in z['at']), z['laid']
    c = np.s_[y0:y0 + laid.shape[0], x0:x0 + laid.shape[1]]
    shot = np.load(kept / 'beetle-shot-free.npy', mmap_mode='r')[c]
    b = tifffile.memmap(other, mode='r')
    for seed in (20261229, 20261230):
        controls('black jewel beetle, with the freed shot', shot, laid > .5, seed, True)
        controls('Cyphogastra, the finished picture alone', b, np.ones(b.shape[:2], bool), seed, False)

    lit = np.random.default_rng(20261231)
    while True:
        y, x = int(lit.integers(0, b.shape[0] - 2048)), int(lit.integers(0, b.shape[1] - 2048))
        part = np.array(b[y:y + 2048, x:x + 2048, :3])
        if (part.max(-1) > 2 * 257).mean() > .5:
            break
    own_blocks('black jewel beetle, its mends', np.array(shot[..., :3]), laid > .5, 20261231)
    own_blocks(f'Cyphogastra, 2048 px from {x}, {y}', part, np.ones(part.shape[:2], bool), 20261231)

    was, new, free = tifffile.memmap(old, mode='r')[c], tifffile.memmap(down, mode='r')[c], np.load(kept / 'beetle-mended-free.npy', mmap_mode='r')[c]
    planes = [codes(np.load(f, mmap_mode='r') * 257.) for f in sorted(kept.glob('beetle-plane-[0-9]*.npy'))]          # kept as steps of 255
    at = dict(inside=laid > 0, corner=(x0, y0))
    near = lambda r: [e for e in r if e.box[0] - 29 <= 4324 <= e.box[0] + e.box[2] + 29 and e.box[1] - 29 <= 3228 <= e.box[1] + e.box[3] + 29]
    for name, r in (('against the freed shot', new_edges(was, new, shot, **at)),
                    ('against the freed shot, and that of every plane', new_edges(was, new, shot, planes=planes, **at)),
                    ('with no shot', new_edges(was, new, **at)),
                    ('with no shot, and the giver as it was with nothing held', new_edges(was, new, giver=free, **at)),
                    ('with no shot, and the giver as the finish gave it, its held px in it', new_edges(was, new, giver=new, **at))):
        print(f'the turned-down picture {name}: ' + repr(r).splitlines()[0])
        for read in ('count', 'sides', 'edges'):
            try:
                got = getattr(r, read, 0)
                print(f'   .{read}:', len(got) if read == 'edges' else got, end='')
            except ValueError as why:
                print(f'   .{read}: refused, {str(why)[:30]}', end='')
        try:
            some = near(r)
            print(f'\n   within 29 px of 4324, 3228: {len(some)}', [(e.x, e.y, e.sides, e.step, e.kind) for e in some[:3]], flush=True)
        except ValueError as why:
            print(f'\n   within 29 px of 4324, 3228: refused, {str(why)[:30]}', flush=True)


if __name__ == '__main__':
    main()
