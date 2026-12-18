"""Review of qh-export-02 on a published photograph (the white scarab). Research only.

    python sdr_pair.py <published sdr-large.avif> <c19 HDR export> <c19 SDR export> <published original> <out>

Arms at the large size (3200 px):
  published   the site's SDR large as published (reproduced byte for byte): Hable of the November export
  main-c19    the site's main chain run on candidate 19's HDR export of the same edits
  branch-c19  the unmerged branch's chain (the lane's re-implementation, site_chain.branch_sizes) on
              candidate 19's SDR export, Pillow AVIF quality 84, 4:4:4, speed 4
Reference: candidate 19's SDR export (10-bit, libavif), reduced in linear light (Lanczos 3) to each arm's
own size (main 3200 x 2134, branch 3200 x 2133):
the desktop's SDR picture at the site's size. Also: candidate 19's HDR export against the published
original (development drift since November), and light by band as the lane measured it.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import imagecodecs
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "qh-export"))
from rv import decode_pq, png16, pq_decode, resize, srgb_decode, srgb_encode, ssim2, view  # noqa: E402
from repro_site import sdr_frame  # noqa: E402
import site_chain  # noqa: E402


def dec_sdr(p: Path) -> np.ndarray:
    a = imagecodecs.avif_decode(Path(p).read_bytes())
    return a.astype(np.float32) / (1023.0 if a.dtype == np.uint16 else 255.0)


def enc84(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="AVIF", quality=84, subsampling="4:4:4", speed=4)
    return buf.getvalue()


def main():
    pub, hdr, sdr, orig, out = (Path(a) for a in sys.argv[1:6])
    out.mkdir(parents=True, exist_ok=True)
    published = dec_sdr(pub)
    h, w = published.shape[:2]
    sdr_lin = srgb_decode(dec_sdr(sdr)).astype(np.float32)
    refs = {}

    def ref_at(hh, ww):
        if (hh, ww) not in refs:
            refs[(hh, ww)] = np.clip(srgb_encode(np.maximum(resize(sdr_lin, (ww, hh), "lanczos3"), 0)), 0, 1)
        return refs[(hh, ww)]
    main_c19 = enc84(sdr_frame(hdr, 3200))
    (out / "main-c19-large.avif").write_bytes(main_c19)
    br = site_chain.branch_sizes(sdr)["large"]
    branch = enc84(br)
    (out / "branch-c19-large.avif").write_bytes(branch)
    arms = {"published": (published, pub.stat().st_size),
            "main-c19": (dec_sdr(out / "main-c19-large.avif"), len(main_c19)),
            "branch-c19": (dec_sdr(out / "branch-c19-large.avif"), len(branch))}
    bands = [(0.0005, 0.005), (0.005, 0.02), (0.02, 0.08), (0.08, 0.3), (0.3, 1.01)]
    res = {}
    for k, (a, size) in arms.items():
        ref = ref_at(*a.shape[:2])
        rp = png16(out / "ref.png", ref)
        rl = srgb_decode(ref) @ np.array([0.2126, 0.7152, 0.0722])
        np.save(out / f"ws-sdr-ref-{a.shape[0]}.npy", ref)
        al = srgb_decode(a) @ np.array([0.2126, 0.7152, 0.0722])
        row = {"bytes": size, "ssim2": ssim2(rp, png16(out / "a.png", a)),
               "light": round(float(al.mean() / rl.mean()), 4)}
        for lo, hi in bands:
            m = (rl >= lo) & (rl < hi)
            row[f"band {lo}-{hi}"] = round(float(al[m].mean() / rl[m].mean()), 3) if m.any() else None
        res[k] = row
        print(k, json.dumps(row), flush=True)
        np.save(out / f"ws-sdr-{k}.npy", a)
    # Development drift: c19 HDR export against the published original, both reduced to 3200 linearly.
    a = pq_decode(decode_pq(hdr)).astype(np.float32)
    b = pq_decode(decode_pq(orig)).astype(np.float32)
    if a.shape == b.shape:
        ra = np.maximum(resize(a, (w, h), "lanczos3"), 0)
        rb = np.maximum(resize(b, (w, h), "lanczos3"), 0)
        res["drift_c19_vs_published_hdr"] = {
            "ssim2_view203": ssim2(png16(out / "r1.png", view(rb)), png16(out / "a.png", view(ra))),
            "light_ratio": round(float(ra.mean() / rb.mean()), 4)}
    else:
        res["drift_c19_vs_published_hdr"] = {"shape": [list(a.shape), list(b.shape)]}
    print(json.dumps(res.get("drift_c19_vs_published_hdr")))
    for p in ("ref.png", "a.png", "r1.png"):
        (out / p).unlink(missing_ok=True)
    (out / "ws-sdr-pair.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
