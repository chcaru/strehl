"""Fit the desktop's AVIF time model to the 2026-12-05 export timings.

Usage: python fit-time-model.py timing-after.txt
Model (crates/strehl-ui/src/export-station.rs): seconds = MP x
per_mp(quality, range at effort 4) x factor(effort, quality), where the
effort factor is interpolated in log value between a quality-85 row and a
quality-100 row (clamped outside). Prints the constants and every measured
point's error; held-out points are not used in the fit.
"""

import math
import sys

MP = 9504 * 6336 / 1e6
HELD_OUT = {("sdr", 50, 0), ("sdr", 50, 8), ("hdr", 70, 6)}

rows = {}
for line in open(sys.argv[1], encoding="utf-8"):
    if "\t" not in line:
        continue
    spec, seconds, _ = line.strip().split("\t")
    rng, q, e = spec.split(":")
    rows[(rng, int(q), int(e))] = float(seconds.split("=")[1])

per_mp = {(r, q): rows[(r, q, 4)] / MP for (r, q, e) in rows if e == 4}


def geo(values):
    return math.exp(sum(math.log(v) for v in values) / len(values))


def ratio(r, q, e):
    return rows[(r, q, e)] / rows[(r, q, 4)]


row85 = {e: geo([ratio("sdr", 85, e), ratio("hdr", 85, e)]) for e in (0, 8, 10)}
row85[4] = 1.0
row100 = {e: ratio("hdr", 100, e) for e in (0, 8, 10)}
row100[4] = 1.0


def log_interp(points, x):
    pts = sorted(points.items())
    i = next((i for i in range(1, len(pts)) if x <= pts[i][0]), len(pts) - 1)
    (x0, y0), (x1, y1) = pts[i - 1], pts[i]
    return math.exp(math.log(y0) + (x - x0) * (math.log(y1) - math.log(y0)) / (x1 - x0))


def factor(e, q):
    t = min(max((q - 85) / 15, 0.0), 1.0)
    a, b = math.log(log_interp(row85, e)), math.log(log_interp(row100, e))
    return math.exp(a + t * (b - a))


print("per MP at effort 4 (quality, SDR, HDR):")
for q in (50, 70, 85, 90, 95, 100):
    print(f"    ({q}, {per_mp[('sdr', q)]:.4f}, {per_mp[('hdr', q)]:.4f}),")
print("effort (effort, quality 85, quality 100):")
for e in (0, 4, 8, 10):
    print(f"    ({e}, {row85[e]:.4f}, {row100[e]:.4f}),")
worst = 0.0
for (r, q, e), seconds in sorted(rows.items()):
    est = MP * per_mp[(r, q)] * factor(e, q) if (r, q) in per_mp else float("nan")
    err = est / seconds - 1
    tag = " held out" if (r, q, e) in HELD_OUT else ""
    worst = max(worst, abs(err))
    print(f"{r} q{q} e{e}: measured {seconds:.2f} s, model {est:.2f} s, {err:+.1%}{tag}")
print(f"worst {worst:.1%}")
