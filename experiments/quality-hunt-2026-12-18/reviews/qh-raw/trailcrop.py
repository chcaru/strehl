"""Crops of the close-up's master and developed result around a hot site's predicted trail.

For hot sites over MINEX on the ground, the trail is u = c + (x - c) * a, a in A0 .. A1 (hotmap.py). Each
panel: master at T1 and at T2 (qh-atlas crop.py transforms: T1 the body, T2 four stops up for the ground),
the developed result.tiff as coded, and T2 again with the predicted trail drawn in magenta. Native crops of
S px, enlarged xZ by nearest neighbour for viewing; origin and size printed and written in the caption file.

Usage: python trailcrop.py RUNDIR HOT.npz MINEX A0 A1 S Z OUTDIR [N] [ground|subject]
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

sys.path.insert(0, "C:/strehl-scratch/impl/qh-atlas/scripts")
import crop as atl  # noqa: E402

run, hotf, mn, a0, a1, S, Z, outd = sys.argv[1:9]
N = int(sys.argv[9]) if len(sys.argv) > 9 else 4
WHERE = sys.argv[10] if len(sys.argv) > 10 else "ground"
mn, a0, a1, S, Z = float(mn), float(a0), float(a1), int(S), int(Z)
outd = pathlib.Path(outd)
outd.mkdir(parents=True, exist_ok=True)
run = pathlib.Path(run)
mm = tifffile.memmap(run / "master.tiff")
H, W = mm.shape[:2]
cx, cy = W / 2.0, H / 2.0
G = np.array(mm[..., 1])
ground = ndimage.uniform_filter(G, 9) < 3e-3
del G
z = np.load(hotf)
order = np.argsort(-z["ex"])
res = tifffile.imread(run / "result.tiff")
done = 0
cap = []
for i in order:
    if z["ex"][i] < mn or done >= N:
        break
    x, y = float(z["x"][i]), float(z["y"][i])
    am = 0.5 * (a0 + a1)
    um, vm = cx + (x - cx) * am, cy + (y - cy) * am
    on_ground = ground[int(np.clip(vm, 0, H - 1)), int(np.clip(um, 0, W - 1))]
    if on_ground != (WHERE == "ground"):
        continue
    ox, oy = int(np.clip(um - S / 2, 0, W - S)), int(np.clip(vm - S / 2, 0, H - S))
    kind, a = atl.read_region(run / "master.tiff", ox, oy, S, S)
    t1 = atl.show(kind, a, "T1")
    t2 = atl.show(kind, a, "T2")
    rr = res[oy:oy + S, ox:ox + S].astype(np.float32) / 65535.0
    t2m = t2.copy()
    for aa in np.arange(a0, a1 + 1e-9, 0.0005):
        u, v = int(round(cx + (x - cx) * aa)) - ox, int(round(cy + (y - cy) * aa)) - oy
        if 0 <= u < S and 0 <= v < S:
            t2m[v, u] = [1.0, 0.0, 1.0]
    rule = np.ones((S, 2, 3), np.float32)
    panel = np.concatenate([t1, rule, t2, rule, rr, rule, t2m], 1)
    panel = np.repeat(np.repeat(panel, Z, 0), Z, 1)
    name = f"hot-{int(x)}-{int(y)}-ex{z['ex'][i]:.0f}-at-{ox}-{oy}-{S}.png"
    Image.fromarray((np.clip(panel, 0, 1) * 255 + 0.5).astype(np.uint8)).save(outd / name)
    line = (f"{name}: hot site at sensor ({int(x)}, {int(y)}), CFA colour {'R G G B'.split()[z['c'][i]]}, "
            f"{z['ex'][i]:.0f} DN over the dark at 8 s; master crop origin ({ox}, {oy}) size {S} px; panels "
            f"master T1 | master T2 | result.tiff as coded | T2 with the predicted trail (a {a0} to {a1}) "
            f"in magenta; nearest x{Z} for viewing")
    print(line)
    cap.append(line)
    done += 1
(outd / "captions-trailcrop.txt").write_text("\n".join(cap) + "\n")
