"""Review of qh-capture entry 06: the close-up's through-focus width in lens units, per tile, from night 11's
product stack (64 planes, step 17), and what it predicts for steps 34 and 51.

For member 1 of each plane's base group (the depth map's frame list), restored one at a time and deleted:
the two green lattices of a Sony RGGB mosaic (G1 at photosite (2r, 2c+1), G2 at (2r+1, 2c)), cut into
128 x 128-sample tiles (Hann window), Fourier transformed; G2 is moved onto G1's sites by a half-sample shift
in the Fourier domain (the sign is chosen once, on plane 32, as the one that maximises the cross power);
per tile and band, the real cross power Re(G1 conj(G2)) summed over a frequency ring, over the tile's
level squared (contrast units). Noise is independent between the lattices, so it does not bias the cross
power. Bands, in cycles per photosite: mid 0.08 to 0.15, fine 0.15 to 0.25 (below the lattice's Nyquist
0.25; the fine band sits under the measured green cutoff 0.452).

Per tile with a clear peak (peak over 10 x the median absolute cross power of planes far from the peak, the
peak at least 6 planes from either end): a Gaussian in focus position fitted to the log power of the planes
at or over 0.25 of the peak gives the peak position and the FWHM (power) in lens units.

Ways it can be fooled: a tile holding two surfaces at different depths reads wider; a glint's clipped core
reads flat (tiles with any site at or over 15000 DN in the peak plane are left out). Control: a tile of the
ground (no peak) must fail the peak test.

Usage: python -I throughfocus.py <archive_tool> <scratch> <capture> <depth.json> <out prefix>
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy

tool, scratch, cap, dj, pre = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5]
scratch.mkdir(parents=True, exist_ok=True)
frames = json.load(open(dj, encoding="utf-8"))["frames"]
ev = [json.loads(l) for l in open(cap / "events.jsonl", encoding="utf-8") if l.strip()]
T = 128
BANDS = {"mid": (0.08, 0.15), "fine": (0.15, 0.25)}
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx) / 2.0  # cycles per photosite (lattice spacing 2 photosites)
ring = {k: (fr >= a) & (fr < b) for k, (a, b) in BANDS.items()}
win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
SHIFTS = [(0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (-0.5, -0.5)]


def tiles(p):
    h, w = (p.shape[0] // T) * T, (p.shape[1] // T) * T
    return p[:h, :w].reshape(h // T, T, w // T, T).transpose(0, 2, 1, 3)


def powers(path, shift=None):
    with rawpy.imread(str(path)) as im:
        a = im.raw_image_visible.astype(np.float32).copy()
        bl = float(np.mean(im.black_level_per_channel))
    g1 = tiles(a[0::2, 1::2] - bl)
    g2 = tiles(a[1::2, 0::2] - bl)
    clip = tiles(np.maximum(a[0::2, 1::2], a[1::2, 0::2]) >= 15000).any(axis=(2, 3))
    lvl = 0.5 * (g1.mean(axis=(2, 3)) + g2.mean(axis=(2, 3)))
    F1 = np.fft.fft2((g1 - g1.mean(axis=(2, 3), keepdims=True)) * win)
    F2 = np.fft.fft2((g2 - g2.mean(axis=(2, 3), keepdims=True)) * win)
    out = {}
    cands = SHIFTS if shift is None else [shift]
    best = None
    for s in cands:
        ph = np.exp(2j * np.pi * (fy * s[0] + fx * s[1]))
        X = np.real(F1 * np.conj(F2 * ph))
        tot = X[..., ring["fine"]].sum()
        if best is None or tot > best[0]:
            best = (tot, s, X)
    X = best[2]
    for k, m in ring.items():
        out[k] = X[..., m].sum(axis=-1) / np.maximum(lvl, 1.0) ** 2
    return out, lvl, clip, best[1]


def restore(name):
    f = cap / name
    r = subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return scratch / name[: -len(".straw")]


# focus position of each frame from the journal (focus_complete before each capture)
focus_of = {}
pos = None
order = 0
for e in ev:
    if e["event"] == "focus_complete":
        pos = e["data"].get("position", e["data"].get("focus", pos))
    if e["event"] == "capture_intent":
        order += 1
        focus_of[order] = pos
p = restore(frames[32])
_, _, _, shift = powers(p)
p.unlink()
print("shift", shift, flush=True)
P = {k: [] for k in BANDS}
LV, CL = [], []
for i, name in enumerate(frames):
    p = restore(name)
    o, lvl, clip, _ = powers(p, shift)
    p.unlink()
    for k in BANDS:
        P[k].append(o[k])
    LV.append(lvl)
    CL.append(clip)
    print(i, name, f"{np.median(o['fine']):.3g}", flush=True)
z = np.array([60000 + 17 * i for i in range(len(frames))], float)
np.savez_compressed(pre + "-powers.npz", z=z, mid=np.array(P["mid"]), fine=np.array(P["fine"]),
                    level=np.array(LV), clip=np.array(CL), shift=np.array(shift))
print("saved", pre + "-powers.npz")
