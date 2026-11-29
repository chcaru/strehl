"""Summarise an N3 guide report (strehl align with STREHL_GUIDE_REPORT).

    python analyse.py <guide-report.json> <summary.json>

Prints the tables the README quotes and writes every number to <summary.json>.
Paired comparisons are per test row against the `none` arm, with a paired
bootstrap 95 % interval of the median difference (2000 resamples, seed 7).
"""
import cmath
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


def boot(diffs, seed=7, n=2000):
    if len(diffs) < 3:
        return None
    rng = random.Random(seed)
    meds = []
    for _ in range(n):
        s = [diffs[rng.randrange(len(diffs))] for _ in diffs]
        meds.append(median(s))
    meds.sort()
    return [meds[int(0.025 * n)], meds[int(0.975 * n)]]


def paired(a_rows, b_rows, key, val="err_px"):
    a = {key(r): r[val] for r in a_rows}
    b = {key(r): r[val] for r in b_rows}
    common = sorted(set(a) & set(b))
    d = [b[k] - a[k] for k in common]
    return {"n": len(d), "median_diff": median(d), "ci95": boot(d)}


def sim(row):
    s = 1.0 + row["scale_ppm"] * 1e-6
    th = row["rotation_mrad"] * 1e-3
    return (cmath.rect(s, th), complex(row["tx_px"], row["ty_px"]))


def apply(t, z):
    return t[0] * z + t[1]


def main():
    r = json.load(open(sys.argv[1]))
    n = r["frames"]
    w, h = r["plane"]
    rho = r["corner_radius_px"]
    pos = r["positions"]
    guides = r["guides"]
    arms = {a["name"]: a for a in r["arms"]}
    out = {"stack": r["stack"], "frames": n, "reference": r["reference"], "tuning": r["tuning"]}

    # Measurement census.
    pe = r["plane_edges"]
    acc = [e for e in pe if e["accepted"]]
    out["plane_pairs"] = len(pe)
    out["plane_edges_accepted"] = len(acc)
    out["sharp_tiles_median"] = median([e["sharp_tiles"] for e in pe])
    out["used_tiles_median"] = median([e["used"] for e in acc])
    out["guide_pairs"] = r["guide_pairs"]
    out["guide_edges_accepted"] = len(r["guide_edges"])
    out["subset_checked"] = r["subset_checked"]
    out["subset_mismatched"] = r["subset_mismatched"]
    per_guide = {}
    for g in guides:
        k = g["index"]
        mine = [e for e in pe if e["guide"] == k]
        per_guide[g["name"]] = {
            "position": g["position"],
            "when": g["when"],
            "pairs": len(mine),
            "accepted": sum(1 for e in mine if e["accepted"]),
        }
    out["per_guide"] = per_guide
    print(f"{r['stack']}: {n} planes, {len(guides)} guides, plane edges {len(acc)}/{len(pe)} "
          f"(sharp tiles median {out['sharp_tiles_median']}, used median {out['used_tiles_median']}), "
          f"guide-guide {len(r['guide_edges'])}/{r['guide_pairs']}, subset check "
          f"{r['subset_checked'] - r['subset_mismatched']}/{r['subset_checked']} bit-identical")

    # Direct walk: guide-to-guide edges at one position across sweeps.
    walk = []
    for e in r["guide_edges"]:
        ga, gb = guides[e["a"]], guides[e["b"]]
        row = {"a": ga["name"], "b": gb["name"], "position_a": ga["position"],
               "position_b": gb["position"], "used": e["used"], "rms_px": e["rms_px"],
               "scale_ppm": e["scale_ppm"], "rotation_mrad": e["rotation_mrad"],
               "tx_px": e["tx_px"], "ty_px": e["ty_px"]}
        t = sim(e)
        row["corner_px"] = max(abs(apply(t, complex(sx * w / 2, sy * h / 2)) - complex(sx * w / 2, sy * h / 2))
                               for sx in (-1, 1) for sy in (-1, 1))
        row["kind"] = "walk" if ga["position"] == gb["position"] and ga["when"] != gb["when"] else "neighbour"
        walk.append(row)
    out["guide_edges"] = walk
    for x in walk:
        if x["kind"] == "walk":
            print(f"  walk {x['position_a']:.0f}: scale {x['scale_ppm']:+.0f} ppm, rot {x['rotation_mrad']:+.3f} mrad, "
                  f"shift ({x['tx_px']:+.2f}, {x['ty_px']:+.2f}) px, corner {x['corner_px']:.2f} px, used {x['used']}")

    # Plant.
    if r.get("plant"):
        p = r["plant"]
        rec = p["recovered"]
        out["plant"] = {
            "planted": p["planted"],
            "edges": len(rec),
            "median": {k: median([x[k] for x in rec]) for k in ("scale_ppm", "rotation_mrad", "tx_px", "ty_px")},
            "p10": {k: pct([x[k] for x in rec], 0.1) for k in ("scale_ppm", "rotation_mrad", "tx_px", "ty_px")},
            "p90": {k: pct([x[k] for x in rec], 0.9) for k in ("scale_ppm", "rotation_mrad", "tx_px", "ty_px")},
            "nodes": p["nodes"],
            "plane_shift_max_px": p["plane_shift_max_px"],
        }
        m = out["plant"]["median"]
        print(f"  plant {p['planted']['scale_ppm']:.0f} ppm {p['planted']['rotation_mrad']:.2f} mrad "
              f"({p['planted']['tx_px']:.2f},{p['planted']['ty_px']:.2f}) -> median over {len(rec)} edges "
              f"{m['scale_ppm']:.1f} ppm {m['rotation_mrad']:.3f} mrad ({m['tx_px']:.3f},{m['ty_px']:.3f}); "
              f"planes moved at most {p['plane_shift_max_px']}")

    # Arms.
    none = arms["none"]
    sweep_of = {g["index"]: g["when"] for g in guides}
    summary = {}
    print(f"  {'arm':22s} {'M10 (n)':>14s} {'span32 (n)':>14s} {'paired s32 vs none':>24s} "
          f"{'consistency before':>20s} {'after':>14s} {'all':>14s} {'paired cons vs none':>26s}")
    for name, a in arms.items():
        cons = a["consistency"]
        by = {}
        for when in ("before", "after", "other"):
            v = [c["err_px"] for c in cons if sweep_of[c["guide"]] == when]
            if v:
                by[when] = {"n": len(v), "median": median(v), "p90": pct(v, 0.9)}
        allc = [c["err_px"] for c in cons]
        s = {
            "guides": a["guides"],
            "edges": a["edges"],
            "placed_planes": a["placed_planes"],
            "placed_guides": a["placed_guides"],
            "m10": {"n": len(a["m10"]), "median": a["m10_median_px"]},
            "span32": {"n": len(a["span32"]), "median": a["span32_median_px"]},
            "consistency": {"by_sweep": by, "n": len(allc), "median": median(allc), "p90": pct(allc, 0.9)},
            "consistency_trans_median": median([c["err_trans_px"] for c in cons]),
            "consistency_scale_median": median([c["err_scale_px"] for c in cons]),
            "planes_bit_identical_to_ordinary": a["planes_bit_identical_to_ordinary"],
        }
        if name != "none":
            key = lambda x: (x["i"], x["j"])
            s["paired_m10"] = paired(none["m10"], a["m10"], key)
            s["paired_span32"] = paired(none["span32"], a["span32"], key)
            ckey = lambda x: (x["guide"], x["plane"])
            s["paired_consistency"] = paired(none["consistency"], a["consistency"], ckey)
            for when in ("before", "after"):
                sel = lambda rows: [x for x in rows if sweep_of[x["guide"]] == when]
                pc = paired(sel(none["consistency"]), sel(a["consistency"]), ckey)
                if pc["n"]:
                    s[f"paired_consistency_{when}"] = pc
        # Rotation track (Q2): first / reference / last, rms about its line.
        pl = a["planes"]
        rot = [p["rotation_mrad"] if p["placed"] else None for p in pl]
        xs = [k for k in range(n) if rot[k] is not None]
        ys = [rot[k] for k in xs]
        if len(xs) > 2:
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
            line = math.sqrt(sum((y - (my + b * (x - mx))) ** 2 for x, y in zip(xs, ys)) / len(xs))
            s["rotation_first_ref_last_mrad"] = [rot[0], rot[r["reference"]], rot[n - 1]]
            s["rotation_line_rms_mrad"] = line
            s["rotation_min_max_mrad"] = [min(ys), max(ys)]
            sc = [p["scale_ppm"] for p in pl if p["placed"]]
            fx = [pos[k] for k in range(n) if pl[k]["placed"]]
            mfx, msc = sum(fx) / len(fx), sum(sc) / len(sc)
            s["scale_ppm_per_unit"] = (sum((x - mfx) * (y - msc) for x, y in zip(fx, sc))
                                       / sum((x - mfx) ** 2 for x in fx))
        summary[name] = s
        def f(v):
            return "-" if v is None else f"{v:.3f}"

        def pr(p):
            if not p or p["median_diff"] is None:
                return ""
            ci = p["ci95"]
            ci = "" if ci is None else f" [{ci[0]:+.2f}, {ci[1]:+.2f}]"
            return f"{p['median_diff']:+.3f}{ci}"

        print(f"  {name:22s} {f(s['m10']['median']):>8s} ({s['m10']['n']:3d}) "
              f"{f(s['span32']['median']):>8s} ({s['span32']['n']:3d}) {pr(s.get('paired_span32')):>24s} "
              f"{f(by.get('before', {}).get('median')):>20s} {f(by.get('after', {}).get('median')):>14s} "
              f"{f(s['consistency']['median']):>14s} {pr(s.get('paired_consistency')):>26s}")
    out["arms"] = summary
    for name, s in summary.items():
        if "rotation_first_ref_last_mrad" in s:
            fr = s["rotation_first_ref_last_mrad"]
            print(f"  {name:22s} rotation {fr[0]:+.2f} / {fr[1]:+.2f} / {fr[2]:+.2f} mrad, line rms {s['rotation_line_rms_mrad']:.3f}, "
                  f"range {s['rotation_min_max_mrad'][0]:+.2f}..{s['rotation_min_max_mrad'][1]:+.2f}, "
                  f"scale law {s['scale_ppm_per_unit']:.2f} ppm/unit")

    # Magnification law: each guide node against the plane track at its position.
    mag = {}
    for name in ("all", "before", "after"):
        a = arms.get(name)
        if not a:
            continue
        pl = a["planes"]
        rows = []
        for g in guides:
            node = a["guide_nodes"][g["index"]]
            if not node["placed"]:
                continue
            gp = g["position"]
            k = min(range(n), key=lambda k: abs(pos[k] - gp))
            if not pl[k]["placed"]:
                continue
            G, P = sim(node), sim(pl[k])
            # P^-1 then G: the guide frame against the plane at its focus.
            d = (G[0] / P[0], G[1] - G[0] / P[0] * P[1])
            rows.append({"guide": g["name"], "when": g["when"], "position": gp, "plane": k,
                         "plane_position": pos[k],
                         "scale_ppm": (abs(d[0]) - 1) * 1e6, "rotation_mrad": cmath.phase(d[0]) * 1e3,
                         "tx_px": d[1].real, "ty_px": d[1].imag})
        mag[name] = rows
    out["guide_vs_plane_at_its_focus"] = mag
    for x in mag.get("all", []):
        print(f"  guide {x['when']:6s} {x['position']:.0f} vs plane {x['plane']} ({x['plane_position']:.0f}): "
              f"scale {x['scale_ppm']:+.0f} ppm, rot {x['rotation_mrad']:+.3f} mrad, shift ({x['tx_px']:+.2f}, {x['ty_px']:+.2f})")

    # How far the guided solve moves each plane where the merge takes its
    # detail: the plane's own sharp tiles (the gate), all arms against none.
    spots = r["spots"]
    energy = r["energy"]
    best = r["best"]
    sharp = r["tuning"]["sharp"]
    tile = 128
    moves = {}
    for name, a in arms.items():
        if name == "none":
            continue
        d = []
        per_plane_max = []
        for k in range(n):
            pa, pn = a["planes"][k], none["planes"][k]
            if not (pa["placed"] and pn["placed"]):
                continue
            ta, tn = sim(pa), sim(pn)
            pm = 0.0
            for (sx, sy), e, b in zip(spots, energy[k], best):
                if sharp > 0 and not (e > 0 and e >= sharp * b):
                    continue
                z = complex(sx + tile / 2 - w / 2, sy + tile / 2 - h / 2)
                v = abs(apply(ta, z) - apply(tn, z))
                d.append(v)
                pm = max(pm, v)
            per_plane_max.append(pm)
        moves[name] = {"tiles": len(d), "median_px": median(d), "p90_px": pct(d, 0.9),
                       "max_px": max(d) if d else None,
                       "planes_over_1px": sum(1 for v in per_plane_max if v > 1.0)}
    out["move_at_sharp_tiles_vs_none"] = moves
    for name, m in moves.items():
        print(f"  {name:22s} moves sharp tiles by median {m['median_px']:.3f} px, p90 {m['p90_px']:.3f}, "
              f"max {m['max_px']:.3f} (planes with a tile moved > 1 px: {m['planes_over_1px']})")

    json.dump(out, open(sys.argv[2], "w"), indent=1)


if __name__ == "__main__":
    main()
