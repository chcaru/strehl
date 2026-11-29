#!/usr/bin/env python3
"""Summarise the Q2 rotation arms from `strehl align`'s edge reports.

Usage: python analyse.py <runs-root> <out-dir>

Writes <out-dir>/summary.json, per-plane.csv (every arm's rebased placement per
plane) and measured-edges.csv (the free arm's measured pair fits, identical
in every arm, so a later solve can be run without re-measuring).

<runs-root>/<stack>/<arm>/edges.json is written by `strehl align` with
STREHL_ALIGN_EDGES_OUT set, and log.txt holds that run's stdout/stderr and
exit code. Nothing here re-solves anything: every placement is the binary's.
"""

from __future__ import annotations

import cmath
import json
import math
import random
import re
import sys
from pathlib import Path

SPAN_CLASSES = [(1, 1), (2, 2), (4, 4), (8, 8), (16, 16), (32, 32), (64, 64), (96, 96), (128, 128)]


def pct(values, q):
    v = sorted(values)
    if not v:
        return None
    return v[min(len(v) - 1, int(q * len(v)))]


def median(values):
    v = sorted(values)
    return v[len(v) // 2] if v else None


def similarity(row):
    """(a, b) of a rebased placement row or a measured edge."""
    s = 1.0 + row["scale_ppm"] * 1e-6
    a = cmath.rect(s, row["rotation_mrad"] * 1e-3)
    return a, complex(row["tx_px"], row["ty_px"])


def log_numbers(log: str):
    out = {}
    for key, pat in [
        ("heldout_px", r"held-out corner error \(median\): ([0-9.]+)"),
        ("cycle_floor_px", r"cycle-consistency floor: ([0-9.]+)"),
        ("drift_px", r"total corner drift frame 0 -> \d+: ([0-9.]+)"),
        ("placed", r"placed (\d+)/(\d+) frames"),
        ("edges_measured", r"measured (\d+)/(\d+) edges"),
        ("exit", r"exit=(-?\d+)"),
    ]:
        m = re.search(pat, log)
        if m:
            out[key] = [float(g) if "." in g else int(g) for g in m.groups()]
            if len(out[key]) == 1:
                out[key] = out[key][0]
    return out


def arm_summary(rep, log):
    n = rep["frames"]
    ref = rep["reference"]
    rho = rep["corner_radius_px"]
    pl = [p for p in rep["placements"] if p["placed"]]
    rot = {p["frame"]: p["rotation_mrad"] for p in pl}
    scale = {p["frame"]: p["scale_ppm"] for p in pl}
    ty = {p["frame"]: p["ty_px"] for p in pl}
    tx = {p["frame"]: p["tx_px"] for p in pl}
    first, last = min(rot), max(rot)
    # Departure of the rotation track from its own best straight line (mrad).
    ks = sorted(rot)
    mk = sum(ks) / len(ks)
    mr = sum(rot[k] for k in ks) / len(ks)
    sxx = sum((k - mk) ** 2 for k in ks)
    slope = sum((k - mk) * (rot[k] - mr) for k in ks) / sxx
    line_rms = math.sqrt(sum((rot[k] - (mr + slope * (k - mk))) ** 2 for k in ks) / len(ks))

    edges = rep["edges"]
    by_span = {}
    for lo, hi in SPAN_CLASSES:
        e = [x["err_px"] for x in edges if lo <= x["span"] <= hi]
        if e:
            by_span[str(lo)] = {
                "n": len(e),
                "median_px": median(e),
                "p90_px": pct(e, 0.9),
            }
    # Rotation part of each edge's residual: measured relative rotation
    # against the arm's predicted theta_j - theta_i (mrad), and in corner px.
    rot_res = {}
    for lo, hi in SPAN_CLASSES:
        r = [
            abs(x["measured_rotation_mrad"] - (rot[x["j"]] - rot[x["i"]]))
            for x in edges
            if lo <= x["span"] <= hi and x["i"] in rot and x["j"] in rot
        ]
        if r:
            rot_res[str(lo)] = {"median_mrad": median(r), "median_corner_px": median(r) * 1e-3 * rho}
    held = rep["heldout"]
    h32 = rep.get("heldout_span32", [])
    return {
        "heldout_span32_median_px": rep.get("heldout_span32_median_px"),
        "heldout_span32_n": len(h32),
        "heldout_span32_p90_px": pct([h["err_px"] for h in h32], 0.9),
        "log": log_numbers(log),
        "heldout_median_px": rep["heldout_median_px"],
        "heldout_n": len(held),
        "heldout_p90_px": pct([h["err_px"] for h in held], 0.9),
        "heldout_median_scale_part_px": median([h["err_scale_px"] for h in held]),
        "heldout_median_trans_part_px": median([h["err_trans_px"] for h in held]),
        "component_edges": rep["component_edges"],
        "cycle_rank": rep["cycle_rank"],
        "frames": n,
        "reference": ref,
        "corner_radius_px": rho,
        "rotation_mrad": {
            "first": rot[first],
            "reference": rot.get(ref),
            "last": rot[last],
            "min": min(rot.values()),
            "max": max(rot.values()),
            "line_slope_mrad_per_plane": slope,
            "rms_from_own_line_mrad": line_rms,
        },
        "scale_ppm": {"first": scale[first], "last": scale[last]},
        "tx_px": {"first": tx[first], "last": tx[last]},
        "ty_px": {"first": ty[first], "last": ty[last], "min": min(ty.values()), "max": max(ty.values())},
        "edge_residual_all": {
            "n": len(edges),
            "median_px": median([x["err_px"] for x in edges]),
            "p90_px": pct([x["err_px"] for x in edges], 0.9),
            "sum_sq_px2": sum(x["err_px"] ** 2 for x in edges),
            "frac_over_1px": sum(x["err_px"] > 1.0 for x in edges) / len(edges),
        },
        "edge_residual_by_span": by_span,
        "rotation_residual_by_span": rot_res,
        "per_plane": [
            {
                "frame": p["frame"],
                "rotation_mrad": p["rotation_mrad"],
                "scale_ppm": p["scale_ppm"],
                "tx_px": p["tx_px"],
                "ty_px": p["ty_px"],
            }
            for p in pl
        ],
    }


def disagreement(rep_a, rep_b):
    """Per-plane placement difference of two arms (plane px), at the centre,
    at half the corner radius (worst of 8 directions) and at the corners."""
    rho = rep_a["corner_radius_px"]
    w, h = rep_a["plane"]
    corners = [complex(sx * w / 2, sy * h / 2) for sx in (-1, 1) for sy in (-1, 1)]
    half = [cmath.rect(0.5 * rho, k * math.pi / 4) for k in range(8)]
    pa = {p["frame"]: similarity(p) for p in rep_a["placements"] if p["placed"]}
    pb = {p["frame"]: similarity(p) for p in rep_b["placements"] if p["placed"]}
    rows = []
    for k in sorted(set(pa) & set(pb)):
        (aa, ba), (ab, bb) = pa[k], pb[k]
        d = lambda z: abs((aa - ab) * z + (ba - bb))  # noqa: E731
        rows.append((k, d(0), max(d(z) for z in half), max(d(z) for z in corners)))
    out = {}
    for name, idx in [("centre", 1), ("half_radius", 2), ("corner", 3)]:
        v = [r[idx] for r in rows]
        worst = max(rows, key=lambda r: r[idx])
        out[name] = {"median_px": median(v), "p90_px": pct(v, 0.9), "max_px": worst[idx], "max_at_plane": worst[0]}
    return out


def measured_edges_identical(reps):
    keys = None
    for rep in reps:
        k = sorted(
            (e["i"], e["j"], e["used"], e["rms_px"], e["measured_scale_ppm"], e["measured_rotation_mrad"],
             e["measured_tx_px"], e["measured_ty_px"])
            for e in rep["edges"]
        )
        if keys is None:
            keys = k
        elif k != keys:
            return False
    return True


def long_edge_rotation(rep):
    """Direct (measured, unsolved) rotation of the long edges, by where they sit."""
    ref = rep["reference"]
    out = {"left_of_reference": [], "across_reference": [], "right_of_reference": []}
    for e in rep["edges"]:
        if e["span"] < 64:
            continue
        side = "left_of_reference" if e["j"] <= ref else "right_of_reference" if e["i"] >= ref else "across_reference"
        out[side].append(e["measured_rotation_mrad"] / e["span"])
    return {
        k: {"n": len(v), "median_mrad_per_plane": median(v), "p10": pct(v, 0.1), "p90": pct(v, 0.9)}
        for k, v in out.items()
    }


def short_edge_rotation(rep):
    """Direct rotation per plane of span 1-8 edges, either side of the reference."""
    ref = rep["reference"]
    out = {"left": [], "right": []}
    for e in rep["edges"]:
        if e["span"] > 8:
            continue
        side = "left" if e["j"] <= ref else "right" if e["i"] >= ref else None
        if side:
            out[side].append(e["measured_rotation_mrad"] / e["span"])
    return {k: {"n": len(v), "median_mrad_per_plane": median(v), "p10": pct(v, 0.1), "p90": pct(v, 0.9)}
            for k, v in out.items()}


def paired_vs_free(rep_arm, rep_free, key):
    """Per-test-edge held-out difference (arm minus free), plane px, with a
    paired bootstrap 95% interval on the median difference (seed fixed)."""
    fa = {(h["i"], h["j"]): h["err_px"] for h in rep_free.get(key, [])}
    aa = {(h["i"], h["j"]): h["err_px"] for h in rep_arm.get(key, [])}
    common = sorted(set(fa) & set(aa))
    if not common:
        return None
    d = [aa[k] - fa[k] for k in common]
    rng = random.Random(20261128)
    boots = []
    for _ in range(4000):
        sample = [d[rng.randrange(len(d))] for _ in d]
        boots.append(median(sample))
    boots.sort()
    return {
        "n": len(d),
        "median_diff_px": median(d),
        "ci95_px": [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]],
        "arm_better": sum(x < 0 for x in d),
        "arm_worse": sum(x > 0 for x in d),
    }


def rotation_rate_profile(rep, bin_planes=15):
    """Direct (unsolved) rotation rate of span 1-4 edges, mrad per plane, by
    the edge's midpoint plane. Independent of the solve and of its gauge."""
    n = rep["frames"]
    bins = {}
    for e in rep["edges"]:
        if e["span"] > 4:
            continue
        mid = (e["i"] + e["j"]) / 2
        b = int(mid // bin_planes)
        bins.setdefault(b, []).append(e["measured_rotation_mrad"] / e["span"])
    return [
        {"planes": [b * bin_planes, min(n - 1, (b + 1) * bin_planes - 1)], "n": len(v), "median_mrad_per_plane": median(v)}
        for b, v in sorted(bins.items())
    ]


def main():
    root, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out = out_dir / "summary.json"
    plane_rows = ["stack,arm,plane,rotation_mrad,scale_ppm,tx_px,ty_px"]
    edge_rows = ["stack,i,j,span,used,rms_px,scale_ppm,rotation_mrad,tx_px,ty_px,m10_test"]
    result = {}
    for stack in sorted(p for p in root.iterdir() if p.is_dir()):
        arms = {}
        reps = {}
        for arm in sorted(p for p in stack.iterdir() if p.is_dir()):
            ej = arm / "edges.json"
            if not ej.is_file():
                arms[arm.name] = {"missing": True, "log": log_numbers((arm / "log.txt").read_text("utf-8", "replace"))}
                continue
            rep = json.loads(ej.read_text("utf-8"))
            reps[arm.name] = rep
            arms[arm.name] = arm_summary(rep, (arm / "log.txt").read_text("utf-8", "replace"))
            for p in arms[arm.name].pop("per_plane"):
                plane_rows.append(
                    f"{stack.name},{arm.name},{p['frame']},{p['rotation_mrad']:.4f},{p['scale_ppm']:.1f},"
                    f"{p['tx_px']:.3f},{p['ty_px']:.3f}"
                )
            if arm.name == "free":
                for e in rep["edges"]:
                    edge_rows.append(
                        f"{stack.name},{e['i']},{e['j']},{e['span']},{e['used']},{e['rms_px']:.4f},"
                        f"{e['measured_scale_ppm']:.2f},{e['measured_rotation_mrad']:.5f},"
                        f"{e['measured_tx_px']:.4f},{e['measured_ty_px']:.4f},{int(e['heldout_test'])}"
                    )
        entry = {"arms": arms}
        if "free" in reps:
            entry["disagreement_vs_free"] = {a: disagreement(reps[a], reps["free"]) for a in reps if a != "free"}
            entry["measured_long_edge_rotation"] = long_edge_rotation(reps["free"])
            entry["measured_short_edge_rotation"] = short_edge_rotation(reps["free"])
            entry["measured_rotation_rate_profile"] = rotation_rate_profile(reps["free"])
            entry["paired_heldout_vs_free"] = {
                a: {
                    "m10_span40": paired_vs_free(reps[a], reps["free"], "heldout"),
                    "span32": paired_vs_free(reps[a], reps["free"], "heldout_span32"),
                }
                for a in reps
                if a != "free"
            }
        entry["measured_edges_identical_across_arms"] = measured_edges_identical(list(reps.values()))
        result[stack.name] = entry
    out.write_text(json.dumps(result, indent=1) + "\n", "utf-8")
    (out_dir / "per-plane.csv").write_text("\n".join(plane_rows) + "\n", "utf-8")
    (out_dir / "measured-edges.csv").write_text("\n".join(edge_rows) + "\n", "utf-8")
    for s, e in result.items():
        print(s, "edges identical across arms:", e["measured_edges_identical_across_arms"])
        for a, v in e["arms"].items():
            if v.get("missing"):
                print(f"  {a:8s} MISSING {v['log']}")
                continue
            r = v["rotation_mrad"]
            ho = v["heldout_median_px"]
            ho = "NOT MEASURED" if ho is None else f"{ho:.3f} px (p90 {v['heldout_p90_px']:.2f}, n {v['heldout_n']})"
            h32 = v["heldout_span32_median_px"]
            h32 = "NOT MEASURED" if h32 is None else f"{h32:.3f} px (n {v['heldout_span32_n']})"
            print(
                f"  {a:11s} heldout {ho}  span32 {h32}"
                f"  floor {v['log'].get('cycle_floor_px')}  edges med {v['edge_residual_all']['median_px']:.3f}"
                f" p90 {v['edge_residual_all']['p90_px']:.3f}  rot first/ref/last {r['first']:+.2f}/{r['reference']:+.2f}/{r['last']:+.2f}"
                f" mrad  line-rms {r['rms_from_own_line_mrad']:.3f}"
            )


if __name__ == "__main__":
    main()
