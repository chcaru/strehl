"""One pass over member 1 of every plane's base group: store the half-resolution green (float16, sqrt domain) so
registration experiments can run from disk.

usage: bands.py <run_dir> <cubes/meta.json> <out.npy> [workers]
Stored: s = sqrt(max(g, 0) + 4) with g = mean of the two greens minus black, capped at 0.25 of the pin.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy

run, meta_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
tool = os.path.expandvars(r"%LOCALAPPDATA%\StrehlCaptureReceiver\strehl-raw-archive.exe")
meta = json.load(open(meta_path))
frames = meta["base_frame"]
n = len(frames)
H, W = 6376 // 2, 9564 // 2
PIN = 16383.0 - 512.0
arr = np.lib.format.open_memmap(out, mode="w+", dtype=np.float16, shape=(n, H, W))
tmp_root = os.path.dirname(out)


def work(k):
    name = f"frame-{frames[k]:06d}.ARW"
    with tempfile.TemporaryDirectory(dir=tmp_root) as td:
        r = subprocess.run([tool, "restore", os.path.join(run, name + ".straw"), "--output-dir", td], capture_output=True, text=True)
        if r.returncode != 0:
            return f"FAILED {name}"
        with rawpy.imread(os.path.join(td, name)) as raw:
            cfa = raw.raw_image_visible.copy()
            if k == 0:
                s = raw.sizes
                print("sizes", s, flush=True)
    c = cfa.astype(np.float32) - 512.0
    g = 0.5 * (c[0::2, 1::2] + c[1::2, 0::2])
    g = np.minimum(g, 0.25 * PIN)
    arr[k] = np.sqrt(np.maximum(g, 0) + 4.0).astype(np.float16)
    return None


done = 0
with ThreadPoolExecutor(workers) as ex:
    for msg in ex.map(work, range(n)):
        done += 1
        if msg:
            print(msg)
        if done % 30 == 0:
            print(done, "/", n, flush=True)
arr.flush()
print("done")
