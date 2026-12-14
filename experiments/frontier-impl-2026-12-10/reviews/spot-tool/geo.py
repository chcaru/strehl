"""Review of lane spot-tool: do cleared spots follow crop, straighten and a reduced export to the same master
pixels, in SDR and HDR?

usage: python -I geo.py SPOT_EXPORT_EXE MASTER SIDECAR SPOTS_JSON OUT_DIR

Two recipes on the master: G0 = the sidecar with the lane's measured ground key and a turned crop
(6.5 degrees); G1 = G0 plus the lane's 17 ground spots. Both are exported in every format by the
`spot-export` example. For the 16-bit TIFFs (full and reduced) every pixel that differs between G0 and G1
is mapped back through the crop's geometry into master pixels; it must fall within the key's reach of a
spot. For every format, the brightest code within 2 output pixels of each spot's mapped centre is read in
G0 and G1. Exports are deleted afterwards; the results go to OUT_DIR/geo.json.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

CROP = {"min": [0.04, 0.06], "max": [0.74, 0.80], "angle_deg": 6.5}


def corners(crop, w, h):
    c = [(crop["min"][0] + crop["max"][0]) * 0.5 * w, (crop["min"][1] + crop["max"][1]) * 0.5 * h]
    half = [(crop["max"][0] - crop["min"][0]) * 0.5 * w, (crop["max"][1] - crop["min"][1]) * 0.5 * h]
    s, co = math.sin(math.radians(crop["angle_deg"])), math.cos(math.radians(crop["angle_deg"]))
    out = []
    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        d = [sx * half[0], sy * half[1]]
        out.append([c[0] + co * d[0] - s * d[1], c[1] + s * d[0] + co * d[1]])
    return np.array(out)


def to_source(cs, u, v):
    tl, tr, _, bl = cs
    return tl[None, :] + (tr - tl)[None, :] * u[:, None] + (bl - tl)[None, :] * v[:, None]


def to_output(cs, p, ow, oh):
    tl, tr, _, bl = cs
    a = np.stack([tr - tl, bl - tl], axis=1)
    u, v = np.linalg.solve(a, np.array(p) - tl)
    return u * ow, v * oh


def read(path):
    if path.suffix == ".tiff":
        img = tifffile.imread(path)
        return img[..., :3].astype(np.int32) >> 8
    img = np.asarray(Image.open(path).convert("RGB"))
    return img.astype(np.int32)


def main():
    exe, master, sidecar, spots_path, out = (Path(a) for a in sys.argv[1:6])
    out.mkdir(parents=True, exist_ok=True)
    recipe = json.loads(sidecar.read_text(encoding="utf-8"))
    spots = json.loads(spots_path.read_text(encoding="utf-8"))
    recipe["backdrop"] = spots["backdrop"]
    recipe["ground_key_seeded"] = True
    recipe["crop"] = CROP
    g0 = out / "g0.json"
    g0.write_text(json.dumps(recipe), encoding="utf-8")
    recipe["ground_spots"] = spots["ground_spots"]
    g1 = out / "g1.json"
    g1.write_text(json.dumps(recipe), encoding="utf-8")
    for name in ("g0", "g1"):
        done = subprocess.run([str(exe), str(master), str(out / f"{name}.json"), str(out / name)],
                              capture_output=True, text=True)
        print(name, "exit", done.returncode, done.stdout.strip().replace("\n", "; "), flush=True)
        if done.returncode != 0:
            print(done.stderr)
            raise SystemExit(1)
    frame = spots["ground_spots"][0]["frame"]
    cs = corners(CROP, frame[0], frame[1])
    centres = []
    for s in spots["ground_spots"]:
        xs = [s["origin"][0] + r[1] for r in s["lit"]] + [s["origin"][0] + r[2] for r in s["lit"]]
        ys = [s["origin"][1] + r[0] for r in s["lit"]]
        centres.append([(min(xs) + max(xs)) / 2, (min(ys) + max(ys) + 1) / 2])
    result = {"crop": CROP, "formats": {}}
    ok = True
    for file in ("export.tiff", "export-reduced.tiff", "export.jpg", "export-sdr.avif", "export-hdr.avif"):
        a, b = read(out / "g0" / file), read(out / "g1" / file)
        oh, ow = a.shape[:2]
        row = {"size": [ow, oh]}
        if file.endswith(".tiff"):
            diff = np.abs(a - b).max(axis=2) > 0
            jj, ii = np.nonzero(diff)
            src = to_source(cs, (ii + 0.5) / ow, (jj + 0.5) / oh)
            scale = frame[0] * (CROP["max"][0] - CROP["min"][0]) / ow
            best = np.full(len(src), np.inf)
            for s in spots["ground_spots"]:
                xs = [s["origin"][0] + r[1] for r in s["lit"] + s["edge"]]
                xe = [s["origin"][0] + r[2] for r in s["lit"] + s["edge"]]
                ys = [s["origin"][1] + r[0] for r in s["lit"] + s["edge"]]
                x0, x1, y0, y1 = min(xs), max(xe), min(ys), max(ys) + 1
                dx = np.maximum(np.maximum(x0 - src[:, 0], src[:, 0] - x1), 0)
                dy = np.maximum(np.maximum(y0 - src[:, 1], src[:, 1] - y1), 0)
                best = np.minimum(best, np.hypot(dx, dy))
            row["changed_px"] = int(diff.sum())
            row["farthest_from_a_mask_master_px"] = float(best.max()) if len(best) else 0.0
            # The key reaches 2 x 9 + 8 master px; allow one output pixel of resampling more.
            row["within_reach"] = bool(len(best) == 0 or best.max() <= 26 + 2 * scale)
            ok &= row["within_reach"]
        dots = []
        for k, c in enumerate(centres):
            x, y = to_output(cs, c, ow, oh)
            if not (2 <= x < ow - 2 and 2 <= y < oh - 2):
                continue
            xi, yi = int(x), int(y)
            pa = int(a[yi - 2:yi + 3, xi - 2:xi + 3].max())
            pb = int(b[yi - 2:yi + 3, xi - 2:xi + 3].max())
            dots.append([k, pa, pb])
        row["dots_before_after"] = dots
        result["formats"][file] = row
        print(file, json.dumps(row), flush=True)
    for name in ("g0", "g1"):
        for p in (out / name).iterdir():
            p.unlink()
        (out / name).rmdir()
    (out / "geo.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("changed pixels all within reach of a spot:", ok)
    raise SystemExit(0 if ok else 3)


if __name__ == "__main__":
    main()
