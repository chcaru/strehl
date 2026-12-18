"""Review of qh-capture entry 07: the light per frame on a fixed mask of smooth lit blocks, per colour,
against the lamp plug's power and the mains voltage the host journalled with each group.

Input: blocks.py's npz files (32 x 32-site block means per CFA plane) and each run's events.jsonl
(capture_buffered: exposure, lamp watts and voltage, one reading a group taken when the group is
buffered, 1 to 3 s old). The mask is fixed once for all runs at the repeat plane (60,680): blocks lit in
C's first frame (G1 over 20 % of its 99th percentile), never at or over 15000 DN in any frame of any run,
and smooth (each block within 5 % of the mean of its four neighbours in C's first frame). A frame's level
per colour is the sum of its masked block means over the same sum in C's first frame, divided by the
shutter ratio (nominal times) and the ISO ratio. This differs from the lane's estimator (the whole-area
mean of the central 80 %).

Usage: python -I levels_roi.py <blocks_dir> <night11_dir> <out_prefix>
Writes <out_prefix>-frames.tsv, <out_prefix>-groups.tsv (the spread file furnace.py reads) and a summary.
"""
import json
import sys
from pathlib import Path

import numpy as np

bdir, n11, pre = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
SHUT = {5242890: 8.0, 655370: 1.0, 131082: 2.0, 851978: 1.3, 65544: 0.125}
runs = sorted(p for p in bdir.glob("*.npz") if not p.name.startswith("product"))
data = {}
for p in runs:
    s, r = p.stem.split("--")
    if s not in ("C", "C2", "E-R4", "G-R5-furnace"):
        continue
    z = np.load(p)
    ev = [json.loads(l) for l in open(n11 / s / r / "events.jsonl", encoding="utf-8") if l.strip()]
    buf = [e for e in ev if e["event"] == "capture_buffered"]
    data[(s, r)] = (z["frames"], z["means"].astype(np.float64), z["clips"], buf)
ref_m = data[("C", "stack-1797596038605-115392")][1][0]
g1 = ref_m[1]
lit = g1 > 0.2 * np.percentile(g1, 99)
nb = np.zeros_like(g1)
nb[1:-1, 1:-1] = 0.25 * (g1[:-2, 1:-1] + g1[2:, 1:-1] + g1[1:-1, :-2] + g1[1:-1, 2:])
smooth = np.zeros_like(lit)
smooth[1:-1, 1:-1] = np.abs(g1[1:-1, 1:-1] / np.maximum(nb[1:-1, 1:-1], 1) - 1) < 0.05
mask = lit & smooth
for (s, r), (fr, m, c, buf) in data.items():
    mask &= (c.max(axis=(0, 1)) == 0)
ref = ref_m[:, mask].sum(axis=1)
rows = []
for (s, r), (fr, m, c, buf) in data.items():
    for i, n in enumerate(fr):
        g = (n - 1) // 4
        b = buf[g]["data"] if g < len(buf) else {}
        ex = b.get("exposure", {})
        code = ex.get("shutter")
        t = (code >> 16) / (code & 0xFFFF) if code else np.nan  # Sony: numerator << 16 | denominator
        iso = ex.get("iso", 100)
        lamp = b.get("lamp") or {}
        lev = m[i][:, mask].sum(axis=1) / ref / (t / 8.0) / (iso / 100.0)
        rows.append(dict(set=s, run=r, frame=int(n), group=g, member=(n - 1) % 4 + 1,
                         t=buf[g]["unix_ms"] / 1000.0 if g < len(buf) else np.nan, shutter=t, iso=iso,
                         watts=lamp.get("watts"), volts=lamp.get("voltage"),
                         R=lev[0], G=0.5 * (lev[1] + lev[3]), B=lev[2]))
rows.sort(key=lambda d: (d["t"], d["frame"]))
with open(pre + "-frames.tsv", "w", encoding="utf-8", newline="\n") as fh:
    keys = ["set", "run", "frame", "group", "member", "t", "shutter", "iso", "watts", "volts", "R", "G", "B"]
    fh.write("\t".join(keys) + "\n")
    for d in rows:
        fh.write("\t".join(f"{d[k]:.5f}" if isinstance(d[k], float) else str(d[k]) for k in keys) + "\n")
# Groups.
grp = {}
for d in rows:
    grp.setdefault((d["set"], d["run"], d["group"]), []).append(d)
G = []
for (s, r, g), ms in grp.items():
    if len(ms) != 4:
        continue
    ms.sort(key=lambda d: d["member"])
    gl = np.array([d["G"] for d in ms])
    G.append(dict(set=s, run=r, group=g, t=ms[0]["t"], shutter=ms[0]["shutter"], iso=ms[0]["iso"],
                  watts=ms[0]["watts"], volts=ms[0]["volts"], mean=gl.mean(), m4=gl[3],
                  spread=100 * (gl.max() - gl.min()) / gl.mean(),
                  rg=np.array([d["R"] / d["G"] for d in ms]), bg=np.array([d["B"] / d["G"] for d in ms]), gl=gl))
G.sort(key=lambda d: d["t"])
with open(pre + "-groups.tsv", "w", encoding="utf-8", newline="\n") as fh:
    fh.write("set\trun\tgroup\tt\tshutter\tspread\tmean\twatts\tvolts\n")
    for d in G:
        fh.write(f"{d['set']}\t{d['run']}\t{d['group']}\t{d['t']:.1f}\t{d['shutter']}\t{d['spread']:.3f}\t"
                 f"{d['mean']:.5f}\t{d['watts']}\t{d['volts']}\n")
L = [f"mask: {mask.sum()} blocks of {mask.size} (32 x 32 sites a block, per plane)"]
L.append("set\tshutter\tgroups\tspread median %\tmax %\tover 2 %\tlevel/8s-equiv mean (C frame 1 = 1)\twatts range")
for s in ("C", "C2", "E-R4", "G-R5-furnace"):
    for sh in sorted({d["shutter"] for d in G if d["set"] == s}):
        q = [d for d in G if d["set"] == s and d["shutter"] == sh]
        for iso in sorted({d["iso"] for d in q}):
            qq = [d for d in q if d["iso"] == iso]
            sp = np.array([d["spread"] for d in qq])
            w = [d["watts"] for d in qq if d["watts"]]
            L.append(f"{s}\t{sh} s ISO {iso}\t{len(qq)}\t{np.median(sp):.2f}\t{sp.max():.2f}\t{(sp > 2).sum()}\t"
                     f"{np.mean([d['mean'] for d in qq]):.4f}\t{min(w):.1f}-{max(w):.1f}")
# Colour slope from within-group deviations (brighter is bluer?).
dl, dr, db = [], [], []
for d in G:
    lg = np.log(d["gl"])
    dl += list(lg - lg.mean())
    dr += list(np.log(d["rg"]) - np.log(d["rg"]).mean())
    db += list(np.log(d["bg"]) - np.log(d["bg"]).mean())
dl, dr, db = map(np.array, (dl, dr, db))
L.append(f"colour within groups: d ln(R/G) / d ln G = {np.polyfit(dl, dr, 1)[0]:+.3f}, "
         f"d ln(B/G) / d ln G = {np.polyfit(dl, db, 1)[0]:+.3f} (frames {len(dl)})")
L.append("filament prediction at 3300 K (Wien, 460/540/600 nm, light ~ T^8): R/G -0.10, B/G +0.17 per unit ln level")
# Light against plug power and voltage, 8 s groups of hold 2 (C, C2, E-R4 8 s) and G.
for name, sel in (("C 8 s", lambda d: d["set"] == "C" and d["shutter"] == 8.0),
                  ("hold 2, all 8 s (C, C2, E-R4)", lambda d: d["set"] in ("C", "C2", "E-R4") and d["shutter"] == 8.0),
                  ("hold 2, every group", lambda d: d["set"] in ("C", "C2", "E-R4")),
                  ("G (furnace)", lambda d: d["set"] == "G-R5-furnace"),
                  ("all at 60,680", lambda d: True)):
    q = [d for d in G if sel(d) and d["watts"]]
    w = np.log([d["watts"] for d in q])
    v = np.log([d["volts"] for d in q])
    lm = np.log([d["mean"] for d in q])
    l4 = np.log([d["m4"] for d in q])
    L.append(f"{name}: n {len(q)}; r(group mean, W) {np.corrcoef(lm, w)[0, 1]:.2f} slope {np.polyfit(w, lm, 1)[0]:.2f}; "
             f"r(member 4, W) {np.corrcoef(l4, w)[0, 1]:.2f} slope {np.polyfit(w, l4, 1)[0]:.2f}; "
             f"r(mean, V) {np.corrcoef(lm, v)[0, 1]:.2f}; W {np.exp(w.min()):.1f}-{np.exp(w.max()):.1f}, "
             f"V {np.exp(v.min()):.1f}-{np.exp(v.max()):.1f}")
# E-R4: light per arm (equal light?) by round.
L.append("E-R4 arms, group mean level (8 s equivalent) in time order:")
for d in G:
    if d["set"] == "E-R4":
        L.append(f"  {d['shutter']} s ISO {d['iso']}  {d['mean']:.4f}  spread {d['spread']:.2f} %  {d['watts']} W")
open(pre + "-summary.txt", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))
