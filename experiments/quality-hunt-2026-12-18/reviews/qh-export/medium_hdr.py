"""The HDR medium (1600 px; what an HDR phone's tile loads) and thumb, published against linear light.

    python medium_hdr.py <tag> <published original.avif> <site-dir> <out-dir>

Same arms and mappings as hdr_review.py, fewer of them: the published file, the site's command at crf 16,
and the proposed site step (zscale linear, crf 16, cpu-used 8). Research only.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rv import decode_pq, png16, pq_decode, pqview, resize, ssim2, view  # noqa: E402
from hdr_review import site_cmd, zlin_cmd  # noqa: E402

tag, orig, site, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
full = pq_decode(decode_pq(orig)).astype(np.float32)
res = {}
for name, edge in (("medium", 1600), ("thumb", 640)):
    pub = site / f"hdr-{name}.avif"
    s = pq_decode(decode_pq(pub))
    h, w = s.shape[:2]
    ref = np.maximum(resize(full, (w, h), "lanczos3"), 0)
    arms = {"site": (s, pub.stat().st_size)}
    p = out / f"{tag}-{name}-pq16.avif"
    n = site_cmd(orig, p, 16, edge)
    arms["pq-crf16"] = (pq_decode(decode_pq(p)), n)
    p.unlink()
    p = out / f"{tag}-{name}-zlin16.avif"
    n = zlin_cmd(orig, p, 16, w, h)
    arms["zlin-crf16"] = (pq_decode(decode_pq(p)), n)
    p.unlink()
    p = out / f"{tag}-{name}-zlin25.avif"
    n = zlin_cmd(orig, p, 25, w, h)
    arms["zlin-crf25"] = (pq_decode(decode_pq(p)), n)
    p.unlink()
    r1, r2 = png16(out / "r1.png", view(ref)), png16(out / "r2.png", pqview(ref))
    for k, (a, n) in arms.items():
        res[f"{name}/{k}"] = {"bytes": n, "s2_M1": ssim2(r1, png16(out / "a.png", view(a))),
                              "s2_M2": ssim2(r2, png16(out / "a.png", pqview(a)))}
        print(tag, name, k, res[f"{name}/{k}"], flush=True)
for p in ("r1.png", "r2.png", "a.png"):
    (out / p).unlink(missing_ok=True)
(out / f"{tag}-medium-thumb.json").write_text(json.dumps(res, indent=1))
