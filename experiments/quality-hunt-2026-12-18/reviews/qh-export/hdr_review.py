"""Review of qh-export-01: the site's HDR sizes, on the published files themselves.

    python hdr_review.py <tag> <published original.avif> <site hdr-large.avif (reproduced)> <out-dir>

The site's large HDR file was reproduced byte for byte (sha256 prefix equal to the site's manifest) by
repro_site.py. The truth is the published original (the file the site's step reads), decoded with
libavif, resized to the site file's size in linear light. Arms (all decoded with libavif):

  site          the published file (PQ-Y'CbCr Lanczos by swscale, libaom crf 25, cpu-used 8)
  pq-raw        the site's own scale filter, no encode (ffmpeg raw output): the resize's share
  pq-crfN       the site's exact command with crf N (cpu-used 8): the site's path at other rates
  lin-raw       linear-light Lanczos 3 (clamped at 0), no encode (equal to the reference)
  lin-crfN-cM   linear Lanczos 3, my own Y'CbCr, libaom crf N cpu-used M (site tags)
  zlin-crfN     the fix as an ffmpeg command the site could run: zscale to linear light, zscale Lanczos,
                back to PQ, libaom crf N cpu-used 8

Scores against two references (linear Lanczos 3, linear Mitchell) under three mappings: M1 view203
(the lane's), M2 PQ codes as display codes, and SSIM on PQ luma. Then display-size scores: the truth and
each file reduced to the width a viewer's screen shows, by an ideal linear resize and by a code-space
resize (a browser's), and scored under M1.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rv import (  # noqa: E402
    butter, decode_pq, encode_pq, ffmpeg_raw_yuv, png16, pq_decode, pq_encode, pqview, resize, ssim2,
    ssim_pq_luma, view, yuv10_to_rgb,
)

SCALE = ("scale=w='if(gte(iw,ih),min({e},iw),-2)':h='if(gte(iw,ih),-2,min({e},ih))':flags=lanczos")


def site_cmd(src, out, crf, edge=3200):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", str(src),
                    "-vf", SCALE.format(e=edge), "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1",
                    "-cpu-used", "8", "-crf", str(crf), "-b:v", "0", "-threads", "2", "-row-mt", "1",
                    "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020", "-color_trc", "smpte2084",
                    "-colorspace", "bt2020nc", "-color_range", "pc", str(out)], check=True)
    return out.stat().st_size


def zlin_cmd(src, out, crf, w, h):
    vf = ("zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:rin=full:t=linear:npl=10000:p=bt2020,"
          f"format=gbrpf32le,zscale=w={w}:h={h}:filter=lanczos,"
          "zscale=t=smpte2084:npl=10000:m=bt2020nc:p=bt2020:r=full,format=yuv444p10le")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", str(src),
                    "-vf", vf, "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1",
                    "-cpu-used", "8", "-crf", str(crf), "-b:v", "0", "-threads", "2", "-row-mt", "1",
                    "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020", "-color_trc", "smpte2084",
                    "-colorspace", "bt2020nc", "-color_range", "pc", str(out)], check=True)
    return out.stat().st_size


def code_space_resize(nits, size):
    """A browser's reduction: on the PQ code values (Mitchell), not on light."""
    return pq_decode(np.clip(resize(pq_encode(nits).astype(np.float32), size, "mitchell"), 0, 1))


def main():
    tag, orig, sitefile, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    site = decode_pq(sitefile)
    h, w = site.shape[:2]
    full = pq_decode(decode_pq(orig)).astype(np.float32)
    ref_l3 = np.maximum(resize(full, (w, h), "lanczos3"), 0)
    ref_m = np.maximum(resize(full, (w, h), "mitchell"), 0)
    disp = {}
    for dw in (1728, 1170):
        dh = round(h * dw / w)
        disp[dw] = (dh, np.maximum(resize(full, (dw, dh), "lanczos3"), 0))
    H0, W0 = full.shape[:2]
    del full
    arms = {"site": (pq_decode(site), sitefile.stat().st_size)}
    raw = ffmpeg_raw_yuv(orig, SCALE.format(e=w), w, h)
    arms["pq-raw"] = (pq_decode(yuv10_to_rgb(raw)), None)
    for crf in (20, 16, 12):
        p = out / f"{tag}-pq-crf{crf}.avif"
        size = site_cmd(orig, p, crf)
        arms[f"pq-crf{crf}"] = (pq_decode(decode_pq(p)), size)
        p.unlink()
    arms["lin-raw"] = (ref_l3, None)
    ref_pq = pq_encode(ref_l3).astype(np.float32)
    for crf, cpu in ((25, 8), (20, 8), (16, 8), (12, 8), (16, 4), (12, 4)):
        p = out / f"{tag}-lin-crf{crf}-c{cpu}.avif"
        size = encode_pq(ref_pq, p, crf, cpu)
        arms[f"lin-crf{crf}-c{cpu}"] = (pq_decode(decode_pq(p)), size)
        p.unlink()
    for crf in (25, 16):
        p = out / f"{tag}-zlin-crf{crf}.avif"
        size = zlin_cmd(orig, p, crf, w, h)
        arms[f"zlin-crf{crf}"] = (pq_decode(decode_pq(p)), size)
        p.unlink()
    print(f"{tag}: arms built in {time.time() - t0:.0f} s", flush=True)

    refs = {"L3": ref_l3, "M": ref_m}
    rpng = {}
    for rn, r in refs.items():
        rpng[(rn, "M1")] = png16(out / f"{tag}-ref{rn}-M1.png", view(r))
        rpng[(rn, "M2")] = png16(out / f"{tag}-ref{rn}-M2.png", pqview(r))
    dref = {}
    for dw, (dh, d) in disp.items():
        dref[dw] = png16(out / f"{tag}-disp{dw}-ref-M1.png", view(d))
    subject = ref_l3.max(axis=2) > 1.0
    top = ref_l3.max(axis=2) > np.percentile(ref_l3.max(axis=2), 99)
    black = ref_l3.max(axis=2) < 0.05
    table = {"size": [w, h], "orig": [W0, H0], "subject_frac": round(float(subject.mean()), 4),
             "black_frac": round(float(black.mean()), 4), "arms": {}}
    heavy = {"site", "pq-raw", "pq-crf16", "lin-crf25-c8", "lin-crf16-c8", "lin-crf12-c4", "zlin-crf16"}
    for arm, (img, size) in arms.items():
        row = {"bytes": size}
        for (rn, mp), rp in rpng.items():
            if rn == "M" and arm not in heavy:
                continue
            dp = png16(out / f"{tag}-{arm}-{mp}.png", view(img) if mp == "M1" else pqview(img))
            row[f"s2_{mp}_vs{rn}"] = ssim2(rp, dp)
            if mp == "M1" and rn == "L3" and arm in heavy:
                b = butter(rp, dp)
                row["butter_M1_vsL3"] = b
            dp.unlink()
        row["ssimPQ_vsL3"] = ssim_pq_luma(ref_l3, img)
        row["subject_light"] = round(float(img.max(axis=2)[subject].mean() / ref_l3.max(axis=2)[subject].mean()), 4)
        row["top1_light"] = round(float(img.max(axis=2)[top].mean() / ref_l3.max(axis=2)[top].mean()), 4)
        codes = np.round(pq_encode(img[black]) * 1023)
        row["black_code0_frac"] = round(float((codes.max(axis=1) == 0).mean()), 4)
        row["black_code_max"] = int(codes.max())
        if arm in heavy:
            for dw, (dh, _) in disp.items():
                lin = view(np.maximum(resize(img, (dw, dh), "lanczos3"), 0))
                cs = view(code_space_resize(img, (dw, dh)))
                row[f"disp{dw}_linear"] = ssim2(dref[dw], png16(out / "tmp.png", lin))
                row[f"disp{dw}_codespace"] = ssim2(dref[dw], png16(out / "tmp.png", cs))
        table["arms"][arm] = row
        print(tag, arm, json.dumps(row), flush=True)
    for p in out.glob(f"{tag}-*.png"):
        p.unlink()
    (out / "tmp.png").unlink(missing_ok=True)
    np.save(out / f"{tag}-ref-l3.npy", ref_l3.astype(np.float32))
    for arm in ("site", "pq-raw", "lin-crf16-c8", "lin-crf12-c4", "zlin-crf16", "pq-crf16"):
        np.save(out / f"{tag}-{arm}.npy", arms[arm][0].astype(np.float32))
    (out / f"{tag}-hdr-review.json").write_text(json.dumps(table, indent=1))
    print(f"{tag}: done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
