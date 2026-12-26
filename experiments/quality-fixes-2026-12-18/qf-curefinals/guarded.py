"""python guarded.py SCRIPT ARGS... : runs a finishing script under the memory guard, 2.5 GB, with the script's folder first on the path.
np.bincount works in pieces (it makes 64 bit copies of its whole input); the counts are the same, as its weights here are whole numbers."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, runpy, time, numpy as np
_b = np.bincount
def bincount(x, w=None, minlength=0):
    if x.size < 8e6: return _b(x, w, minlength)
    n = max(minlength, int(x.max()) + 1); o = np.zeros(n, np.float64 if w is not None else np.int64)
    for i in range(0, x.size, 1 << 21): o += _b(x[i:i + (1 << 21)], None if w is None else w[i:i + (1 << 21)], n)
    return o
np.bincount = bincount
f = os.path.abspath(sys.argv[1]); sys.argv = [f] + sys.argv[2:]; sys.path[0:1] = [os.path.dirname(f)]; t = time.time()
runpy.run_path(f, run_name='__main__')
import psutil; print('done %s, %.0f s, peak %.1f GB' % (os.path.basename(f), time.time() - t, psutil.Process().memory_info().peak_pagefile / 2**30), flush=True)
