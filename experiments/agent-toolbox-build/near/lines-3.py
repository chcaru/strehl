"""The third round's lines on the kept windows of the green scarab: python -B lines-3.py <A|B|C|D|E> [main]

B: a mend made anew, on the graphics card. C, E: what `lost` says of places. D: `fallen`. With `main` the bench of another tree is asked, NEAR_MAIN, for the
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
    w = window(KEPT / WINDOWS[name]).wide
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


if __name__ == '__main__':
    {'B': B, 'C': C, 'E': E}[sys.argv[1]]()
