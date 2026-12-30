"""A stack of the size of a real one, by a thing that says its shape: 131 planes of 9500 x 6300 px. What is said before the first plane, and what a first plane costs this Python.

    python real_size.py SCRIPTS STORE         BENCH_PROGRAM set. It ends at the second plane by an error of its own; no engine folds."""
import pathlib
import sys
import threading
import time

import numpy as np
import psutil

scripts, store = sys.argv[1:3]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

pathlib.Path(store).mkdir(exist_ok=True)
asked, me, most, on = [], psutil.Process(), [0], [True]


class Enough(Exception):
    pass


class Large:
    shape = 131, 6300, 9500, 3

    def __getitem__(self, k):
        print('asked for plane', k, f'; the most so far {most[0] / 1e9:.2f} GB', flush=True)
        if k == 1:
            raise Enough
        lot, out = np.random.default_rng(k), np.empty(self.shape[1:], np.float32)
        for i in range(0, 6300, 100):
            out[i:i + 100] = 1000 + 20 * lot.standard_normal((100, 9500, 3), np.float32)
        return out


def watch():
    while on[0]:
        most[0] = max(most[0], me.memory_info().private)
        time.sleep(.02)


threading.Thread(target=watch, daemon=True).start()
try:
    b.stack_from(Large(), white=14848, noise=20, store=store)
except BaseException as e:
    print('ended with', type(e).__name__, e)
on[0] = False
print(f'one plane is {6300 * 9500 * 12 / 1e9:.2f} GB; this Python held {most[0] / 1e9:.2f} GB at the most; left in the store: {[p.name for p in pathlib.Path(store).iterdir()]}')
A = sys.modules['bench.arrays']
print(f'the memory that the call foretells for the engine: {A._need(6300 * 9500 / 4):.1f} GB; levels {A.levels(3150, 4750)}')
