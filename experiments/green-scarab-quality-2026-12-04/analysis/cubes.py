"""Through-focus tile cubes and small whole-frame views for every plane (member 1 of the base group and of
the highlight group where the plane has one).

usage: cubes.py <run_dir> <index.json> <out_dir> [workers]
Writes: <out>/tile-<name>-base.u16 (planes, T, T), tile-<name>-hl.u16, small-base.f16 (planes, h, w, 3), small-hl.f16,
        meta.json. Raw CFA values, black NOT subtracted in the u16 cubes.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy

run, index_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
tool = os.path.expandvars(r"%LOCALAPPDATA%\StrehlCaptureReceiver\strehl-raw-archive.exe")
os.makedirs(out, exist_ok=True)
rows = json.load(open(index_path))

T = 1536
TILES = {  # name: (x0, y0) in the visible RAW, even
    "elytra": (4306, 2254),
    "margin": (6072, 1960),
    "claw": (7900, 1526),
    "femur": (2612, 4062),
}
SMALL = 8  # whole-frame view: mean of 8x8 full-res blocks per colour (4x4 quads)

# last base group and last highlight group per plane (retakes replace earlier groups)
planes = {}
for r in rows:
    kind = "base" if r["shutter"] == 1638410 else "hl"
    p = planes.setdefault(r["ordinal"], {})
    g = p.setdefault(kind, {})
    g.setdefault(r["group"], []).append(r)
n = max(planes) + 1
pick = {"base": [None] * n, "hl": [None] * n}
for o, p in planes.items():
    for kind in ("base", "hl"):
        if kind in p:
            last = list(p[kind].values())[-1]
            m1 = [r for r in last if r["member"] == 1]
            if m1:
                pick[kind][o] = m1[0]

H, W = 6376, 9564
sh, sw = H // SMALL, W // SMALL
cubes = {}
for kind in ("base", "hl"):
    for name in TILES:
        cubes[(kind, name)] = np.lib.format.open_memmap(f"{out}/tile-{name}-{kind}.npy", mode="w+", dtype=np.uint16, shape=(n, T, T))
    cubes[(kind, "small")] = np.lib.format.open_memmap(f"{out}/small-{kind}.npy", mode="w+", dtype=np.float32, shape=(n, sh, sw, 3))


def work(job):
    kind, o, r = job
    name = f"frame-{r['frame']:06d}.ARW"
    with tempfile.TemporaryDirectory(dir=out) as td:
        res = subprocess.run([tool, "restore", os.path.join(run, name + ".straw"), "--output-dir", td], capture_output=True, text=True)
        if res.returncode != 0:
            return f"FAILED {name} {res.stderr[-200:]}"
        with rawpy.imread(os.path.join(td, name)) as raw:
            cfa = raw.raw_image_visible.copy()
            pat = np.array(raw.raw_pattern).copy()
    assert cfa.shape == (H, W), cfa.shape
    for tname, (x0, y0) in TILES.items():
        cubes[(kind, tname)][o] = cfa[y0:y0 + T, x0:x0 + T]
    f = cfa.astype(np.float32) - 512.0
    small = np.zeros((sh, sw, 3), np.float32)
    cnt = np.zeros(3, np.float32)
    for dy in range(2):
        for dx in range(2):
            c = [0, 1, 1, 2][dy * 2 + dx] if pat.tolist() == [[0, 1], [3, 2]] or True else 1
            c = {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 2}[(dy, dx)]
            p = f[dy::2, dx::2][: sh * 4, : sw * 4]
            small[..., c] += p.reshape(sh, 4, sw, 4).mean(axis=(1, 3))
            cnt[c] += 1
    cubes[(kind, "small")][o] = small / cnt
    return None


jobs = [(kind, o, pick[kind][o]) for kind in ("base", "hl") for o in range(n) if pick[kind][o] is not None]
print(len(jobs), "frames")
done = 0
with ThreadPoolExecutor(workers) as ex:
    for msg in ex.map(work, jobs):
        done += 1
        if msg:
            print(msg)
        if done % 20 == 0:
            print(done, "/", len(jobs), flush=True)
for c in cubes.values():
    c.flush()
json.dump({
    "tiles": TILES, "T": T, "small": SMALL, "planes": n,
    "focus": [pick["base"][o]["focus"] if pick["base"][o] else None for o in range(n)],
    "has_hl": [pick["hl"][o] is not None for o in range(n)],
    "base_frame": [pick["base"][o]["frame"] if pick["base"][o] else None for o in range(n)],
    "hl_frame": [pick["hl"][o]["frame"] if pick["hl"][o] else None for o in range(n)],
    "pattern": "RGGB", "black": 512,
}, open(f"{out}/meta.json", "w"))
print("done")
