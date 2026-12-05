"""Scale rate per 15-plane range and translation at plane 0, from an in-focus report, beside the hand-built map.

usage: tracks.py <report dir> [<report dir> ...]
"""
import re
import struct
import sys

import numpy as np

HAND = "C:/dev/blog/death-of-software/projects/strehl/experiments/green-scarab-quality-2026-12-04/results/corrected.warpmap.txt"


def sidecar(path):
    rows = {}
    for line in open(path).read().splitlines():
        m = re.match(r"(\d+) placed (\S+) (\S+) (\S+) (\S+)", line)
        if m:
            rows[int(m.group(1))] = [struct.unpack(">d", bytes.fromhex(m.group(k)))[0] for k in range(2, 6)]
    n = max(rows) + 1
    return np.array([rows[k][0] - 1 for k in range(n)]), np.array([rows[k][2] for k in range(n)]), np.array([rows[k][3] for k in range(n)])


hg, htx, hty = sidecar(HAND)
cols = [("hand", hg, htx, hty)]
for d in sys.argv[1:]:
    a = np.genfromtxt(f"{d}/infocus-tracks.csv", delimiter=",", names=True)
    cols.append((d.split("/")[-2] if d.endswith("report") else d, a["g"], a["tx"], a["ty"]))
    if len(cols) == 2:
        cols.append(("ladder", a["ladder_g"], a["ladder_tx"], a["ladder_ty"]))
print("scale rate ppm/plane by 15-plane range: " + " | ".join(c[0] for c in cols))
n = len(hg)
for lo in range(0, 180, 15):
    hi = min(lo + 15, n - 1)
    print(f"  {lo:3d}-{hi:3d}: " + " | ".join(f"{(g[hi] - g[lo]) / (hi - lo) * 1e6:+7.1f}" for _, g, _, _ in cols))
print("translation at plane 0: " + " | ".join(f"{c[0]} ({c[2][0]:+.2f},{c[3][0]:+.2f})" for c in cols))
print("translation at plane 181: " + " | ".join(f"{c[0]} ({c[2][-1]:+.2f},{c[3][-1]:+.2f})" for c in cols))
