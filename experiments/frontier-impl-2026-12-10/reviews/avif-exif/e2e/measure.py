"""End-to-end check: what the site build made from one Strehl HDR + SDR pair.

  python -I measure.py STAGING_PHOTO_DIR HDR_SIZES_DIR HDR_EXPORT SDR_EXPORT

For each SDR size (thumb, medium, large): its container (Exif item or not, colour tags, ICC), and its
light against the reviewer's own reduction of the SDR export: the export decoded by libavif (10-bit),
taken to linear light with the sRGB curve, area-averaged (Pillow BOX on float planes) to the size, and
compared by mean linear luminance (Rec.709 weights) with the size decoded by Pillow and taken to linear
the same way. The ground: mean sRGB codes of the four corner patches (5 % of each side). For each HDR
size: ffprobe's tags. The download: byte comparison with the HDR export. One JSON object.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import heif  # noqa: E402


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(lin):
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def corners(codes):
    h, w = codes.shape[:2]
    ph, pw = max(1, h // 20), max(1, w // 20)
    patches = [codes[:ph, :pw], codes[:ph, -pw:], codes[-ph:, :pw], codes[-ph:, -pw:]]
    return [round(float(p.mean()), 2) for p in patches]


def main():
    photo, hdr_dir, hdr_export, sdr_export = (Path(a) for a in sys.argv[1:5])
    out = {}
    sdr = imagecodecs.avif_decode(sdr_export.read_bytes())
    scale = 1023.0 if sdr.dtype == np.uint16 else 255.0
    sdr_lin = to_linear(sdr.astype(np.float64) / scale).astype(np.float32)
    out["sdr_export"] = {"shape": list(sdr.shape), "dtype": str(sdr.dtype),
                         "corner_codes_8bit": corners(sdr.astype(np.float64) / scale * 255)}
    for size in ("thumb", "medium", "large"):
        f = next(photo.glob(f"{size}.*.avif"))
        b = f.read_bytes()
        p = heif.parse(b)
        types = [e["type"] for e in p["items"]]
        props = [x for x in p["ipco"] if x["type"] in ("colr",)]
        with Image.open(f) as im:
            mode, (w, h) = im.mode, im.size
            exif = dict(im.getexif())
            icc = im.info.get("icc_profile")
            codes = np.asarray(im.convert("RGB")).astype(np.float64)
        ref = np.stack([np.asarray(Image.fromarray(sdr_lin[..., c], mode="F").resize((w, h), Image.BOX))
                        for c in range(3)], axis=-1)
        der = to_linear(codes / 255.0)
        out[size] = {"file": f.name, "size": [w, h], "mode": mode, "items": types,
                     "exif_item": "Exif" in types, "pillow_exif": exif, "colr": props,
                     "icc_profile_bytes": len(icc) if icc else 0,
                     "light_ratio": round(float(lum(der).mean() / lum(ref).mean()), 4),
                     "light_ratio_rgb": [round(float(der[..., c].mean() / ref[..., c].mean()), 4)
                                         for c in range(3)],
                     "corner_codes": corners(codes)}
    for f in sorted(hdr_dir.glob("hdr-*.avif")):
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                             "stream=width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries",
                             "-of", "json", str(f)], capture_output=True, text=True)
        out[f.name] = {"exit": pr.returncode, **(json.loads(pr.stdout or "{}").get("streams", [{}])[0])}
    orig = next(photo.glob("original.*"))
    out["download"] = {"file": orig.name, "byte_copy_of_hdr_export": orig.read_bytes() == hdr_export.read_bytes(),
                       "sha256": hashlib.sha256(orig.read_bytes()).hexdigest()[:16]}
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
