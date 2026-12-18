"""Per-site temporal variance over all frames of one dark exposure (sensor coordinates), green G2 lattice,
central 2048 x 2048 lattice crop: median and mean of the per-site variance, the share of sites with
variance over 4x the median, and the neighbour correlation of each frame's deviation from the mean frame.
Usage: python darkvar.py DIR..."""
import os, sys
import numpy as np
import rawio
for d in sys.argv[1:]:
    fi = rawio.frame_index(d); names = sorted(fi)
    stack = []
    for n in names:
        p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "dv"))
        a, info = rawio.read_tiff(p); os.remove(p)
        act, _ = rawio.active(a, info)
        g = act[1::2, 0::2].astype(np.float32)
        h, w = g.shape; y0, x0 = h // 2 - 1024, w // 2 - 1024
        stack.append(g[y0:y0 + 2048, x0:x0 + 2048])
    s = np.stack(stack); dev = s - s.mean(0)
    v = s.var(0, ddof=1)
    c = np.mean([np.corrcoef(f[:, :-1].ravel(), f[:, 1:].ravel())[0, 1] for f in dev])
    cv = np.mean([np.corrcoef(f[:-1].ravel(), f[1:].ravel())[0, 1] for f in dev])
    # spectrum: power in the highest quarter of horizontal frequency over the lowest quarter
    ps = np.mean([np.abs(np.fft.rfft(f, axis=1)) ** 2 for f in dev[:4]], axis=(0, 1))
    q = len(ps) // 4
    print(f"{fi[names[0]]['shutter_s']:>5g} s, {len(names)} frames: per-site var median {np.median(v):.3f} DN^2 "
          f"(sd {np.sqrt(np.median(v)):.3f}), mean {v.mean():.3f} (sd {np.sqrt(v.mean()):.3f}), share over 4x median "
          f"{(v > 4 * np.median(v)).mean():.4f}; neighbour corr along row {c:+.4f}, along column {cv:+.4f}; "
          f"high/low quarter power {ps[-q:].mean() / ps[1:q].mean():.3f}", flush=True)
