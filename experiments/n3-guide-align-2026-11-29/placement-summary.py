"""Compare two Q6 placement reports (<stem>.placement.json) of one stack.

    python placement-summary.py <a.placement.json> <b.placement.json> <label-a> <label-b>

Per tile record (frame, in_focus, x, y, dx, dy, ...), |d| in plane px. Near-focus
tiles read the frame against the frames the merge took there (a relative
misregistration: what ghosts and doubles edges); in-focus tiles read the frame
against itself mostly (self-inclusion, Q6). Tiles present in both reports are
paired by (frame, in_focus, x, y); the paired median difference b - a has a
bootstrap 95 % interval (2000 resamples, seed 7).
"""
import json
import math
import random
import sys


def median(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))] if v else None


def boot(d, n=2000, seed=7):
    if len(d) < 3:
        return None
    rng = random.Random(seed)
    m = sorted(median([d[rng.randrange(len(d))] for _ in d]) for _ in range(n))
    return [m[int(0.025 * n)], m[int(0.975 * n)]]


def load(p):
    r = json.load(open(p))
    rows = {}
    for f, focus, x, y, dx, dy, *_ in r["tile_records"]["rows"]:
        rows[(f, focus, round(x, 1), round(y, 1))] = math.hypot(dx, dy)
    return r, rows


ra, a = load(sys.argv[1])
rb, b = load(sys.argv[2])
la, lb = sys.argv[3], sys.argv[4]
out = {}
for focus, name in ((False, "near_focus"), (True, "in_focus")):
    va = [v for k, v in a.items() if k[1] == focus]
    vb = [v for k, v in b.items() if k[1] == focus]
    keys = sorted(k for k in set(a) & set(b) if k[1] == focus)
    d = [b[k] - a[k] for k in keys]
    out[name] = {la: {"n": len(va), "median": median(va), "p90": pct(va, 0.9)},
                 lb: {"n": len(vb), "median": median(vb), "p90": pct(vb, 0.9)},
                 "paired": {"n": len(d), "median_diff": median(d), "ci95": boot(d)}}
    print(f"{name:10s} {la}: n {len(va)} median {median(va):.3f} p90 {pct(va, 0.9):.3f} | "
          f"{lb}: n {len(vb)} median {median(vb):.3f} p90 {pct(vb, 0.9):.3f} | paired n {len(d)} "
          f"median {median(d):+.3f} {boot(d)}")
for lab, r in ((la, ra), (lb, rb)):
    s = r["summary"]
    print(f"{lab}: tile rms {s['tile_rms_px']:.3f}, median {s['tile_median_px']:.3f}, p95 {s['tile_p95_px']:.3f}, "
          f"near-focus rms {s['near_focus_tile_rms_px']:.3f}, frames scored {s['frames_scored']}, "
          f"heldout {r['alignment']['heldout_corner_px'] if r.get('alignment') else None}")
    out[lab + "_summary"] = s
print(json.dumps(out))
