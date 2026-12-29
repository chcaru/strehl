"""What the probes of this review share: the guard, the kept windows, and the merges and finished pictures that the picture lanes left. Everything is read only."""
import os
import pathlib
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, os.environ.get('PROBE_BENCH', str(HERE.parents[4] / 'scripts')))
import cv2                                                                      # noqa: E402
import numpy as np                                                              # noqa: E402
KEPT = pathlib.Path('G:/strehl-work/tb3-window/store3')
IN = pathlib.Path('G:/strehl-work/tb-near2/in')
OUT = pathlib.Path('G:/strehl-work/tb-review-near2/out')
NAMES = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}
COL = 'red', 'green', 'blue'
i_, j_ = np.mgrid[-6:7, -6:7]
R = np.hypot(i_, j_)
K = ((R < 1.3) / (R < 1.3).sum() - ((R > 2.8) & (R < 5.6)) / ((R > 2.8) & (R < 5.6)).sum()).astype(np.float32)


def high(a):
    return cv2.filter2D(np.ascontiguousarray(a, np.float32), cv2.CV_32F, K)


root = lambda v: np.sqrt(np.maximum(np.asarray(v, np.float32), 0) + 4.5)
light = lambda r: r * r - 4.5


def load(which):
    """(window, merge as light, finished picture over the place of the window in 16 bits, places (x, y, r) of the lane)"""
    from bench import window
    if which == 'beetle':
        import tifffile
        w = window(KEPT / 'beetle').inner
        import json                                                             # that lane's own merges are gone from its scratch: the window's merge stands for its base, and its places come from its record
        v, some = w.whole, [(m['x'], m['y'], m['r']) for m in json.loads((OUT / 'mends2.json').read_text())['mends']]
        (x, y), (h, wide) = w.where(0, 0), w.shape
        return w, v, np.array(tifffile.imread('G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff')[y:y + h, x:x + wide]), some
    import json
    w, v = window(KEPT / NAMES[which]).inner, np.load(IN / f'base-{which}.npy')
    r = {(q['x'], q['y']): q['r'] for q in json.loads((IN / f'mends-{which}-chosen.json').read_text())['rows']}
    some = [(*p[:2], r[tuple(p[:2])]) for p in json.loads((IN / 'kept.json').read_text())[which]]
    (x, y), (h, wide) = w.where(0, 0), w.shape
    return w, v, np.array(np.load(IN / 'finished-newer.npy', mmap_mode='r')[y - 181:y - 181 + h, x:x + wide]), some
