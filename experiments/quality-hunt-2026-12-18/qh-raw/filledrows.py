"""P6's filled blue rows at each exposure: per blue sensor row, the temporal variance of same-member pairs
over the model, rows in the profile's list against the other blue rows. Lit repeats at one position.
Usage: python filledrows.py DIR..."""
import os, sys, re
import numpy as np
import rawio
G, RN = 0.404, 1.334
txt = open(r"C:\strehl-scratch\impl\wt\qh-raw\crates\strehl-core\profiles\ilce-7cr.toml").read()
rows = [int(x) for x in re.search(r"\nrows = \[(.*?)\]", txt, re.S).group(1).replace("\n", " ").split(",") if x.strip()]
for d in sys.argv[1:]:
    fi = rawio.frame_index(d); mem = {}
    for n in sorted(fi): mem.setdefault(fi[n]["member"], []).append(n)
    sh = fi[sorted(fi)[0]]["shutter_s"]; R = []
    for m, ns in sorted(mem.items()):
        if len(ns) < 2: continue
        fr = []
        for n in ns[:2]:
            p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "fr"))
            a, info = rawio.read_tiff(p); os.remove(p)
            fr.append(a.astype(np.float64))
        a, b = fr
        x0 = 32
        blue_rows = np.arange(21, 20 + 6336, 2)  # full-buffer rows with blue at odd columns
        A = a[blue_rows][:, x0 + 1:x0 + 9504:2] - 512; Bm = b[blue_rows][:, x0 + 1:x0 + 9504:2] - 512
        k = A.mean() / Bm.mean()
        D = (A - k * Bm) / np.sqrt(1 + k * k)
        lvl = (A + Bm) / 2
        ok = (lvl > 50) & (lvl < 12000)
        ratio = np.array([np.var(D[i][ok[i]]) / np.mean(G * lvl[i][ok[i]] + RN ** 2) if ok[i].sum() > 200 else np.nan for i in range(len(blue_rows))])
        isf = np.isin(blue_rows, rows)
        R.append((np.nanmedian(ratio[isf]), np.nanmedian(ratio[~isf]), isf.sum()))
    R = np.array(R)
    print(f"{sh:g} s: filled rows var/model {R[:,0].mean():.3f}, other blue rows {R[:,1].mean():.3f}, factor {R[:,0].mean()/R[:,1].mean():.3f} ({int(R[0,2])} listed rows, {len(R)} member pairs)", flush=True)
