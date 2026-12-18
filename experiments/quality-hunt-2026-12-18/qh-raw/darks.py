"""Lead 7 on tonight's darks (rig night 11, D-early: lamp off, ISO 100, four-shot groups at one position,
1/100 s, 1, 2.5, 4, 5 and 8 s). Active area, per colour lattice. Sensor coordinates: a dark's hot sites
stay put whatever the shift.

Per exposure: the dark level (mean and median above 512) by colour; the temporal sd from frame pairs
(difference / sqrt 2, rms over sites and the bulk by a 1.4826 MAD); the neighbour correlation of the
temporal noise along rows on one colour lattice (a spatial filter in the camera raises it); row and column
offsets of the mean frame (rms); hot sites in the mean frame over 20, 50 and 200 DN above the frame's
median; and, for the sites hot at 1 s, their mean at each exposure (dark signal grows with time unless the
camera filters it away).

Usage: python darks.py DIR...   (each DIR one capture folder of one exposure)
"""
import os
import sys

import numpy as np

import rawio

ref_sites = None
rows_out = []
for d in sys.argv[1:]:
    fi = rawio.frame_index(d)
    names = sorted(fi)
    sh = fi[names[0]]["shutter_s"]
    tmp = os.path.join(rawio.TMP, "darks")
    acc = None
    prev = None
    sds, bulk, corr = [], [], []
    for n in names:
        p = rawio.restore(os.path.join(d, n + ".straw"), tmp)
        a, info = rawio.read_tiff(p)
        os.remove(p)
        act, _ = rawio.active(a, info)
        x = act.astype(np.float32) - 512
        acc = x.copy() if acc is None else acc + x
        if prev is not None and len(sds) < 4:
            dd = (x - prev)[1::2, 0::2] / np.sqrt(2)  # G2 lattice
            sds.append(float(dd.std()))
            bulk.append(float(1.4826 * np.median(np.abs(dd - np.median(dd)))))
            corr.append(float(np.corrcoef(dd[:, :-1].ravel(), dd[:, 1:].ravel())[0, 1]))
            prev = None
        else:
            prev = x
    m = acc / len(names)
    out = dict(shutter=sh, frames=len(names))
    for cn, (dy, dx) in (("R", (0, 0)), ("G1", (0, 1)), ("G2", (1, 0)), ("B", (1, 1))):
        c = m[dy::2, dx::2]
        out[f"{cn}_mean"] = round(float(c.mean()), 3)
    g = m[1::2, 0::2]
    med = float(np.median(g))
    out["G2_median"] = round(med, 3)
    out["row_off_rms"] = round(float((g.mean(1) - g.mean()).std()), 3)
    out["col_off_rms"] = round(float((g.mean(0) - g.mean()).std()), 3)
    allm = m - np.median(m)
    for t in (20, 50, 200):
        out[f"hot>{t}"] = int((allm > t).sum())
    out["temporal_sd_rms"] = round(float(np.mean(sds)), 3) if sds else None
    out["temporal_sd_bulk"] = round(float(np.mean(bulk)), 3) if bulk else None
    out["neighbour_corr"] = round(float(np.mean(corr)), 4) if corr else None
    if ref_sites is None and abs(sh - 1.0) < 1e-6:
        ref_sites = np.argwhere(allm > 20)
    out["_mean"] = m
    rows_out.append(out)
    print({k: v for k, v in out.items() if not k.startswith("_")}, flush=True)

if ref_sites is not None:
    print(f"\nsites over 20 DN at 1 s: {len(ref_sites)}; their mean excess by exposure (DN):")
    for o in sorted(rows_out, key=lambda o: o["shutter"]):
        m = o["_mean"] - np.median(o["_mean"])
        v = m[ref_sites[:, 0], ref_sites[:, 1]]
        print(f"  {o['shutter']:>6g} s: mean {v.mean():8.2f}  median {np.median(v):8.2f}  per second {np.median(v) / o['shutter']:8.2f}")
