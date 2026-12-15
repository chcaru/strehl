"""Lane avif-exif: decode two AVIFs and compare, by libavif and by ffmpeg 8.1.1 (as a program). Reads only.

  python -I decode.py OLD NEW

Prints one JSON line:
  - libavif (imagecodecs) decodes OLD and NEW: every sample equal?
  - Pillow (its own libavif) decodes OLD and NEW: every sample equal? Its Exif bytes equal?
  - ffmpeg opens NEW? (exit code; its message if not) and OLD (expected to fail on a two-extent file);
  - ffmpeg's decode of NEW to 16-bit RGB against libavif's 10-bit RGB scaled to 16 bits: largest
    difference in 10-bit codes, and share of samples equal;
  - ffmpeg's YUV planes of NEW against ffmpeg's YUV planes of the same AV1 payload read as a raw OBU
    stream (the container taken away): identical?
For a gain-map file, libavif and ffmpeg decode the primary (SDR base) image.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avifcheck  # noqa: E402  (the lane's own reader, beside this file)

FFMPEG = "ffmpeg"


def ff(path, pix_fmt, extra_in=(), vf=None):
    cmd = [FFMPEG, "-hide_banner", "-v", "error", *extra_in, "-i", path, "-frames:v", "1"]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-f", "rawvideo", "-pix_fmt", pix_fmt, "-"]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")[-300:]


def main(old, new):
    res = {"old": old, "new": new}
    ob, nb = open(old, "rb").read(), open(new, "rb").read()
    a, b = imagecodecs.avif_decode(ob), imagecodecs.avif_decode(nb)
    res["libavif shape dtype"] = [list(b.shape), str(b.dtype)]
    res["libavif equal"] = bool(a.shape == b.shape and np.array_equal(a, b))
    res["libavif sha256"] = hashlib.sha256(b.tobytes()).hexdigest()[:16]
    with Image.open(old) as pa, Image.open(new) as pb:
        res["pillow equal"] = bool(np.array_equal(np.asarray(pa), np.asarray(pb)))
        res["pillow exif equal"] = pa.info.get("exif") == pb.info.get("exif")
        res["pillow exif fields new"] = {str(k): v for k, v in pb.getexif().items()}
    code_o, _, msg_o = ff(old, "rgb48le")
    res["ffmpeg old exit"] = code_o
    res["ffmpeg old message"] = msg_o.strip().splitlines()[-1] if msg_o.strip() else ""
    h, w = b.shape[:2]
    code, raw, msg = ff(new, "rgb48le", vf="scale=in_range=full:out_range=full:flags=accurate_rnd+full_chroma_int")
    res["ffmpeg new exit"] = code
    if code == 0:
        f = np.frombuffer(raw, dtype="<u2").reshape(h, w, 3).astype(np.int64)
        lib = b[..., :3].astype(np.int64)
        f10 = np.rint(f / 64.0)  # 16-bit (left-justified 10-bit) to 10-bit codes
        d = np.abs(f10 - lib)
        res["ffmpeg vs libavif max diff (10-bit codes)"] = int(d.max())
        res["ffmpeg vs libavif equal share"] = float((d == 0).mean())
        # YUV: the file against the bare payload.
        p = avifcheck.parse(nb)
        av = min(i for i, k in p["kinds"].items() if k == "av01")
        with tempfile.TemporaryDirectory() as t:
            obu = os.path.join(t, "payload.obu")
            open(obu, "wb").write(p["items"][av])
            c1, y1, _ = ff(new, "yuv444p10le")
            c2, y2, m2 = ff(obu, "yuv444p10le", extra_in=("-f", "obu"))
        res["ffmpeg yuv file == bare payload"] = bool(c1 == 0 and c2 == 0 and y1 == y2)
        if c2 != 0:
            res["ffmpeg obu message"] = m2
    else:
        res["ffmpeg new message"] = msg
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
