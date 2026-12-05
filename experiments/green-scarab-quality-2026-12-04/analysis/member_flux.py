"""Do the four members of a pixel-shift group see the same light? Block flux of each member against member 1.

usage: member_flux.py <first_frame> [<first_frame> ...]   (each names member 1 of a restored group of four)
Green photosites, 64x64 quad blocks, blocks kept where member 1 is bright enough and nothing is near the pin.
"""
import json
import sys
import numpy as np
import gsraw

IDX = {r["frame"]: r for r in json.load(open("C:/strehl-scratch/gs-quality/index.json"))}
PIN = 16383.0 - 512.0
B = 64


def blocks(path):
    cfa, idx, white, wb = gsraw.load(path)
    g = 0.5 * (cfa[0::2, 1::2] + cfa[1::2, 0::2])
    h, w = (g.shape[0] // B) * B, (g.shape[1] // B) * B
    g = g[:h, :w]
    hot = (g > 0.5 * PIN).reshape(h // B, B, w // B, B).any(axis=(1, 3))
    return g.reshape(h // B, B, w // B, B).mean(axis=(1, 3)), hot


for first in (int(a) for a in sys.argv[1:]):
    rec = IDX[first]
    ref, hot = blocks(f"C:/strehl-scratch/gs-quality/raw/frame-{first:06d}.ARW")
    floor = 150.0 if rec["shutter"] == 1638410 else 6.0
    out = [f"frame {first} plane {rec['ordinal']} shutter {rec['shutter']} member {rec['member']} t0 {rec['unix_ms']}"]
    for m in range(1, 4):
        r2 = IDX[first + m]
        b, hot2 = blocks(f"C:/strehl-scratch/gs-quality/raw/frame-{first + m:06d}.ARW")
        ok = (ref > floor) & ~hot & ~hot2
        ratio = b[ok] / ref[ok]
        out.append(f"member {r2['member']}: median {np.median(ratio):.4f} (p10 {np.percentile(ratio, 10):.4f} p90 {np.percentile(ratio, 90):.4f}, {int(ok.sum())} blocks)")
    print(" | ".join(out))
