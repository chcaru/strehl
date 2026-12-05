"""Render the green-scarab stack with a chosen CLI build under chosen switches; keep fixed crops and the log.

usage: bench.py <tag> [KEY=VALUE ...] [--keep] [--cli=<path>] [-- extra stack args]
Keeps: out/<tag>/{log.txt, crops.npz, small.npy}; the TIFFs are deleted unless --keep.
"""
import os
import subprocess
import sys
import time

import numpy as np
import tifffile

ROOT = "C:/strehl-scratch/ga-impl"
RUN = os.environ.get("BENCH_RUN", "D:/StrehlCaptures/stack-1796268703331-23913")
CROPS = {
    "elytra": (4600, 2700, 900, 600),
    "margin": (6400, 2400, 900, 600),
    "tarsus": (8000, 1700, 900, 600),
    "hindleg": (1700, 4700, 900, 600),
    "pronotum": (7300, 2900, 900, 600),
    "tibia": (2400, 4500, 900, 600),
    "midleg": (5600, 600, 900, 600),
    "apex": (2700, 2900, 900, 600),
}

tag = sys.argv[1]
cli = f"{ROOT}/strehl-cli.exe"
rest = []
for a in sys.argv[2:]:
    if a == "--keep":
        continue
    if a.startswith("--cli="):
        cli = a[len("--cli="):]
        continue
    rest.append(a)
extra = []
if "--" in rest:
    i = rest.index("--")
    extra = rest[i + 1:]
    rest = rest[:i]
env = {k: v for k, v in os.environ.items() if not k.startswith("STREHL_")}
env.update({"STREHL_PIXEL_SHIFT": "remosaic", "STREHL_CACHE_DIR": f"{ROOT}/cache".replace("/", "\\"),
            "RAYON_NUM_THREADS": "32", "STREHL_PYRAMID_WORKERS": "32"})
for kv in rest:
    k, v = kv.split("=", 1)
    env[k] = v
out = f"{ROOT}/out/{tag}"
os.makedirs(out, exist_ok=True)
master = f"{out}/master.tiff"
result = f"{out}/result.tiff"
cmd = [cli, "stack", RUN.replace("/", "\\"), "--merge", "pyramid", "--srgb", "--out", result.replace("/", "\\"),
       "--linear-master", master.replace("/", "\\")] + extra
t0 = time.time()
with open(f"{out}/log.txt", "w", encoding="utf-8", errors="replace") as log:
    log.write("switches: " + " ".join(rest) + " extra: " + " ".join(extra) + " cli: " + cli + "\n")
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
print(tag, "exit", p.returncode, f"{time.time() - t0:.1f} s")
if p.returncode == 0 and os.path.exists(master):
    m = tifffile.memmap(master)
    crops = {k: np.asarray(m[y:y + h, x:x + w, :3]).astype(np.float32) for k, (x, y, w, h) in CROPS.items()}
    np.savez_compressed(f"{out}/crops.npz", **crops)
    sm = np.asarray(m[::6, ::6, :3]).astype(np.float32)
    np.save(f"{out}/small.npy", sm)
    del m
    if "--keep" not in sys.argv:
        os.remove(master)
        if os.path.exists(result):
            os.remove(result)
