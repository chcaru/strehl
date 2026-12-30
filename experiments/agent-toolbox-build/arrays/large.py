"""Line 13 of lines.md: 24 planes of 3000 x 2000 px, one by one; the same as one array; and a thing that would draw 131 large planes. BENCH_STORE and BENCH_PROGRAM set:

    python large.py [the other way]          with a word behind it, the planes are held as one array, which must fail"""
import pathlib
import shutil
import sys
import threading
import time

import numpy as np
import psutil

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
import bench                                                            # noqa: E402

N, SHAPE, GB = 24, (2000, 3000, 3), 1e9


class Watch(threading.Thread):
    """The most that this Python and its children held, their own memory (what was committed), twenty times a second."""
    def __init__(self):
        super().__init__(daemon=True)
        self.me, self.on, self.engine = psutil.Process(), True, 0
        self.begun = self.most = self.me.memory_info().vms

    def run(self):
        while self.on:
            self.most = max(self.most, self.me.memory_info().vms)
            for c in self.me.children(recursive=True):
                try:
                    self.engine = max(self.engine, c.memory_info().vms)
                except psutil.Error:
                    pass
            time.sleep(.05)


def plane(k):
    lot = np.random.default_rng(k)
    out = np.empty(SHAPE, np.float32)
    for y in range(0, SHAPE[0], 100):                                   # in strips, so that the drawing itself holds little
        out[y:y + 100] = 1000 + 20 * lot.standard_normal((100, *SHAPE[1:]), np.float32)
    return out


def main(held):
    plane(0)
    bench.window                                                        # all modules are loaded
    __import__("cv2")
    w = Watch()
    w.start()
    if held:
        given = np.empty((N, *SHAPE), np.float32)
        for k in range(N):
            given[k] = plane(k)
    s = bench.stack_from(given if held else (plane(k) for k in range(N)), white=14848, noise=20, what='even ground')
    w.on = False
    w.join()
    need = sys.modules['bench.arrays']._need(SHAPE[0] * SHAPE[1] / 4)
    took = (w.most - w.begun) / GB
    print(f'LINE 13. {"As one array" if held else "One by one"}: this Python held {took:.2f} GB over what it began with; .5 or less: {"passed" if took <= .5 else "NOT MET"}\n'
          f'    the engine held {w.engine / GB:.2f} GB at the most, the forecast was {need:.1f}, and no more than a quarter over it: {"passed" if w.engine / GB <= 1.25 * need else "NOT MET"}')
    shutil.rmtree(s.folder)
    if held:
        return
    asked = []

    class Large:
        shape = 131, 6300, 9500, 3

        def __getitem__(self, k):
            asked.append(k)
            return np.zeros(self.shape[1:], np.float32)
    A = sys.modules['bench.arrays']
    free, A._Room.free = A._Room.free, lambda self: 60e9
    try:
        bench.stack_from(Large(), white=14848, noise=20)
    except (OSError, MemoryError) as e:
        print(f'    131 large planes: {type(e).__name__}: {e}\n    planes that were asked for before: {asked} {"passed" if not asked else "NOT MET"}')
    left = iter([1e9, 1e9, 1e9])
    A._Room.free = lambda self: next(left, 1e8)
    try:
        bench.stack_from((plane(k) for k in range(N)), white=14848, noise=20)
    except (OSError, MemoryError) as e:
        print(f'    a generator, where the room ends: {type(e).__name__}: {e}')
    A._Room.free = free


if __name__ == '__main__':
    main(bool(sys.argv[1:]))
