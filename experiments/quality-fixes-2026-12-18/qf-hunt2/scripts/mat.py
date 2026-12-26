"""The hunt's material, all read only. Every array is handed out upright; places are x, y in upright master px.

SUBJECTS with a kept window: beetle (the black jewel beetle), scarab (the green scarab), dragonfly.
FINALS: the owner's chosen pictures, 16 bit as shown: beetle, scarab (its own frame: see frame()), second (the second jewel beetle; no window).

    corner(s)              x, y of the window's first px
    plane(s, k)            placed plane k over the whole window, camera colours, DN above black, float32 (reads about 80 MB)
    finished(s, arm)       the window merged and finished, linear, 1.0 = 14848 DN: 'today' or 'today-no-layer' (memory-mapped)
    seen(s, arm, tone)     the same through Develop, 8 bit: tone 'as-developed' or 'bright' (2 stops) or 'dark' (memory-mapped)
    linear(s, x, y, w, h)  a crop of the whole linear master, f32, camera light after the finish
    final(s, x, y, w, h)   a crop of the owner's chosen picture, 16 bit, in ITS OWN px; frame(s) adds to master px
    energy(s)              [plane, row, column]: fine structure of green in cells of 16 px, over the plane's own noise; row, column of the window
    sharp(s, x, y)         the window index k of the plane with the most fine structure round there
    shot(s, k, x, y, w, h) a crop of plane k in the colours of finished(), without restoration: the single sharp shot
    show(a, stops)         linear light as 8 bit sRGB, plainly: the same display for a shot and for the merge
    row(cells, titles, zoom) cells of one size, side by side, each pixel doubled, a title over each
"""
import os
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/root')
try:                                                      # this PC's own hard limit, where it is there
    import memguard
    memguard.limit(2.5)
except ImportError:
    pass
for _n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):    # before numpy: 32 threads would reserve 1.5 GB each process
    os.environ.setdefault(_n, '4')

import json
import pathlib
import threading
import time

import numpy as np
import psutil
import tifffile

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
G = pathlib.Path('G:/strehl-work')
STORE = G / 'tb3-window/store3'
FIN = G / 'qf-glintrule/fin'
SHARED = G / 'qf-hunt2/shared'
SUBJECTS = ('beetle', 'scarab', 'dragonfly')
MASTER = {'beetle': G / 'qf-pitfloor/masters/be-off/master.tiff', 'scarab': G / 'qf-glintring/out/unset-gs/master.tiff',
          'dragonfly': G / 'qf-glintring/out/unset-dfly/master.tiff',
          'second': G / 'agent-develop-cyphogastra/src/ring-floor-hits/master.tiff'}
F = G / 'finals-2026-12-24'
FINAL = {'beetle': next(F.glob('ste*.tiff')), 'scarab': F / 'green-scarab-a2.tif', 'second': next(F.glob('cyp*.tiff'))}
WHITE = 14848.
# Camera colours to the master's (linear BT.709), fitted by least squares on 9 px means of the merge before and after the finish:
# good enough to look with, not exact.
MATRIX = {'beetle': [[2.747, -.318, -.506], [-.22, 1.66, -1.174], [.004, -.423, 3.759]],
          'scarab': [[2.673, -.303, -.486], [-.265, 1.613, -1.141], [-.117, -.332, 3.522]],
          'dragonfly': [[2.646, -.27, -.562], [-.29, 1.657, -1.203], [-.04, -.375, 3.653]]}


def guard(gb=2.5, floor=10):
    """Ends this process if it holds over `gb`, or if the PC has under `floor` GB of real memory left."""
    me = psutil.Process()

    def watch():
        while True:
            if me.memory_info().private > gb * 2**30 or psutil.virtual_memory().available < floor * 2**30:
                print('STOPPED by the memory guard', flush=True)
                os._exit(9)
            time.sleep(.3)
    threading.Thread(target=watch, daemon=True).start()
    _slot()


_held = []


def _slot(slots=4):
    """At most four of this lane's jobs at once: waits for one of four byte locks, which Windows frees when the process ends."""
    import msvcrt
    if _held:
        return
    f = open(G / 'qf-hunt2/shared/slots.bin', 'a+b')
    told = False
    while True:
        for q in range(slots):
            try:
                f.seek(q)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                _held.append(f)
                return
            except OSError:
                pass
        if not told:
            print('waiting for one of four slots', flush=True)
            told = True
        time.sleep(2)


_w = {}


def _window(s):
    if s not in _w:
        from bench import Window
        _w[s] = Window(STORE / s, turn=1).wide
    return _w[s]


def corner(s):
    return _window(s).where(0, 0)


def shape(s):
    return _window(s).shape


def count(s):
    return len(_window(s).frames)


def plane(s, k):
    return _window(s).planes[k]


def variance(s, k):
    return _window(s).variance[k]


def finished(s, arm='today'):
    a = np.load(FIN / s / (arm + '.npy'), mmap_mode='r')
    return np.rot90(a, 1)


def seen(s, arm='today', tone='as-developed'):
    return np.load(FIN / s / 'seen' / f'{arm}-{tone}.npy', mmap_mode='r')


def linear(s, x, y, w, h):
    a = tifffile.memmap(MASTER[s], mode='r')              # lying, 6336 x 9504
    return np.rot90(np.array(a[x:x + w, a.shape[1] - y - h:a.shape[1] - y]), 1)


_final = {}


def final(s, x, y, w, h):
    if s not in _final:
        p = FINAL[s]
        if s == 'scarab':                                   # packed: unpacked once to a scratch file
            q = SHARED / 'scarab-final.npy'
            if not q.exists():
                np.save(q, tifffile.imread(p))
            _final[s] = np.load(q, mmap_mode='r')
        else:
            _final[s] = tifffile.memmap(p, mode='r')
    return np.array(_final[s][y:y + h, x:x + w])


def final_shape(s):
    final(s, 0, 0, 1, 1)
    return _final[s].shape[:2]


def frame(s):
    """What to add to a px of the chosen picture to get the master px."""
    return tuple(json.loads((SHARED / 'frames.json').read_text())[s])


def energy(s):
    return np.load(SHARED / f'energy-{s}.npy', mmap_mode='r')


def sharp(s, x, y, reach=1):
    X, Y = corner(s)
    i, j = (y - Y) // 16, (x - X) // 16
    return int(energy(s)[:, max(i - reach, 0):i + reach + 1, max(j - reach, 0):j + reach + 1].sum((1, 2)).argmax())


def shot(s, k, x, y, w, h):
    X, Y = corner(s)
    return (plane(s, k)[y - Y:y - Y + h, x - X:x - X + w] / WHITE) @ np.array(MATRIX[s], 'f4').T


def show(a, stops=0.):
    v = np.clip(np.asarray(a, 'f4') * 2**stops, 0, 1)
    return (np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055) * 255 + .5).astype(np.uint8)


def row(cells, titles, zoom=3):
    import cv2
    out = []
    for c, t in zip(cells, titles):
        c = np.ascontiguousarray(c).repeat(zoom, 0).repeat(zoom, 1)
        c = np.pad(c, ((20, 2), (0, 3), (0, 0)), constant_values=60)
        out.append(cv2.putText(c.copy(), t, (4, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA))
    return np.hstack(out)


if __name__ == '__main__':
    import cv2
    guard(6)
    SHARED.mkdir(exist_ok=True)
    if sys.argv[1] == 'energy':
        for s in SUBJECTS:
            H, W = shape(s)
            E = np.zeros((count(s), H // 16, W // 16), 'f4')
            for k in range(count(s)):
                p, v = _window(s)._both(k)
                g = p[..., 1]
                d = g - cv2.GaussianBlur(g, (0, 0), 2)
                e = np.minimum(d * d / np.maximum(v, 1), 1e4)[:H // 16 * 16, :W // 16 * 16]
                E[k] = e.reshape(H // 16, 16, W // 16, 16).mean((1, 3))
            np.save(SHARED / f'energy-{s}.npy', E)
            print(s, E.shape, corner(s), shape(s), flush=True)
    elif sys.argv[1] == 'check':
        for s in SUBJECTS:
            X, Y = corner(s)
            H, W = shape(s)
            a = finished(s)[H // 2:H // 2 + 300, W // 2:W // 2 + 300]
            b = linear(s, X + W // 2, Y + H // 2, 300, 300)
            q = _window(s).whole[H // 2:H // 2 + 300, W // 2:W // 2 + 300] / WHITE
            c = lambda u, v: np.corrcoef(u[..., 1].ravel(), v[..., 1].ravel())[0, 1]
            print(s, 'corner', (X, Y), 'h, w', (H, W), 'finished ~ master %.4f' % c(a, b), 'ratio %.4f' % (np.median(b) / np.median(a)), 'finished ~ whole %.4f' % c(a, q), flush=True)
        for s in FINAL:
            print(s, 'chosen picture h, w', final_shape(s))
