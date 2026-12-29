"""The third round's lines on the kept windows of the green scarab: python -B lines-3.py <B|C|D|E|G|H|K|N> [main]

B: a mend made anew, on the graphics card. C, E: what `lost` says of places. D, H: `fallen`. N: `nearer`. G: `sharpest`. K: `lay` with px of a second merge. With `main` the bench of another tree is asked, NEAR_MAIN, for the
failing inputs. Read: three kept windows, and copies of what the picture lane left, NEAR_INPUTS: its merges, its mends and its finished pictures."""
import os
import pathlib
import sys
if 'main' in sys.argv:
    sys.path.insert(0, os.environ['NEAR_MAIN'])
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import json                                                                     # noqa: E402
import types                                                                    # noqa: E402
HERE = pathlib.Path(__file__).resolve().parent
if 'main' not in sys.argv:
    sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402
from bench import fold, lost, render, window                                    # noqa: E402
KEPT = pathlib.Path(os.environ.get('NEAR_WINDOWS', 'G:/strehl-work/tb3-window/store3'))
INPUTS = pathlib.Path(os.environ.get('NEAR_INPUTS', 'G:/strehl-work/tb-near2/in'))
OUT = pathlib.Path(os.environ.get('NEAR_OUT', 'G:/strehl-work/tb-near2/out'))
WINDOWS = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}
ONE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole'}
Y = -181                                                                        # the first row of the finished pictures in the upright merge is 181
SPECKS = (3184, 1486), (3166, 1486), (3642, 2225)                               # that the review found dimmed
MEND = 3176, 1508                                                               # the mend that dimmed the first two
CUT = {'three': {(3396, 2192): (3413, 2201), (3388, 2524): (3411, 2519), (3812, 2640): (3839, 2653)}, 'two': {(2284, 2736): (2289, 2763), (2112, 3196): (2087, 3180)}}
DISCS = {'one': [(4616, 4544), (4632, 4816), (4520, 4812), (4560, 4644), (4576, 5012), (4304, 4972), (4528, 4508), (4252, 4668), (4104, 4532)], 'three': [(4224, 2400)]}


def opened(name, off=256):
    """A kept window, less `off` px at each cut edge, as the picture lane has it."""
    w = window(KEPT / WINDOWS[name])
    if hasattr(type(w), 'inner'):
        return w.inner
    w = w.wide                                                                  # main has no word for it
    x, y, a, b = w._rect
    W, H = w._size
    left, top, right, low = (off if x else 0), (off if y else 0), (off if x + a < W else 0), (off if y + b < H else 0)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    return w


def room(gb=12):
    """Waits until this PC can still promise so many GB of memory: the limit of this lane for a fold."""
    import ctypes
    import time

    class Status(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in ('ram', 'free', 'limit', 'left', 'v', 'w', 'x')]
    while True:
        s = Status(size=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        if s.left > gb * 1e9:
            return
        time.sleep(15)


def rows(name):
    return json.loads((INPUTS / f'mends-{name}-chosen.json').read_text())['rows']


def kept():
    """[(window, (x, y))] of the 195 places that the picture lane took, in the order of its own list."""
    return [(name, tuple(p[:2])) for name, some in json.loads((INPUTS / 'kept.json').read_text()).items() for p in some]


def merge(name):
    return np.load(INPUTS / f'base-{name}.npy')


def mended(name):
    """The merge with the picture lane's mends in it, over the place of the window."""
    with np.load(INPUTS / f'mends-{name}-chosen.npz') as z:
        return z['light']


def finished(which):
    return np.load(INPUTS / f'finished-{which}.npy', mmap_mode='r')


def high(a, x, y):
    """The review's measure: how high a point stands in each colour, over the ring round it, the best within 1 px. `a`: 41 x 41 px about it."""
    i, j = np.mgrid[-6:7, -6:7]
    r = np.hypot(i, j)
    k = ((r < 1.3) / (r < 1.3).sum() - ((r > 2.8) & (r < 5.6)) / ((r > 2.8) & (r < 5.6)).sum()).astype(np.float32)
    return cv2.filter2D(np.ascontiguousarray(a, np.float32), cv2.CV_32F, k)[19:22, 19:22].max((0, 1))


def B():
    """The mend at 3176,1508 made again: the specks in the merge before and after, and what the answer says."""
    w, v = opened('three'), merge('three')
    x0, y0 = w.where(0, 0)
    found = lost(w, at='grid', master=v, most=None)
    one = found.only(next(k for k, p in enumerate(found.places) if (p.x, p.y) == MEND))
    name = 'main' if 'main' in sys.argv else 'head'
    for how, inside, planes in (('what lost gave', one, None), ('a list', [(*MEND, 33, 78)], None), ('planes 78 to 81 by hand', [(*MEND, 33)], range(78, 82))):
        room()
        with render.held('tb-near2 line B', need=14):
            a = fold(w, ONE, inside=inside, planes=planes, into=v, filled_by=w.build)
        print(f'\n{how}: planes {a.near[0].planes}')
        for x, y in SPECKS[:2]:
            s = np.s_[y - y0 - 20:y - y0 + 21, x - x0 - 20:x - x0 + 21]
            root = lambda q: np.sqrt(np.maximum(q, 0) + 4.5)
            before, after = high(root(v[s]), x, y), high(root(a.light[s]), x, y)
            print(f'  {x},{y} red green blue: before {before.round(2)}, after {after.round(2)}, kept {(after / before).round(2)}')
        print('  the answer:', repr(a))
        np.savez(OUT / f'line-b-{name}-{how.split()[-1]}.npz', light=a.light, laid=a.laid)


def places():
    """What `lost` says of every place that the picture lane judged, kept for lines C and E."""
    out = {}
    for name in WINDOWS:
        found = lost(opened(name), at='grid', master=merge(name), most=None)
        out[name] = [[int(p.x), int(p.y), int(p.r), int(p.plane), p.kept, p.strength, p.crisp, getattr(p, 'doubt', None), getattr(p, 'cut', None)] for p in found.places]
        print(name, len(found), 'places', flush=True)
    return out


def told():
    file = OUT / f'places-{"main" if "main" in sys.argv else "head"}.json'
    if not file.is_file():
        file.write_text(json.dumps(places()))
    return {name: {(p[0], p[1]): p for p in some} for name, some in json.loads(file.read_text()).items()}


def C():
    say = told()
    for name, some in CUT.items():
        for mend, border in some.items():
            print(border, 'of the place', mend, ': cut:', repr(say[name][mend][8]))
    rest = [say[name][p] for name, p in kept() if p not in CUT.get(name, {})]
    print('of the', len(rest), 'others are called cut', sum(bool(p[8]) for p in rest))


def E():
    say = told()
    print('discs named doubtful:', sum(bool(say[n][p][7]) for n, some in DISCS.items() for p in some), 'of', sum(map(len, DISCS.values())))
    real = kept()
    lot = np.random.default_rng(20261228).choice(len(real), 40, replace=False)
    print('of 40 real ones by lot, named so:', sum(bool(say[real[k][0]][real[k][1]][7]) for k in lot), '; of all', len(real), ':', sum(bool(say[n][p][7]) for n, p in real))


def D():
    """`fallen`: the first candidate against the newer final, the newer final against itself, and a speck of 3 px beside a red band that is planted and taken out."""
    from bench import fallen
    new, first = finished('newer'), finished('candidate')
    print('the newer final against itself:', len(fallen(new, new, corner=(0, -Y))), 'named', flush=True)
    i, j = 2600, 3000
    band = np.array(new[i - 40:i + 41, j - 40:j + 41])
    band[:, 44:50, 0] = 200 * 257                                                   # in both pictures
    speck = band.copy()
    y, x = np.mgrid[-6:7, -6:7]
    speck[34:47, 34:47, 1] = np.clip(speck[34:47, 34:47, 1] + 40 * 257 * np.exp(-(y * y + x * x) / 2 / 1.1 ** 2), 0, 65535)
    print('planted:', [p for p in fallen(speck, band, corner=(j - 40, i - 40 - Y)).all], flush=True)
    f = fallen(new, first, shots=[opened(name) for name in WINDOWS], merges=[(merge(name), mended(name)) for name in WINDOWS], corner=(0, -Y))
    print(f)
    for x, y in SPECKS:
        got = [(n, p) for n, p in enumerate(f.all) if np.hypot(p.x - x, p.y - y) < 4]
        print(f'{x},{y}:', '; '.join(f'number {n + 1} of {len(f)}, {p}' for n, p in got) or 'NOT NAMED')
    f.save(OUT / f'fallen-{os.getpid()}.png')


# of the later review of the same beetle, with the grid taken out: what its reader found by single planes, by hand
SIDES = {'fell and is real': [(2566, 2980, 'green'), (2915, 2203, 'red'), (4204, 4238, 'green'), (3922, 5321, 'blue'), (3918, 5328, 'blue'), (2574, 2991, 'blue'), (2572, 2959, 'blue'),
                              (3919, 5506, 'green'), (3926, 5507, 'green'), (4063, 5279, 'blue'), (4068, 5270, 'green')], 'added and is false': [(2606, 2824, 'green'), (4068, 5267, 'any')],
         'no shot is kept here, nobody can say': [(3110, 5583, 'green'), (2496, 4511, 'green'), (2368, 4507, 'green'), (3348, 5711, 'blue')]}


def H():
    """`fallen`, both ways: the candidate without the grid, and the file with both changes, against the newer final. The first is a merge of its own, and the planes are held against the two
    masters; of the other two only the pictures are kept, and there nothing can be called false."""
    from bench import fallen, stack
    from bench.photograph import opened as pixels
    new, shots = finished('newer'), [window(KEPT / name).wide for name in WINDOWS.values()]
    for what, file in (('without the grid', 'G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid/green-scarab-a2-no-grid-CANDIDATE.tif'),
                       ('both changes', 'G:/strehl-work/qf-mends/both/green-scarab-a2-no-grid-and-mended-CANDIDATE.tif'), ('the second round', 'G:/strehl-work/qf-mends/both-2/green-scarab-a2-no-grid-and-mended-CANDIDATE.tif')):
        if sys.argv[2:] and what not in sys.argv[2:]:
            continue
        under = [stack(m) for m in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', 'G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid/merge/master.tiff')] if what == 'without the grid' else None
        f = fallen(new, np.asarray(pixels(file))[:, 44:44 + new.shape[1]], shots=shots, merges=under and tuple(under), corner=(0, -Y))
        print(f'== {what}: {f.counts}\n{f}', flush=True)
        for says, places in SIDES.items():
            for x, y, colour in places:
                got = {p.says for p in f.all if np.hypot(p.x - x, p.y - y) < 6 and colour in ('any', p.colour)}
                print(f'{x},{y} {colour}, by the review {says!r}: {" and ".join(got) or "not named"}')
        f.save(OUT / f'sides-{what.split()[0]}-{os.getpid()}.png')


def K():
    """`lay` with px of another merge: the merge without the grid, laid by its own mask into the finish of the newer final, against that lane's whole picture of the merge without the grid."""
    from bench import fallen, stack, through
    from bench.photograph import opened as pixels
    said = json.loads(pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json').read_text('utf-8'))
    there = pathlib.Path('G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid')
    t = through('green-scarab-a2', on=stack('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff'), **said)
    other = stack(str(there / 'merge/master.tiff'))
    mask = np.load(there / 'merge/mask.npy', mmap_mode='r')
    print('mask', mask.shape, mask.dtype, 'the photograph', t.S.size, flush=True)
    got = t.lay((other, np.float32(np.asarray(mask) > 0)))                         # that merge is mixed by this mask already: its px are taken whole
    print(got)
    a, b = t.codes, got.codes
    on = np.asarray(mask)[t.corner[1]:t.corner[1] + a.shape[0], t.corner[0]:t.corner[0] + a.shape[1]] > 0
    near = cv2.dilate(on.astype(np.uint8), np.ones((97, 97), np.uint8)) > 0
    far = lambda u, v: np.concatenate([np.abs(np.asarray(u[y:y + 512], np.int32) - v[y:y + 512]).max(2) for y in range(0, a.shape[0], 512)])
    d = far(a, b)
    print(f'the lay moved {int((d[on] > 257).sum())} px of the mask by over a step of 255, and {int((d[~near] > 0).sum())} px farther than 48 from it at all')
    whole = np.asarray(pixels(there / 'green-scarab-a2-no-grid-CANDIDATE.tif'))[:, 44:44 + a.shape[1]]
    e = far(b, whole)
    print(f'held against that lane\'s candidate, in the mask: at most {e[on].max() / 257:.2f}, {int((e[on] > 257).sum())} px over one')
    text = (HERE.parents[1] / 'quality-fixes-2026-12-18/qf-stripes/README.md').read_text('utf-8')
    i, j = np.nonzero((e > 257) & on)                                              # that lane gave specks back by hand after its merge: they lie in no master
    specks = [(int(x) - 44 - t.corner[0], int(y) + 181 - t.corner[1]) for x, y in __import__('re').findall(r'\| (\d{4}),(\d{4}) \| \d+ \| \d+ \|', text)]
    off = np.min([np.hypot(i - y, j - x) for x, y in specks], 0) if len(i) else np.zeros(0)
    print(f'of those {int((off > 14).sum())} lie farther than 14 px from the {len(specks)} specks that it gave back by hand; there at most {max(e[i[off > 14], j[off > 14]], default=0) / 257:.2f}', flush=True)
    if sys.argv[2:]:                                                               # a new folder: the whole case, with the finish's own files
        to = pathlib.Path(sys.argv[2])
        to.mkdir()
        files = got.files(to / 'files')
        print([p.name for p in files], 'the same px as the picture:', np.array_equal(np.asarray(pixels(files[0]))[-a.shape[0]:, 44:44 + a.shape[1]], got.codes), flush=True)
        try:
            got.files(to / 'files')
        except FileExistsError as why:
            print('a second time:', why)
        f = fallen(t, got, shots=[window(KEPT / name, turn=1).wide for name in WINDOWS.values()], merges=(t.S, other))
        print(f)
        f.save(to / 'what-fell-and-what-was-added.png')


def N():
    """`nearer`: the 195 mends of the picture lane's first candidate, against the newer final: in the merges, and in the finished pictures against that lane's finished shots."""
    import collections
    from bench import nearer
    r, all_, sums = {(name, r['x'], r['y']): r['r'] for name in WINDOWS for r in rows(name)}, collections.Counter(), collections.Counter()
    for name in WINDOWS:
        f = nearer(merge(name), mended(name), [(*at, r[name, *at]) for n, at in kept() if n == name], shots=opened(name))
        print(f'== the merges of the window {name}: {f.count}, controls {f.controls}\n{f}', flush=True)
        all_.update(f.count)
        sums.update({f'{k} passes' for k in f.blind})
        f.save(OUT / f'nearer-{name}-{os.getpid()}.json')
    print('== all, in the merges:', dict(all_), 'blind windows:', dict(sums))
    f = nearer(finished('newer'), finished('candidate'), [(*at, r[name, *at]) for name, at in kept()], shots=[opened(name) for name in WINDOWS], sharp=finished('shots-whole'), corner=(0, -Y))
    print(f'== the finished pictures: {f.count}, controls {f.controls}\n{f}')


def G():
    """How sharp each thing ever gets, on the outline review's 8 blurred things and 180 real pieces; and the sharpest shot of ten mended places by lot, beside the picture lane's own."""
    import time
    from bench import sharpest
    from bench.sharpest import Shot
    with np.load(INPUTS / 'places.npz') as z:                                   # of the outline's second lane: a box and its px for each
        lots = {}
        for kind in ('blurred', 'lot'):
            px, at, lots[kind] = np.unpackbits(z[f'scarab {kind} px']).astype(bool), 0, []
            for x, y, w, h in z[f'scarab {kind} box'].tolist():
                lots[kind].append((x, y, px[at:at + w * h].reshape(h, w)))
                at += w * h
    told = {}
    for name in (sys.argv[2:] or ('two', 'one', 'three')):
        w, began = window(KEPT / WINDOWS[name]).wide, time.perf_counter()
        s = sharpest(w)
        print(name, s, f'{time.perf_counter() - began:.0f} s beside other work', flush=True)
        (x0, y0), (H, W) = w.where(0, 0), w.shape
        for kind, some in lots.items():
            for n, (x, y, m) in enumerate(some):
                if (kind, n) not in told and x0 <= x and x + m.shape[1] <= x0 + W and y0 <= y and y + m.shape[0] <= y0 + H:
                    told[kind, n] = s.thing(m, at=(x, y))
        s.save(OUT / f'sharpest-{name}-{os.getpid()}.png')
        np.savez(OUT / f'sharpest-{name}.npz', at=w.where(0, 0), **{f'{k} {c}': getattr(s, k)[c] for k in ('times', 'fine', 'plane') for c in s.times})
        del s
    for kind in lots:
        some = [t for (k, _), t in told.items() if k == kind]
        print(kind, len(some), 'in the windows:', {a: sum(t.answer == a for t in some) for a in ('never sharp', 'sharp', 'cannot tell')},
              '; the never sharp ones, times and fine:', sorted((t.times, t.fine) for t in some if t.answer == 'never sharp'))
    every = [(name, r) for name in WINDOWS for r in rows(name) if r['kind'] == 'glint']
    lot = np.random.default_rng(20261229).choice(len(every), 10, replace=False)
    pics = []
    for name, r in (every[k] for k in sorted(lot)):
        w = opened(name)
        a, theirs = Shot(w, (r['x'], r['y'], r['r'])), w.numbers.index(r['shot'])
        box = np.s_[a.corner[1] - w.where(0, 0)[1]:, a.corner[0] - w.where(0, 0)[0]:]
        v = np.asarray(w.planes[theirs][box][:a.light.shape[0], :a.light.shape[1]], np.float32)
        from bench.sharpest import choose
        m = np.hypot(*(np.indices(v.shape[:2]) - v.shape[0] // 2)) <= r['r']
        part = types.SimpleNamespace(numbers=[0], planes=[v])
        own = types.SimpleNamespace(numbers=[0], planes=[a.light])
        has = [choose(q, [(np.s_[:, :], m)])[0][1][0] for q in (part, own)]
        print(f'{r["x"]},{r["y"]}: the lane took plane {r["shot"]}, the call {a.plane}; the lane\'s has {has[0] / has[1]:.2f} of the fine detail of the call\'s. {a.why}')
        white = np.percentile(a.light, 99)
        c = 40
        pics.append(np.hstack([np.pad(np.clip(np.sqrt(np.maximum(q, 0) / white), 0, 1) * 255, ((0, 2 * c), (0, 2 * c), (0, 0)))[:2 * c, :2 * c] for q in (v, a.light)]))
    cv2.imwrite(str(OUT / 'shots-by-lot.png'), cv2.resize(np.vstack(pics).astype(np.uint8)[..., ::-1], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))


if __name__ == '__main__':
    {'B': B, 'C': C, 'D': D, 'E': E, 'G': G, 'H': H, 'K': K, 'N': N}[sys.argv[1]]()
