"""Review of lane avif-exif: decode a pair (old, new) with every reader on this PC and compare.

  python -I decode.py OLD NEW EXPECT [--flip]

EXPECT: `sdr-srgb`, `sdr-p3`, `sdr-rec2020`, `hdr-rec2020` or `hdr-p3`: the colour tags ffprobe must
report for NEW. With --flip, NEW is first copied to a scratch file with one byte flipped in the middle of
its AV1 payload (a failing input for the pixel checks). One JSON line; exit 0 when every check holds.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heif  # noqa: E402

EXPECT = {
    "sdr-srgb": ("bt709", "iec61966-2-1", "bt709"),
    "sdr-p3": ("smpte432", "iec61966-2-1", "bt709"),
    "sdr-rec2020": ("bt2020", "iec61966-2-1", "bt2020nc"),
    "hdr-rec2020": ("bt2020", "smpte2084", "bt2020nc"),
    "hdr-p3": ("smpte432", "smpte2084", "bt709"),
    "hdr-srgb": ("bt709", "smpte2084", "bt709"),
}


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]


def ffmpeg_raw(src, pix, fmt_args=()):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", *fmt_args, "-i", str(src), "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True)
    return p.returncode, p.stdout, p.stderr.decode(errors="replace")[-300:]


def main():
    old_p, new_p, expect = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    flip = "--flip" in sys.argv
    tmp = Path(tempfile.mkdtemp(prefix="review-avif-", dir=r"C:\strehl-scratch\impl\review-avif"))
    new_b = new_p.read_bytes()
    nf = heif.parse(new_b)
    av = next(e for e in nf["items"] if e["type"] == "av01")
    if flip:
        start, length = av["spans"][0]
        b = bytearray(new_b)
        b[start + length // 2] ^= 0x10
        new_p = tmp / "flipped.avif"
        new_p.write_bytes(b)
        new_b = bytes(b)
        nf = heif.parse(new_b)
    r = {"old": str(old_p), "new": str(new_p), "flip": flip}
    import imagecodecs
    from PIL import Image, features
    r["libavif"] = imagecodecs.avif_version()
    a_old = imagecodecs.avif_decode(old_p.read_bytes())
    a_new = imagecodecs.avif_decode(new_b)
    r["libavif_shape"] = [list(a_new.shape), str(a_new.dtype), int(a_new.max())]
    r["libavif_equal"] = a_old.shape == a_new.shape and bool(np.array_equal(a_old, a_new))
    r["libavif_sha"] = [sha(a_old), sha(a_new)]
    r["pillow_avif"] = features.version("avif")
    with Image.open(old_p) as io_, Image.open(new_p) as in_:
        r["pillow_mode_size"] = [in_.mode, list(in_.size)]
        p_old, p_new = np.asarray(io_.convert("RGB")), np.asarray(in_.convert("RGB"))
        e_old, e_new = dict(io_.getexif()), dict(in_.getexif())
    r["pillow_equal"] = bool(np.array_equal(p_old, p_new))
    r["pillow_exif_equal_but_date"] = {k: v for k, v in e_old.items() if k != 306} == \
                                      {k: v for k, v in e_new.items() if k != 306}
    r["pillow_exif_new"] = {str(k): (v if len(str(v)) < 80 else str(v)[:40] + f"...({len(str(v))})")
                            for k, v in e_new.items()}
    # ffmpeg: open both, decode new to YUV, and the bare AV1 payload of OLD as an OBU stream.
    code_o, _, msg_o = ffmpeg_raw(old_p, "yuv444p10le")
    r["ffmpeg_old"] = [code_o, msg_o.strip()[-120:]]
    code_n, yuv_new, msg_n = ffmpeg_raw(new_p, "yuv444p10le")
    r["ffmpeg_new"] = [code_n, msg_n.strip()[-120:]]
    of = heif.parse(old_p.read_bytes())
    obu = tmp / "old-payload.obu"
    obu.write_bytes(next(e for e in of["items"] if e["type"] == "av01")["_data"])
    code_b, yuv_bare, msg_b = ffmpeg_raw(obu, "yuv444p10le", ("-f", "obu"))
    r["ffmpeg_bare_old_payload"] = code_b
    r["ffmpeg_yuv_new_equals_old_payload"] = bool(yuv_new) and yuv_new == yuv_bare
    code_r, rgb_new, _ = ffmpeg_raw(new_p, "rgb48le")
    if code_r == 0 and a_new.dtype == np.uint16:
        f_rgb = np.frombuffer(rgb_new, dtype="<u2").reshape(a_new.shape)
        # libavif gives 10-bit codes in uint16; ffmpeg rgb48 is 16-bit: bring both to 10-bit.
        f10 = (f_rgb.astype(np.int32) * 1023 + 32767) // 65535
        d = np.abs(f10 - a_new.astype(np.int32))
        r["ffmpeg_vs_libavif_rgb"] = {"max": int(d.max()), "share_equal": float((d == 0).mean())}
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                         "stream=width,height,pix_fmt,bits_per_raw_sample,color_range,color_space,"
                         "color_transfer,color_primaries", "-of", "json", str(new_p)],
                        capture_output=True, text=True)
    st = json.loads(pr.stdout or "{}").get("streams", [{}])[0] if pr.returncode == 0 else {}
    r["ffprobe"] = st
    prim, trc, mat = EXPECT[expect]
    r["ffprobe_ok"] = (pr.returncode == 0 and st.get("color_primaries") == prim
                       and st.get("color_transfer") == trc and st.get("color_space") == mat
                       and st.get("pix_fmt") == "yuv444p10le" and st.get("color_range") == "pc"
                       and [st.get("width"), st.get("height")] == [a_new.shape[1], a_new.shape[0]])
    r["ALL"] = bool(r["libavif_equal"] and r["pillow_equal"] and code_n == 0
                    and r["ffmpeg_yuv_new_equals_old_payload"] and r["ffprobe_ok"]
                    and r.get("ffmpeg_vs_libavif_rgb", {}).get("max", 99) <= 1)
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    print(json.dumps(r))
    sys.exit(0 if r["ALL"] else 1)


if __name__ == "__main__":
    main()
