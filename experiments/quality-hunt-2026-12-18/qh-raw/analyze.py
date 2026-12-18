"""Per-stack analysis of a stackscan output (lane qh-raw).

Usage: python analyze.py OUTDIR [--step UNITS] > summary.txt ; writes OUTDIR/summary.json

Sections: exposure use (lead 2), level stability (lead 3), rung banding (lead 3), ground/black (lead 7),
focus curves by tile and colour (leads 5 and 6).
"""
import argparse
import csv
import json
import os

import numpy as np

G = 0.4040
RN = 1.334
USABLE = 15360 - 512
CONTAINER = 16383 - 512
CH = ("R", "G1", "G2", "B")


def load(out):
    rows = list(csv.DictReader(open(os.path.join(out, "frames.csv"))))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except ValueError:
                pass
    t = np.load(os.path.join(out, "tiles.npz"))
    m = np.load(os.path.join(out, "masks.npz"))
    return rows, t, m


def smooth_resid(y, w=9):
    y = np.asarray(y, float)
    n = len(y)
    out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - w // 2), min(n, i + w // 2 + 1)
        out[i] = np.median(y[lo:hi])
    return y / out - 1


def peak(curve):
    """Sub-plane peak of a 1-D curve by a parabola through the max and its neighbours."""
    i = int(np.argmax(curve))
    if i == 0 or i == len(curve) - 1:
        return float(i), i
    a, b, c = curve[i - 1], curve[i], curve[i + 1]
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den < 0 else 0.0
    return i + float(np.clip(off, -0.5, 0.5)), i


def fwhm(curve, i):
    h = curve[i] / 2
    lo = i
    while lo > 0 and curve[lo] > h:
        lo -= 1
    hi = i
    while hi < len(curve) - 1 and curve[hi] > h:
        hi += 1
    cut = curve[lo] > h or curve[hi] > h
    return hi - lo, cut


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    a = ap.parse_args()
    rows, t, m = load(a.out)
    keys = [k.split("|") for k in t["keys"]]
    S = {}
    base = [i for i, r in enumerate(rows) if r["tier"] == "base" and r["member"] == 1]
    base.sort(key=lambda i: rows[i]["plane"])
    shutter = rows[base[0]]["shutter"]
    S["planes"] = len(base)
    S["base_shutter_s"] = shutter
    S["minutes"] = (rows[base[-1]]["t_ms"] - rows[base[0]]["t_ms"]) / 60000
    foc = np.array([rows[i]["focus"] for i in base])
    S["focus_range"] = [float(foc[0]), float(foc[-1])]
    S["step_units_median"] = float(np.median(np.abs(np.diff(foc)))) if len(foc) > 1 else None

    # ---- lead 2: exposure use over the subject (base member 1 frames)
    ex = {}
    for c in CH:
        p99 = np.array([rows[i][f"{c}_p99"] for i in base])
        p999 = np.array([rows[i][f"{c}_p999"] for i in base])
        p50 = np.array([rows[i][f"{c}_p50"] for i in base])
        clip = np.array([rows[i][f"{c}_clip15360_subj"] for i in base])
        ex[c] = dict(p50_med=float(np.median(p50)), p99_med=float(np.median(p99)), p99_max=float(p99.max()),
                     p999_max=float(p999.max()), stops_free_p99_med=float(np.log2(USABLE / np.median(p99))),
                     stops_free_p99_max=float(np.log2(USABLE / p99.max())),
                     clip_subj_mean=float(clip.mean()), clip_subj_max=float(clip.max()),
                     e_at_p50=float(np.median(p50) / G))
    g50 = (ex["G1"]["p50_med"] + ex["G2"]["p50_med"]) / 2
    ex["R_over_G_stops"] = float(np.log2(ex["R"]["p50_med"] / g50))
    ex["B_over_G_stops"] = float(np.log2(ex["B"]["p50_med"] / g50))
    ex["readlim_share_max"] = float(max(rows[i][f"{c}_readlim_share"] for i in base for c in CH))
    # subject tiles' shadows: tile means over the subject at tile scale (64 sub-plane px)
    lev = t["level"]  # frames x 4 x ty x tx
    subj = m["subject"]
    ty, tx = lev.shape[2], lev.shape[3]
    sm = subj[: ty * 4, : tx * 4].reshape(ty, 4, tx, 4).mean(axis=(1, 3)) > 0.99
    idx_b = [rows.index(rows[i]) for i in base]
    tl = lev[idx_b][:, :, sm]  # planes x 4 x tiles
    tmax = tl.max(axis=0)       # brightest over planes per tile
    for ci, c in enumerate(CH):
        ex[c]["tile_p10_dn"] = float(np.percentile(tmax[ci], 10))
        ex[c]["tile_p10_e"] = float(np.percentile(tmax[ci], 10) / G)
    S["exposure"] = ex

    # ---- lead 3: level stability: whole-frame mean (flux is conserved by defocus) per plane
    mean_all = np.array([(rows[i]["G1_mean_all"] + rows[i]["G2_mean_all"]) / 2 for i in base])
    res = smooth_resid(mean_all)
    S["plane_level_resid_rms_pct"] = float(100 * np.sqrt(np.mean(res ** 2)))
    S["plane_level_resid_max_pct"] = float(100 * np.max(np.abs(res)))
    S["plane_level_trend_pct"] = float(100 * (mean_all[-5:].mean() / mean_all[:5].mean() - 1))
    # within groups: members' whole-frame mean against member 1
    grp = {}
    for i, r in enumerate(rows):
        if r["tier"] == "base":
            grp.setdefault(r["plane"], {})[int(r["member"])] = (r["G1_mean_all"] + r["G2_mean_all"]) / 2
    rat = []
    for pl, d in grp.items():
        if len(d) == 4:
            rat.append([d[k] / d[1] - 1 for k in (2, 3, 4)])
    if rat:
        rat = 100 * np.array(rat)
        S["member_level_vs_m1_pct"] = dict(n_groups=len(rat), mean=rat.mean(0).round(3).tolist(),
                                           rms=np.sqrt((rat ** 2).mean(0)).round(3).tolist(),
                                           max_abs=float(np.abs(rat).max()))

    # ---- lead 3: rung banding: row ratio rung / base of the same plane over the lit mask
    rowg = t["rowg"]
    byplane = {}
    for i, r in enumerate(rows):
        if r["member"] == 1:
            byplane.setdefault(r["plane"], {})[(r["tier"], r["shutter"])] = i
    band = {}
    for pl, d in byplane.items():
        if ("base", shutter) not in d:
            continue
        b = rowg[d[("base", shutter)]]
        for (tier, sh), i in d.items():
            if tier != "highlight":
                continue
            h = rowg[i]
            ok = (b > 200) & (h > 0) & np.isfinite(h) & np.isfinite(b)
            if ok.sum() < 500:
                continue
            ratio = np.where(ok, h / np.where(b > 0, b, 1), np.nan)
            rr = ratio[ok]
            rr = rr / np.median(rr)
            # detrend with a 151-row running mean, keep the row-scale wiggle
            k = 151
            pad = np.pad(rr, k // 2, mode="edge")
            trend = np.convolve(pad, np.ones(k) / k, mode="valid")
            wig = rr / trend - 1
            # expected from photon noise of the rung's row mean: per row, mean over n lit samples
            nlit = (m["lit"].sum(1).repeat(16)[: len(b)])[ok]
            sig = np.sqrt(G * h[ok] * np.median(rr) + RN ** 2) / np.maximum(h[ok], 1) / np.sqrt(np.maximum(nlit * 16, 1))
            spec = np.abs(np.fft.rfft(wig - wig.mean())) ** 2
            fpk = int(np.argmax(spec[5:]) + 5)
            band.setdefault(sh, []).append(dict(plane=pl, rms_pct=float(100 * wig.std()),
                                                noise_pct=float(100 * np.sqrt(np.mean(sig ** 2))),
                                                period_rows=float(len(wig) / fpk), ratio=float(np.median(ratio[ok]))))
    S["rung_banding"] = {f"{sh:g}": dict(n=len(v), rms_pct_med=float(np.median([x["rms_pct"] for x in v])),
                                         noise_pct_med=float(np.median([x["noise_pct"] for x in v])),
                                         period_rows_med=float(np.median([x["period_rows"] for x in v])),
                                         ratio_med=float(np.median([x["ratio"] for x in v])),
                                         ratio_nominal=float(sh / shutter))
                         for sh, v in band.items()}

    # ---- rungs: were they needed? pinned samples (16383) in the base frame of the planes that have rungs
    NS = 3168 * 4752
    pin = lambda r: sum(r[f"{c}_clip16383_all"] for c in CH) * NS
    rung = {}
    for pl, d in byplane.items():
        if ("base", shutter) not in d:
            continue
        b = rows[d[("base", shutter)]]
        hl = sorted(((sh, i) for (tier, sh), i in d.items() if tier == "highlight"), reverse=True)
        for sh, i in hl:
            x = rung.setdefault(f"{sh:g}", dict(groups=0, base_pinned64=0, rung_pinned64=0))
            x["groups"] += 1
            x["base_pinned64"] += int(pin(b) >= 64)
            x["rung_pinned64"] += int(pin(rows[i]) >= 64)
    for k, x in rung.items():
        x["capture_s"] = round(x["groups"] * (4 * float(k) + 3.1), 1)
    S["rungs"] = rung
    S["base_planes_pinned64"] = int(sum(pin(rows[i]) >= 64 for i in base))

    # ---- lead 7: ground level (dark ground) by tier over time
    gr = {}
    for i, r in enumerate(rows):
        if r["member"] != 1:
            continue
        key = f"{r['tier']}@{r['shutter']:g}"
        gr.setdefault(key, []).append((r["t_ms"], [r[f"{c}_ground_mean"] for c in CH]))
    S["ground_mean_dn"] = {}
    for key, v in gr.items():
        v.sort()
        arr = np.array([x[1] for x in v])
        n = len(arr)
        q = max(1, n // 5)
        S["ground_mean_dn"][key] = dict(first_fifth=arr[:q].mean(0).round(3).tolist(),
                                        last_fifth=arr[-q:].mean(0).round(3).tolist(), n=n)

    # ---- leads 5 and 6: focus curves by tile and colour on base member 1
    E = t["energy"][idx_b]  # planes x 4 x ty x tx
    n = E.shape[0]
    noise_floor = np.median(np.abs(E), axis=0)  # per channel/tile, robust floor scale
    Eg = (E[:, 1] + E[:, 2]) / 2
    L = lev[idx_b]
    bias = 20.0 * (G * np.clip(np.median(L, axis=0), 0, None) + RN ** 2) * 4096.0  # 4 x ty x tx
    biasg = (bias[1] + bias[2]) / 2  # the bias each green energy had removed, averaged
    res5 = dict(n_planes=n)
    peaks = {}
    good = np.zeros((ty, tx), bool)
    wid, cutw = [], 0
    pg = np.full((ty, tx), np.nan)
    for y in range(ty):
        for x in range(tx):
            if not sm[y, x]:
                continue
            cg = Eg[:, y, x]
            # smooth over 3 planes
            cs = np.convolve(np.pad(cg, 1, mode="edge"), np.ones(3) / 3, mode="valid")
            pk, i = peak(cs)
            floor = np.median(cs)
            if cs[i] < 4 * max(floor, 1e-9) or cs[i] < 2.0 * biasg[y, x]:
                continue
            good[y, x] = True
            pg[y, x] = pk
            w, cut = fwhm(cs, i)
            if not cut:
                wid.append(w)
            else:
                cutw += 1
    gi = good.sum()
    res5["tiles_subject"] = int(sm.sum())
    res5["tiles_with_peak"] = int(gi)
    pgv = pg[good]
    res5["peak_at_first2"] = float(np.mean(pgv < 1.5)) if gi else None
    res5["peak_at_last2"] = float(np.mean(pgv > n - 2.5)) if gi else None
    res5["fwhm_planes_med"] = float(np.median(wid)) if wid else None
    res5["fwhm_planes_p10_p90"] = [float(np.percentile(wid, 10)), float(np.percentile(wid, 90))] if wid else None
    res5["fwhm_cut_by_ends"] = cutw
    hist = np.histogram(pgv, bins=min(20, n), range=(0, n - 1))[0]
    res5["peak_hist"] = hist.tolist()
    S["depth"] = res5

    # colour: peaks per channel on the tiles where green peaks inside
    res6 = {}
    for ci, c in enumerate(CH):
        offs, keep = [], []
        for y in range(ty):
            for x in range(tx):
                if not good[y, x] or pg[y, x] < 3 or pg[y, x] > n - 4:
                    continue
                cc = E[:, ci, y, x]
                cs = np.convolve(np.pad(cc, 1, mode="edge"), np.ones(3) / 3, mode="valid")
                pk, i = peak(cs)
                if cs[i] < 4 * max(np.median(cs), 1e-9) or cs[i] < 2.0 * bias[ci, y, x] or i in (0, n - 1):
                    continue
                offs.append(pk - pg[y, x])
                ig = int(round(pg[y, x]))
                keep.append(max(cs[ig], 0) / cs[i])
        if offs:
            offs = np.array(offs)
            res6[c] = dict(n=len(offs), off_med=float(np.median(offs)),
                           off_iqr=[float(np.percentile(offs, 25)), float(np.percentile(offs, 75))],
                           amp_kept_at_green_peak_med=float(np.median(np.sqrt(keep))),
                           amp_kept_p10=float(np.percentile(np.sqrt(keep), 10)))
    if "G1" in res6 and "G2" in res6:
        pass
    # null: G1 against G2 directly
    offs = []
    for y in range(ty):
        for x in range(tx):
            if not good[y, x] or pg[y, x] < 3 or pg[y, x] > n - 4:
                continue
            p1, _ = peak(np.convolve(np.pad(E[:, 1, y, x], 1, mode="edge"), np.ones(3) / 3, mode="valid"))
            p2, _ = peak(np.convolve(np.pad(E[:, 2, y, x], 1, mode="edge"), np.ones(3) / 3, mode="valid"))
            offs.append(p1 - p2)
    if offs:
        res6["null_G1_minus_G2"] = dict(n=len(offs), med=float(np.median(offs)),
                                        iqr=[float(np.percentile(offs, 25)), float(np.percentile(offs, 75))])
    S["colour_focus"] = res6
    # radial dependence of R and B offsets: inner and outer halves of the field
    rad = {}
    yy, xx = np.mgrid[0:ty, 0:tx]
    r = np.hypot((yy + 0.5) / ty - 0.5, ((xx + 0.5) / tx - 0.5) * tx / ty)
    for ci, c in ((0, "R"), (3, "B")):
        inner, outer = [], []
        for y in range(ty):
            for x in range(tx):
                if not good[y, x] or pg[y, x] < 3 or pg[y, x] > n - 4:
                    continue
                cs = np.convolve(np.pad(E[:, ci, y, x], 1, mode="edge"), np.ones(3) / 3, mode="valid")
                pk, i = peak(cs)
                if cs[i] < 4 * max(np.median(cs), 1e-9) or cs[i] < 2.0 * bias[ci, y, x] or i in (0, n - 1):
                    continue
                (inner if r[y, x] < 0.3 else outer).append(pk - pg[y, x])
        rad[c] = dict(inner=(len(inner), float(np.median(inner)) if inner else None),
                      outer=(len(outer), float(np.median(outer)) if outer else None))
    S["colour_focus_radial"] = rad
    np.save(os.path.join(a.out, "green_peak.npy"), pg)
    json.dump(S, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
