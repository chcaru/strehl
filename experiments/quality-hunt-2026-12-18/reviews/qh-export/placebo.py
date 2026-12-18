"""Placebo and registration for the resize share of qh-export-01. Research only.

    python placebo.py <tag> <published original.avif> <arrays-dir>

1. The same Lanczos 3 code as the reference, run on PQ codes instead of light (pq-np): the resize space
   alone, with kernel, support, alignment and precision identical to the reference.
2. Registration of the site's own resize (pq-raw, swscale) against the reference, by phase correlation
   on view203 luma (1/100 px).
3. The black ground: reference pixels exactly 0 in all channels and at least 6 px (at 3200) from any
   non-zero reference pixel; per arm the share that decodes to code 0 and the largest code there.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

sys.path.insert(0, str(Path(__file__).parent))
from rv import decode_pq, png16, pq_decode, pq_encode, pqview, resize, ssim2, view  # noqa: E402


def main():
    tag, orig, d = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    ref = np.load(d / f"{tag}-ref-l3.npy")
    h, w = ref.shape[:2]
    pq_full = decode_pq(orig)
    zero_frac_orig = float((pq_full.max(axis=2) == 0).mean())
    pq_np = pq_decode(np.clip(resize(pq_full, (w, h), "lanczos3"), 0, 1)).astype(np.float32)
    del pq_full
    res = {"orig_code0_frac": round(zero_frac_orig, 4)}
    rp1, rp2 = png16(d / "r1.png", view(ref)), png16(d / "r2.png", pqview(ref))
    res["pq-np"] = {"s2_M1": ssim2(rp1, png16(d / "a.png", view(pq_np))),
                    "s2_M2": ssim2(rp2, png16(d / "a.png", pqview(pq_np)))}
    lum = lambda x: view(x) @ np.array([0.2126, 0.7152, 0.0722])  # noqa: E731
    for arm in ("pq-raw", "site", "lin-crf16-c8"):
        a = np.load(d / f"{tag}-{arm}.npy")
        sh, err, _ = phase_cross_correlation(lum(ref), lum(a), upsample_factor=100)
        res.setdefault("shift_px", {})[arm] = [round(float(s), 3) for s in sh]
    sh, _, _ = phase_cross_correlation(lum(ref), lum(pq_np), upsample_factor=100)
    res["shift_px"]["pq-np"] = [round(float(s), 3) for s in sh]
    nz = ref.max(axis=2) > 0
    ground = ~ndimage.binary_dilation(nz, iterations=6)
    res["ground_frac"] = round(float(ground.mean()), 4)
    arms = {"pq-np": pq_np}
    for arm in ("site", "pq-raw", "pq-crf16", "lin-crf16-c8", "lin-crf12-c4", "zlin-crf16"):
        arms[arm] = np.load(d / f"{tag}-{arm}.npy")
    for arm, a in arms.items():
        codes = np.round(pq_encode(a[ground]) * 1023)
        m = codes.max(axis=1)
        res.setdefault("ground", {})[arm] = {"code0": round(float((m == 0).mean()), 5),
                                             "max": int(m.max()), "p999": float(np.percentile(m, 99.9))}
    for p in ("r1.png", "r2.png", "a.png"):
        (d / p).unlink(missing_ok=True)
    print(json.dumps(res, indent=1))
    (d / f"{tag}-placebo.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
