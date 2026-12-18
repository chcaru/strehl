"""Review of qh-capture: per-frame block means of each CFA plane, for an independent level series.

Each `.ARW.straw` is restored by the archive tool into a scratch folder, read with rawpy
(raw_image_visible copied inside the context), reduced to 32 x 32-site block means of each of the four
CFA planes (R, G1, B, G2 by the raw pattern) and a per-block count of sites at or over 15000 DN, then
deleted. Captures are read-only. One npz per run: frames, black levels, block means (frames x 4 x by x bx),
clip counts. The level statistic is chosen afterwards on a fixed mask of smooth lit blocks (levels_roi.py).

Usage: python -I blocks.py <archive_tool> <scratch_dir> <out_dir> <run folder> [<run folder> ...]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy

tool, scratch, outdir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)
outdir.mkdir(parents=True, exist_ok=True)
B = 32
for run in map(Path, sys.argv[4:]):
    out = outdir / (run.parent.name + "--" + run.name + ".npz")
    if out.exists():
        print("skip", out.name, flush=True)
        continue
    files = sorted(run.glob("frame-*.ARW.straw"))
    frames, means, clips = [], [], []
    black = None
    order = None
    for f in files:
        n = int(f.name.split("-")[1].split(".")[0])
        r = subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True)
        if r.returncode != 0:
            print("restore failed", f, r.returncode, r.stderr[:200], flush=True)
            continue
        raw = scratch / f.name[: -len(".straw")]
        with rawpy.imread(str(raw)) as im:
            a = im.raw_image_visible.astype(np.float32).copy()
            pat = im.raw_pattern.copy()
            bl = np.array(im.black_level_per_channel, dtype=np.float32)
        raw.unlink()
        planes, cl = [], []
        if order is None:
            # R, G1, B, G2: pattern index 0 R, 1 G, 2 B, 3 G2
            order = sorted([(int(pat[dy, dx]), dy, dx) for dy in (0, 1) for dx in (0, 1)])
            black = np.array([bl[o[0]] for o in order], dtype=np.float32)
        for k, (col, dy, dx) in enumerate(order):
            p = a[dy::2, dx::2]
            h, w = (p.shape[0] // B) * B, (p.shape[1] // B) * B
            p = p[:h, :w]
            m = p.reshape(h // B, B, w // B, B).mean(axis=(1, 3)) - black[k]
            c = (p >= 15000).reshape(h // B, B, w // B, B).sum(axis=(1, 3))
            planes.append(m.astype(np.float32))
            cl.append(c.astype(np.int16))
        frames.append(n)
        means.append(np.stack(planes))
        clips.append(np.stack(cl))
        print(run.name, n, " ".join(f"{np.median(pl):.1f}" for pl in planes), flush=True)
    np.savez_compressed(out, frames=np.array(frames), black=black, means=np.stack(means),
                        clips=np.stack(clips), order=np.array([o[0] for o in order]))
    print("wrote", out, flush=True)
