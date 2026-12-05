"""Per-frame placement rms, two arms of the placement check side by side.

usage: perframe.py <run a> <run b> [frames...]   (runs under $NEXT_ROOT/runs)
Prints the named frames (default: the ten GH1 frames of 2026-12-04) and the frames that differ most.
"""
import json
import os
import statistics
import sys

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
a, b = sys.argv[1:3]
named = [int(x) for x in sys.argv[3:]] or [15, 17, 52, 53, 59, 69, 78, 79, 84, 86]


def frames(run):
    r = json.load(open(f"{ROOT}/{run}/result.placement.json"))
    return {f["index"]: (f["tiles"], f["rms_px"]) for f in r["frames_detail"]}


fa, fb = frames(a), frames(b)
print(f"frame: {a} tiles, rms | {b} tiles, rms")
for k in named:
    print(k, fa[k], fb[k])
both = [k for k in fa if fa[k][0] and fb[k][0]]
d = sorted(both, key=lambda k: fb[k][1] - fa[k][1], reverse=True)
print("largest rises:", [(k, round(fa[k][1], 3), round(fb[k][1], 3)) for k in d[:10]])
print("frames scored in both", len(both), "median change", round(statistics.median(fb[k][1] - fa[k][1] for k in both), 4))
print("median frame rms", round(statistics.median(fa[k][1] for k in fa if fa[k][0]), 4),
      round(statistics.median(fb[k][1] for k in fb if fb[k][0]), 4))
