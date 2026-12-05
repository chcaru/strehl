"""Are two runs' outputs the same pixels? (result.tiff and master.tiff; metadata such as the build stamp ignored)

usage: samepix.py <run a> <run b>   (runs under $NEXT_ROOT/runs, kept with NEXT_KEEP_OUTPUT=1)
"""
import os
import sys

import numpy as np
import tifffile

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
a, b = sys.argv[1:3]
for name in ("result.tiff", "master.tiff"):
    x = tifffile.imread(f"{ROOT}/{a}/{name}", maxworkers=8)
    y = tifffile.imread(f"{ROOT}/{b}/{name}", maxworkers=8)
    same = x.shape == y.shape and x.dtype == y.dtype and np.array_equal(x, y)
    diff = "" if same else f"; differing samples {np.mean(x != y) * 100:.3f} %"
    print(f"{name}: {x.shape} {x.dtype}: {'IDENTICAL' if same else 'DIFFERENT'}{diff}")
