"""Score arms of one or more guide reports against another report's guide edges.

    python cross-score.py <truth-report.json> <label>=<report.json>:<arm> [...]

The consistency score of guide-align.rs `consistency()`, recomputed here: for
each guide frame of the truth report, every plane edge p -> g says the guide
sits at P_p then t; the guide's fitted placement is their mean, refit once
without residuals above three times the median; the score of an edge is the
worst-corner distance from the fit (plane px). Placements are the arm's,
rebased to the reference as the report stores them. Use it for arms whose
solve never saw the truth report's edges (the ordinary solve; a placebo run
with guide frames at wrong positions); arms that did see them are scored by
the report itself, leaving each guide out.
"""
import cmath
import json
import sys


def sim(r):
    return (cmath.rect(1.0 + r["scale_ppm"] * 1e-6, r["rotation_mrad"] * 1e-3),
            complex(r["tx_px"], r["ty_px"]))


def then(p, t):
    return (p[0] * t[0], t[0] * p[1] + t[1])


def corner(a, b, w, h):
    da, db = a[0] - b[0], a[1] - b[1]
    return max(abs(da * complex(sx * w / 2, sy * h / 2) + db) for sx in (-1, 1) for sy in (-1, 1))


def median(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


def score(planes, edges, w, h):
    rows = []
    by_guide = {}
    for e in edges:
        if e["accepted"]:
            by_guide.setdefault(e["guide"], []).append(e)
    for g, es in sorted(by_guide.items()):
        views = [(e["plane"], then(sim(planes[e["plane"]]), sim(e))) for e in es if planes[e["plane"]]["placed"]]
        if len(views) < 2:
            continue
        mean = lambda keep: (sum(v[1][0] for k, v in enumerate(views) if keep(k)) / sum(1 for k in range(len(views)) if keep(k)),
                             sum(v[1][1] for k, v in enumerate(views) if keep(k)) / sum(1 for k in range(len(views)) if keep(k)))
        first = mean(lambda k: True)
        r = [corner(v[1], first, w, h) for v in views]
        cut = 3.0 * max(median(r), 1e-6)
        fit = mean(lambda k: r[k] <= cut)
        for p, v in views:
            rows.append({"guide": g, "plane": p, "err_px": corner(v, fit, w, h)})
    return rows


def main():
    truth = json.load(open(sys.argv[1]))
    w, h = truth["plane"]
    edges = truth["plane_edges"]
    when = {g["index"]: g["when"] for g in truth["guides"]}
    out = {}
    for spec in sys.argv[2:]:
        label, rest = spec.split("=", 1)
        path, arm = rest.rsplit(":", 1)
        rep = json.load(open(path))
        a = next(x for x in rep["arms"] if x["name"] == arm)
        rows = score(a["planes"], edges, w, h)
        res = {"n": len(rows), "median": median([x["err_px"] for x in rows])}
        for s in ("before", "after"):
            v = [x["err_px"] for x in rows if when[x["guide"]] == s]
            if v:
                res[s] = median(v)
        out[label] = {r["guide"] * 100000 + r["plane"]: r["err_px"] for r in rows}
        if len(out) > 1:
            base = next(iter(out.values()))
            keys = sorted(set(base) & set(out[label]))
            res["paired_median_diff_vs_first"] = median([out[label][k] - base[k] for k in keys])
            res["paired_n"] = len(keys)
        print(label, json.dumps(res))


if __name__ == "__main__":
    main()
