"""Lays a program's picture beside the restored one: the restoration knows only today's choice of planes, so where a
program left that choice alone the default render's restored pixels are used, and the program's own elsewhere.

    python -B join.py <default master> <program master> <out.tiff> <x where the program is alone> <x where the default is alone>
x runs from 0 (left of the frame as captured) to 1. The output keeps the default master's description (one display baseline).
"""
import shutil
import sys
import numpy as np
import tifffile

default, program, out, a, b = sys.argv[1:4] + [float(v) for v in sys.argv[4:6]]
assert 'tb3-engine-ports' in out
shutil.copyfile(default, out)
p, o = tifffile.memmap(program, mode='r'), tifffile.memmap(out, mode='r+')
w = o.shape[1]
t = np.clip(((np.arange(w) + .5) / w - a) / (b - a), 0, 1).astype('f4')
t = (t * t * (3 - 2 * t))[None, :, None]
for y in range(0, o.shape[0], 256):
    o[y:y + 256] = o[y:y + 256] * t + p[y:y + 256] * (1 - t)
o.flush()
