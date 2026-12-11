"""Lane p4a rework, item 6: does the gate's green witness pair shift read
high on real groups, and what does that do to the "witness pairs
misregistered" refusals?

Reads `p4a-windows-probe` outputs (one per capture chunk). For each group
the witness measured (its offsets cover the parities), each witness pair's
sub-photosite difference is predicted from the windows' iterated positions
(the planted sweep's unbiased estimator), and the witness's pair shift is
set against it: the least-squares scale through the origin over every pair
and axis of groups whose windows were accepted is the witness's scale on
that scene.

Then, for every group:
- `gate`: the gate's own statistic, max over pairs of |pair shift - (r_b -
  r_a)| with the whole-frame fit's residuals (what `demotion` computes under
  residual compensation; > 0.2 refuses);
- `descaled`: the same with the pair shift divided by the scale;
- `windows`: the pair shift divided by the scale against the windows'
  predicted difference.
It lists the groups refused as misregistered and says which pass (< 0.2)
once the scale is taken out, and whether any group the gate passes would
then be refused.

  python witness-scale.py LABEL OUT.json [OUT.json ...]
"""
import json
import math
import sys

TOL = 0.2


def main():
    label = sys.argv[1]
    groups = []
    for path in sys.argv[2:]:
        d = json.load(open(path))
        for g in d["groups"]:
            g["_file"] = path
            groups.append(g)
    pairs = []  # (truth from windows, witness)
    rows = []
    for g in groups:
        w = g["witness"]
        if w.get("pair_shift") is None:
            continue
        off = w["offsets"]
        res = w["residual"]
        win = g["windows"]["members"]
        pos = [[0.0, 0.0]] + [m["position"] for m in win]
        ok = all(m["accepted"] for m in win)
        # Sub-photosite pair differences predicted by the windows, and by
        # the whole-frame residuals.
        r = {"g": g, "ok": ok, "pairs": []}
        for (a, b), ps in zip(w["pair_members"], w["pair_shift"]):
            dw = [
                (pos[b][ax] - pos[a][ax]) - (off[b][ax] - off[a][ax])
                if all(v is not None and math.isfinite(v) for v in (pos[a][ax], pos[b][ax]))
                else math.nan
                for ax in range(2)
            ]
            dr = [res[b][ax] - res[a][ax] for ax in range(2)]
            r["pairs"].append((a, b, ps, dw, dr))
            if ok:
                for ax in range(2):
                    if math.isfinite(dw[ax]) and math.isfinite(ps[ax]):
                        pairs.append((dw[ax], ps[ax]))
        rows.append(r)
    sxy = sum(t * p for t, p in pairs)
    sxx = sum(t * t for t, _ in pairs)
    k = sxy / sxx
    resid = math.sqrt(sum((p - k * t) ** 2 for t, p in pairs) / max(1, len(pairs)))
    # Bootstrap-free error of k: from the residual scatter.
    se_k = resid / math.sqrt(sxx)
    print(
        f"{label}: {len(rows)} groups with a witness; {len(pairs)} pair-axis values from "
        f"{sum(r['ok'] for r in rows)} groups whose windows were accepted"
    )
    print(f"  witness pair shift over the windows' difference: scale {k:.3f} +- {se_k:.3f} (rms left {resid:.4f})")
    # The whole-frame residuals against the windows (their own scale).
    rr = [(dw[ax], dr[ax]) for r in rows if r["ok"] for (_, _, _, dw, dr) in r["pairs"] for ax in range(2)
          if math.isfinite(dw[ax])]
    kr = sum(t * p for t, p in rr) / sum(t * t for t, _ in rr)
    print(f"  whole-frame residual difference over the windows' difference: scale {kr:.3f}")

    def stat(r, f):
        return max(f(ps, dw, dr) for (_, _, ps, dw, dr) in r["pairs"])

    gate = lambda ps, dw, dr: math.hypot(ps[0] - dr[0], ps[1] - dr[1])
    desc = lambda ps, dw, dr: math.hypot(ps[0] / k - dr[0], ps[1] / k - dr[1])
    winf = lambda ps, dw, dr: math.hypot(ps[0] / k - dw[0], ps[1] / k - dw[1])
    refused = [r for r in rows if "misregistered" in (r["g"]["witness"]["reason"] or "")]
    print(f"  refused as misregistered by the gate: {len(refused)}")
    flips = 0
    for r in refused:
        g = r["g"]
        a, b, c = stat(r, gate), stat(r, desc), stat(r, winf)
        flips += b < TOL
        print(
            f"    plane {g['plane']:>3} ({g['group']}): gate {a:.3f}; witness de-scaled {b:.3f}"
            f"{' PASSES' if b < TOL else ''}; de-scaled against the windows {c:.3f}"
            f"{' PASSES' if c < TOL else ''}; windows accepted {r['ok']}; reason: {g['witness']['reason']}"
        )
    print(f"  of them pass once the witness's scale is taken out: {flips}")
    newly = [r for r in rows if not (stat(r, gate) >= TOL) and stat(r, desc) >= TOL]
    print(f"  groups the gate passes on this test that de-scaling would refuse: {len(newly)}")
    near = sorted(rows, key=lambda r: -stat(r, gate))[:8]
    print("  largest gate statistics:")
    for r in near:
        g = r["g"]
        print(
            f"    plane {g['plane']:>3}: gate {stat(r, gate):.3f}, de-scaled {stat(r, desc):.3f}, "
            f"against windows {stat(r, winf):.3f}; verdict {g['witness']['reason'] or 'pass'}"
        )
    # Witness-failed groups the windows re-measured: the gate's verdict then.
    wg = [g for g in groups if g.get("windowed_gate") is not None]
    if wg:
        kinds = {}
        for g in wg:
            v = g["windowed_gate"]
            key = "pass" if v == "pass" else ("misregistered" if "misregistered" in v else v.split(":")[0][:60])
            kinds[key] = kinds.get(key, 0) + 1
        nw = sum(1 for g in groups if g["witness"]["failed"])
        print(f"  witness failures: {nw}; placed by the windows and judged: {len(wg)}: {kinds}")


if __name__ == "__main__":
    main()
