"""Lane p4a rework: read the planted sweep (`rework_sweep` in
crates/strehl-core/src/pixel-shift-windows-tests.rs) and say, per arm (the
lane's estimator before the review, and the plan's settings now):

- the error of accepted positions by content, exposure and sub-photosite
  offset (the true position's distance from the nearest whole photosite),
  with the slope of the error on that offset (a scale bias);
- how often the error falls within two stated sigmas, on the seeds the
  sigma's constants were fitted on and on the seeds held out;
- what was refused and why.

  python rework-sweep.py SWEEP.tsv [--fit TRAIN_SEEDS]

`--fit 0,1`: fit SIGMA_SCALE and SIGMA_FLOOR (pixel-shift-windows.rs) on
those seeds from the sigma column (taken as the raw combination's error,
so run the sweep with SIGMA_SCALE = 1 and SIGMA_FLOOR = 0 to fit), so that
95 % of the errors fall within two sigmas both among the members with the
smaller and the larger raw errors; then report coverage on the rest.
"""
import csv
import math
import sys
from collections import defaultdict


def load(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            for k in ("level", "noise", "r", "truth", "est", "err", "spread", "sigma"):
                r[k] = float(r[k]) if r[k] not in ("", "NaN") else math.nan
            r["seed"] = int(r["seed"])
            if r["sigma"] != r["sigma"] and r["arm"] == "witness":
                pass
            r["accepted"] = r["accepted"] == "true"
            r["frac"] = r["truth"] - round(r["truth"])
            rows.append(r)
    return rows


def stats(sel):
    e = [r["err"] for r in sel if math.isfinite(r["err"])]
    if not e:
        return "n 0"
    n = len(e)
    rms = math.sqrt(sum(x * x for x in e) / n)
    a = sorted(abs(x) for x in e)
    p95 = a[min(n - 1, int(0.95 * n))]
    fr = [(r["frac"], r["err"]) for r in sel if math.isfinite(r["err"])]
    sxx = sum(f * f for f, _ in fr)
    slope = sum(f * x for f, x in fr) / sxx if sxx > 0 else math.nan
    return f"n {n:4d} rms {rms:.4f} p95 {p95:.4f} worst {a[-1]:.4f} slope on offset {slope:+.4f}"


def coverage(sel, c=1.0, f=0.0):
    v = [
        abs(r["err"]) <= 2 * math.hypot(c * r["sigma"], f)
        for r in sel
        if math.isfinite(r["err"]) and math.isfinite(r["sigma"])
    ]
    return (100.0 * sum(v) / len(v), len(v)) if v else (math.nan, 0)


def fit(sel):
    """(c, f) giving 95 % within two sigmas in each half by raw sigma."""
    sel = [r for r in sel if math.isfinite(r["err"]) and math.isfinite(r["sigma"])]
    sel.sort(key=lambda r: r["sigma"])
    lo, hi = sel[: len(sel) // 2], sel[len(sel) // 2 :]
    best = None
    for fi in range(0, 101):
        f = fi * 0.0001
        for ci in range(10, 601):
            c = ci * 0.01
            a, b = coverage(lo, c, f)[0], coverage(hi, c, f)[0]
            if a >= 95.0 and b >= 95.0:
                cost = sum(math.hypot(c * r["sigma"], f) for r in sel)
                if best is None or cost < best[0]:
                    best = (cost, c, f)
                break
    return best[1], best[2]


def main():
    rows = load(sys.argv[1])
    train = None
    if "--fit" in sys.argv:
        train = {int(s) for s in sys.argv[sys.argv.index("--fit") + 1].split(",")}
    for arm in ("before", "now"):
        arm_rows = [r for r in rows if r["arm"] == arm]
        acc = [r for r in arm_rows if r["accepted"]]
        print(f"== {arm}: {len(arm_rows)} values, {len(acc)} accepted")
        print(f"  all accepted           {stats(acc)}")
        for c in sorted({r["content"] for r in arm_rows}):
            print(f"  {c:22s} {stats([r for r in acc if r['content'] == c])}")
        for lv in sorted({(r["level"], r["noise"]) for r in arm_rows}, reverse=True):
            sel = [r for r in acc if (r["level"], r["noise"]) == lv]
            print(f"  L{lv[0]:.0f} n{lv[1]:.0f}{'':14s} {stats(sel)}")
        print("  by |offset| from the nearest whole photosite (mean error, rms):")
        for lo in [0.0, 0.1, 0.2, 0.3, 0.4]:
            sel = [r for r in acc if lo <= abs(r["frac"]) < lo + 0.1 + (1e-9 if lo == 0.4 else 0)]
            e = [r["err"] for r in sel]
            # Signed with the offset: a scale bias reads positive.
            sg = [r["err"] * (1 if r["frac"] >= 0 else -1) for r in sel]
            if e:
                print(
                    f"    [{lo:.1f}, {lo + 0.1:.1f}): n {len(e):4d} signed mean {sum(sg) / len(sg):+.4f} "
                    f"rms {math.sqrt(sum(x * x for x in e) / len(e)):.4f} worst {max(abs(x) for x in e):.4f}"
                )
        print("  by planted residual r (rms, worst):")
        for rv in sorted({r["r"] for r in arm_rows}):
            print(f"    r {rv:.1f}: {stats([r for r in acc if r['r'] == rv])}")
        reasons = defaultdict(int)
        for r in arm_rows:
            if not r["accepted"] and r["axis"] == "x":
                reasons[r["reason"]] += 1
        print(f"  refused members: {dict(reasons)}")
        bad = [r for r in acc if abs(r["err"]) >= 0.02]
        print(f"  accepted values off by 0.02 or more: {len(bad)}")
        for r in bad[:12]:
            print(
                f"    {r['content']} L{r['level']:.0f} n{r['noise']:.0f} r{r['r']} s{r['seed']} m{r['member']}{r['axis']}: "
                f"err {r['err']:+.4f} sigma {r['sigma']:.4f} spread {r['spread']:.4f} windows {r['windows']}/{r['used']}"
            )
        if arm == "now":
            if train is not None:
                tr = [r for r in acc if r["seed"] in train]
                te = [r for r in acc if r["seed"] not in train]
                c, f = fit(tr)
                print(f"  fitted on seeds {sorted(train)}: SIGMA_SCALE {c:.2f} SIGMA_FLOOR {f:.4f}")
                print(f"    train within 2 sigma {coverage(tr, c, f)[0]:.1f} % of {coverage(tr, c, f)[1]}")
                print(f"    held out within 2 sigma {coverage(te, c, f)[0]:.1f} % of {coverage(te, c, f)[1]}")
                for cn in sorted({r["content"] for r in te}):
                    s = [r for r in te if r["content"] == cn]
                    print(f"      {cn:20s} {coverage(s, c, f)[0]:.1f} % of {coverage(s, c, f)[1]}")
            else:
                seeds = sorted({r["seed"] for r in acc})
                print(f"  within 2 stated sigmas: {coverage(acc)[0]:.1f} % of {coverage(acc)[1]}")
                for s in seeds:
                    sel = [r for r in acc if r["seed"] == s]
                    print(f"    seed {s}: {coverage(sel)[0]:.1f} % of {coverage(sel)[1]}")
                for cn in sorted({r["content"] for r in acc}):
                    sel = [r for r in acc if r["content"] == cn]
                    print(f"    {cn:20s} {coverage(sel)[0]:.1f} % of {coverage(sel)[1]}")
                for lv in sorted({(r["level"], r["noise"]) for r in acc}, reverse=True):
                    sel = [r for r in acc if (r["level"], r["noise"]) == lv]
                    print(f"    L{lv[0]:.0f} n{lv[1]:.0f}{'':12s} {coverage(sel)[0]:.1f} % of {coverage(sel)[1]}")
    witness(rows, train)


def witness_sigma(r, a, b):
    m = abs(r["est"] - round(r["est"]))
    return math.hypot(a, b * m)


def witness(rows, train):
    """The group check's whole-frame fit: its error against the measured
    residual, and the model sigma = hypot(a, b |residual|) fitted on the
    training seeds so that 95 % of errors fall within two sigmas among the
    smaller and the larger residuals alike; coverage on the rest."""
    w = [r for r in rows if r["arm"] == "witness" and r["accepted"] and math.isfinite(r["err"])]
    print(f"== witness (whole-frame fit, structure over 0.8): {len(w)} values")
    print(f"  all                    {stats(w)}")
    for c in sorted({r["content"] for r in w}):
        print(f"  {c:22s} {stats([r for r in w if r['content'] == c])}")
    se = [r["sigma"] for r in w if math.isfinite(r["sigma"])]
    if se:
        cov = sum(abs(r["err"]) <= 2 * r["sigma"] for r in w) / len(w)
        print(f"  the fit's own se: median {sorted(se)[len(se) // 2]:.4f}; errors within 2 se {100 * cov:.1f} %")
    if train is None:
        return
    tr = [r for r in w if r["seed"] in train]
    te = [r for r in w if r["seed"] not in train]
    tr.sort(key=lambda r: abs(r["est"] - round(r["est"])))
    lo, hi = tr[: len(tr) // 2], tr[len(tr) // 2 :]
    best = None
    for ai in range(0, 61):
        a = ai * 0.0005
        for bi in range(0, 81):
            b = bi * 0.005
            ok = all(
                sum(abs(r["err"]) <= 2 * witness_sigma(r, a, b) for r in half) >= 0.95 * len(half)
                for half in (lo, hi)
            )
            if ok:
                cost = sum(witness_sigma(r, a, b) for r in tr)
                if best is None or cost < best[0]:
                    best = (cost, a, b)
                break
    _, a, b = best
    cov = lambda sel: 100.0 * sum(abs(r["err"]) <= 2 * witness_sigma(r, a, b) for r in sel) / max(1, len(sel))
    print(f"  fitted on seeds {sorted(train)}: WITNESS_SIGMA_FLOOR {a:.4f} WITNESS_SIGMA_SLOPE {b:.3f}")
    print(f"    train within 2 sigma {cov(tr):.1f} % of {len(tr)}; held out {cov(te):.1f} % of {len(te)}")
    for c in sorted({r["content"] for r in te}):
        sel = [r for r in te if r["content"] == c]
        print(f"      {c:20s} {cov(sel):.1f} % of {len(sel)}")


if __name__ == "__main__":
    main()
