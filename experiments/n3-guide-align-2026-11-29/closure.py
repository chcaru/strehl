"""Triangle closure of guide edges: plane p -> guide a, p -> guide b, against
the direct guide a -> guide b edge (both f/22, every tile).

    python closure.py <guide-report.json>

For each guide pair (a, b) with a direct edge and each plane with accepted
edges to both, the plane-mediated transform t_pa^-1 then t_pb should equal
t_ab. Its worst-corner disagreement is binned by where the plane sits between
the two guides (fraction 0 = at a's focus, 1 = at b's). A bias in plane-guide
edges that grows with the plane's focus distance from the guide shows as a
closure error that varies with the fraction; a constant floor is noise.
"""
import cmath
import json
import sys


def sim(r):
    return (cmath.rect(1.0 + r["scale_ppm"] * 1e-6, r["rotation_mrad"] * 1e-3), complex(r["tx_px"], r["ty_px"]))


def inv(t):
    a = 1 / t[0]
    return (a, -t[1] * a)


def then(p, q):
    return (p[0] * q[0], q[0] * p[1] + q[1])


def parts(x, y, w, h):
    da, db = x[0] - y[0], x[1] - y[1]
    c = max(abs(da * complex(sx * w / 2, sy * h / 2) + db) for sx in (-1, 1) for sy in (-1, 1))
    return c, (abs(x[0]) - abs(y[0])) * 1e6, (cmath.phase(x[0]) - cmath.phase(y[0])) * 1e3, db


def median(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


r = json.load(open(sys.argv[1]))
w, h = r["plane"]
pos = r["positions"]
G = r["guides"]
pe = {(e["plane"], e["guide"]): sim(e) for e in r["plane_edges"] if e["accepted"]}
rows = []
for e in r["guide_edges"]:
    a, b = e["a"], e["b"]
    pa, pb = G[a]["position"], G[b]["position"]
    if pa == pb:
        continue
    tab = sim(e)
    for p in range(len(pos)):
        if (p, a) in pe and (p, b) in pe:
            via = then(inv(pe[(p, a)]), pe[(p, b)])
            c, ds, dr, db = parts(via, tab, w, h)
            rows.append({"a": a, "b": b, "frac": (pos[p] - pa) / (pb - pa), "corner": c, "dscale_ppm": ds,
                         "drot_mrad": dr, "dtx": db.real, "dty": db.imag})
print(f"{len(rows)} closures over {len(set((x['a'], x['b']) for x in rows))} guide pairs")
bins = [(-1.5, -0.25), (-0.25, 0.25), (0.25, 0.75), (0.75, 1.25), (1.25, 2.5)]
out = []
for lo, hi in bins:
    s = [x for x in rows if lo <= x["frac"] < hi]
    if s:
        row = {"frac": [lo, hi], "n": len(s), "corner_median": median([x["corner"] for x in s]),
               "dscale_ppm_median": median([x["dscale_ppm"] for x in s]),
               "drot_mrad_median": median([x["drot_mrad"] for x in s]),
               "dtx_median": median([x["dtx"] for x in s]), "dty_median": median([x["dty"] for x in s])}
        out.append(row)
        print(f"  frac {lo:+.2f}..{hi:+.2f}: n {len(s):3d}, corner median {row['corner_median']:.2f} px, "
              f"scale {row['dscale_ppm_median']:+.0f} ppm, rot {row['drot_mrad_median']:+.3f} mrad, "
              f"shift ({row['dtx_median']:+.2f}, {row['dty_median']:+.2f})")
print(json.dumps({"closures": len(rows), "corner_median": median([x["corner"] for x in rows]), "bins": out}))
