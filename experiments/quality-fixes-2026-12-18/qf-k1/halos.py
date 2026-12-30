"""Which step of the finish draws the halos at rows 5 and 6? And the reader's table of the pink spots once more. Lines: pass-lines-halos.md. For this photograph only. No fold.

    python -B halos.py pink          how many px are pink at the two spots, in every source
    python -B halos.py light         the finish's own light of arms 1 and 3 (the engine's finish of the window, with its turn in the queue)
    python -B halos.py patch CASE    `patches.py` of the finish, unchanged, over that light: P, moved or own
    python -B halos.py lay           the last row of the finish over the three
    python -B halos.py count

It writes into this lane's scratch alone, and takes its two whole-frame files away again."""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import os
import pathlib
import runpy

import cv2
import numpy as np

AT, SIDE = F.AT, F.SIDE
OUT, MADE = F.MINE / 'halos', pathlib.Path(__file__).resolve().parents[3] / 'finishes/black-jewel-beetle-b-deep'
FILES = {'second': 'G:/strehl-work/finals-2026-12-26-second-read/sternocera-b-deep.tiff', 'chosen': 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff'}
D1, KEPT = 'G:/strehl-work/qf-strayplanes/d1/', 'G:/strehl-work/qf-mends2/edges-whole-2/'
FREE = {'arm 1': D1 + 'free-1.npy', 'arm 2': D1 + 'free-2.npy', 'arm 3': F.MINE / 'p3/free-3.npy', 'arm 4': F.MINE / 'p3/free-4.npy', 'shot 1': KEPT + 'rim-shot-one.npy', 'shot 2': KEPT + 'rim-shot-two.npy'}
CASES = {'P': ('3', 0), 'moved': ('3', 48), 'own': ('1', None)}                 # the fold, and how far the chosen map is moved; None: no map is given
ROWS = {'5': (3644, 3802), '6': (3618, 3520)}
SPOTS = {'row 1': (5274, 3954, 25), 'the second spot': (3981, 3614, 12)}


def source(n):
    """[the px, the address of the first]"""
    if n in FILES:
        import tifffile
        with tifffile.TiffFile(FILES[n]) as t:
            p = t.pages[0]
            assert p.is_memmappable
            return np.memmap(FILES[n], p.dtype.newbyteorder(t.byteorder), 'r', p.dataoffsets[0], p.shape), (0, 0)
    return np.load(FREE.get(n, OUT / f'free-{n}.npy'), mmap_mode='r'), AT


def cut(n, x, y, r):
    v, (a, b) = source(n)
    return np.asarray(v[y - b - r:y - b + r, x - a - r:x - a + r, :3], np.float32) / 257


def far(r):
    i, j = np.mgrid[-r:r, -r:r]
    return np.hypot(i, j)


def pink():
    got = {}
    for spot, (x, y, r) in SPOTS.items():
        for n in (*FILES, *FREE):
            v = cut(n, x, y, r + 5)
            got[spot, n] = int((((v[..., 0] + v[..., 2]) / 2 - v[..., 1] > 50) & (far(r + 5) <= r)).sum())
        print(spot, 'px over 50 steps pink', {n: got[spot, n] for n in (*FILES, *FREE)})
    ok = [min(got[s, 'arm 2'], got[s, 'arm 3']) >= k * max(got[s, 'arm 1'], got[s, 'arm 4'], 1) for s, k in (('row 1', 10), ('the second spot', 3))]
    print('row 1, the second spot: the second read\'s own?', ok)


def light():
    import arms as A
    from bench import finish as carry
    w = A.P.opened()
    for arm, f in (('1', D1 + 'arm-1.npz'), ('3', F.MINE / 'p3/arm-3.npz')):
        with np.load(f) as z:
            merge = z['light']
        with A.P.held(f'finish light {arm}'):
            F.no_flag()
            v = carry(w, A.P.AFTER, light=merge, **A.P.as_of(w))
        np.save(OUT / f'light-{arm}.npy', np.asarray(v.light, np.float32))
        print('kept the light of arm', arm, v.light.shape, flush=True)


def patch(case):
    import tifffile
    import arms as A
    arm, moved = CASES[case]
    work = OUT / f'work-{case}'
    work.mkdir()
    m = tifffile.memmap(A.P.MASTER, mode='r')
    wide, high = m.shape[:2]
    up = np.lib.format.open_memmap(work / 'pink-off.npy', mode='w+', dtype=np.float32, shape=(high, wide, 3))
    for y in range(0, wide, 256):                                               # stood upright as prep.py does it. No fill and no cover lies near the two places
        up[:, y:y + 256] = np.rot90(np.asarray(m[y:y + 256, :, :3]), 1)
    on = np.s_[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE]
    was, new = np.array(up[on]), np.load(OUT / f'light-{arm}.npy')
    off = np.abs(was - new).max(-1)
    print(case, 'arm', arm, '; the finish\'s light of the fold against the master there: px that differ by over 1 in 1,000 of full light', round(float((off > .001).mean()), 4))
    up[on] = new
    up.flush()
    del up, m, was, off
    if moved is not None:
        L = cv2.imread(str(MADE / 'chosen/laid.png'), 0)
        assert L.shape == (high, wide)
        cv2.imwrite(str(work / 'chosen-laid.png'), np.roll(L, moved, 1))
    os.environ['REMAKE_WORK'] = str(work)
    sys.path.insert(0, str(MADE))
    runpy.run_path(str(MADE / 'patches.py'), run_name='__main__')
    np.save(OUT / f'patched-{case}.npy', np.array(np.load(work / 'clean-deep.npy', mmap_mode='r')[on]))
    np.save(OUT / f'where-{case}.npy', cv2.imread(str(work / 'laid.png'), 0)[on])
    print(case, 'patched')


def lay():
    import shutil

    import arms as A
    from bench import _whose, stack, through
    from bench.finish import Finish
    w = A.P.opened()
    t = through(A.P.FINISH, on=stack(A.P.MASTER))
    for case in CASES:
        v = Finish.__new__(Finish)
        v.light, v.marks, v._place_of = np.load(OUT / f'patched-{case}.npy'), ['light of a fold after the finish\'s own row patches'], _whose(w)
        codes = t.lay((w, v), freed=True).codes
        np.save(OUT / f'free-{case}.npy', np.asarray(codes[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE]))
        del codes
        print('laid', case, flush=True)
        shutil.rmtree(OUT / f'work-{case}')                                     # not in patch itself: its program holds the files open to its end


def edge(n, row):
    """The greatest fall of the mean light over 5 px along the reader's way: his px, his two ways."""
    x, y = ROWS[row]
    v = cut(n, x, y, 80)
    if row == '6':
        m = cv2.blur(np.median(v[:, 65:91], 1).mean(1)[:, None], (1, 3))[:, 0]
        return max(float(m[k + 5] - m[k]) for k in range(44, 64))
    m = cv2.blur(np.median(v[60:106], 0).mean(1)[:, None], (1, 3))[:, 0]
    return max(float(m[k] - m[k + 5]) for k in range(82, 100))


def off(a, b, row):
    x, y = ROWS[row]
    return float((np.abs(cut(a, x, y, 60) - cut(b, x, y, 60)).max(-1) > 2)[far(60) <= 60].mean())


def count():
    L = cv2.imread(str(MADE / 'chosen/laid.png'), 0)
    sound = {}
    for row, (x, y) in ROWS.items():
        on = far(60) <= 60
        print(f'\nROW {row}. Within 60 px: share toned on the chosen map', round(float((L[y - 60:y + 60, x - 60:x + 60] > 0)[on].mean()), 3),
              ', by case', {c: round(float((np.load(OUT / f'where-{c}.npy', mmap_mode='r')[y - AT[1] - 60:y - AT[1] + 60, x - AT[0] - 60:x - AT[0] + 60] > 0)[on].mean()), 3) for c in CASES})
        e = {n: edge(n, row) for n in (*FILES, *FREE, *CASES)}
        print('  edge, steps', {n: round(q, 1) for n, q in e.items()})
        base, came = off('arm 3', 'second', row), {}
        for c in ('P', 'moved'):
            share = off(c, 'second', row)
            came[c] = (e[c] - e['arm 3']) / (e['second'] - e['arm 3']) >= 2 / 3, share <= base / 3
            print(f'  {c}: of the way to the file', round((e[c] - e['arm 3']) / (e['second'] - e['arm 3']), 2), '; off the file', round(share, 3), 'where arm 3 is', round(base, 3), came[c])
        own, one = off('own', 'chosen', row), off('arm 1', 'chosen', row)
        good = not any(came['moved']) and (own <= one / 3 or own < .05)
        print('  own: off the chosen file', round(own, 3), 'where arm 1 is', round(one, 3), '; the test counts' if good else '; THE TEST DOES NOT COUNT')
        print(f'  ROW {row}:', 'cannot tell' if not good else 'patches makes the halo' if all(came['P']) else 'in part' if any(came['P']) else 'not this row of the finish')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    {'pink': pink, 'light': light, 'patch': patch, 'lay': lay, 'count': count}[sys.argv[1]](*sys.argv[2:])
