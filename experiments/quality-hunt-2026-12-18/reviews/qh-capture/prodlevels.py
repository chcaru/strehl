"""Review of qh-capture entry 07 on the product stack (hold 1): each group's members' light on the blocks lit
in member 1 and clipped in no member (blocks.py's npz), the colour slope within groups, the plug power and
voltage the host journalled with each group, and the 1.3 s rung of plane 7 (1-based), whose ratio the
highlight fusion refused.

Usage: python -I prodlevels.py <product npz> <capture dir> <out.txt>
"""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
ev = [json.loads(l) for l in open(sys.argv[2] + "/events.jsonl", encoding="utf-8") if l.strip()]
buf = [e for e in ev if e["event"] == "capture_buffered"]
fr = list(z["frames"])
m = z["means"].astype(np.float64)
cl = z["clips"]
rows = []
for gi, b in enumerate(buf):
    d = b["data"]
    code = d["exposure"]["shutter"]
    t = (code >> 16) / (code & 0xFFFF)
    nums = [4 * gi + k for k in range(1, 5)]
    if not all(n in fr for n in nums):
        continue
    ii = [fr.index(n) for n in nums]
    g = 0.5 * (m[ii, 1] + m[ii, 3])
    mask = (g[0] > 0.3 * np.percentile(g[0], 99)) & (cl[ii].max(axis=(0, 1)) == 0)
    G = g[:, mask].sum(axis=1)
    R = m[ii, 0][:, mask].sum(axis=1)
    B = m[ii, 2][:, mask].sum(axis=1)
    lamp = d.get("lamp") or {}
    rows.append(dict(g=gi, plane=d.get("ordinal"), t=t, unix=b["unix_ms"] / 1000, G=G, R=R, B=B,
                     W=lamp.get("watts"), V=lamp.get("voltage")))
L = []
for t in sorted({r["t"] for r in rows}, reverse=True):
    q = [r for r in rows if r["t"] == t]
    sp = np.array([100 * (r["G"].max() - r["G"].min()) / r["G"].mean() for r in q])
    rel = np.array([r["G"] / r["G"][0] for r in q])
    L.append(f"{t:g} s groups {len(q)}: member spread median {np.median(sp):.2f} %, max {sp.max():.2f} %, over 2 % "
             f"{(sp > 2).sum()}; members 2/3/4 over member 1, rms % "
             + " / ".join(f"{100 * np.sqrt(np.mean((rel[:, k] - 1) ** 2)):.2f}" for k in (1, 2, 3))
             + "; member 1 over the mean of 2-4, median " + f"{np.median(rel[:, 0] / rel[:, 1:].mean(axis=1)):.3f}")
base = [r for r in rows if r["t"] == 8.0]
dl, dr, db = [], [], []
for r in rows:
    lg = np.log(r["G"])
    dl += list(lg - lg.mean())
    dr += list(np.log(r["R"] / r["G"]) - np.log(r["R"] / r["G"]).mean())
    db += list(np.log(r["B"] / r["G"]) - np.log(r["B"] / r["G"]).mean())
L.append(f"colour within groups: d ln(R/G)/d ln G {np.polyfit(dl, dr, 1)[0]:+.3f}, d ln(B/G)/d ln G {np.polyfit(dl, db, 1)[0]:+.3f}")
w = np.array([r["W"] for r in base])
v = np.array([r["V"] for r in base])
m4 = np.log([r["G"][3] / r["G"].mean() for r in base])
sp = np.array([100 * (r["G"].max() - r["G"].min()) / r["G"].mean() for r in base])
L.append(f"base groups: plug {w.min():.1f}-{w.max():.1f} W, mains {v.min():.1f}-{v.max():.1f} V")
dw = np.abs(np.diff(w))
L.append(f"r(member spread, |plug step to the next group|) {np.corrcoef(sp[1:], dw)[0, 1]:.2f}; r(spread, voltage) "
         f"{np.corrcoef(sp, v)[0, 1]:.2f}")
L.append("spread by base plane (0-based), with plug W:")
L.append("  " + " ".join(f"{r['plane']}:{100 * (r['G'].max() - r['G'].min()) / r['G'].mean():.1f}({r['W']})" for r in base))
for r in rows:
    if r["plane"] == 6:
        L.append(f"plane 6 (1-based 7), {r['t']:g} s: members over member 1 " + " ".join(f"{x / r['G'][0]:.3f}" for x in r["G"])
                 + f"; plug {r['W']} W")
open(sys.argv[3], "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))
