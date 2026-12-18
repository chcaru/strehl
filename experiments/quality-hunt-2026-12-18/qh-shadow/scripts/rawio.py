"""Frame access (lane qh-raw's rawio.py, copied by lane qh-shadow with its own tool and scratch paths).

Two independent decoders of one Sony uncompressed ARW:
- read_tiff: a direct TIFF walk (IFD0 -> SubIFD), the strip read as little-endian u16, Sony's
  BlackLevel (0x7310) and WhiteLevel (0x7312) tags. No library.
- read_rawpy: LibRaw through rawpy; raw_image_visible copied inside the context (AGENTS).

restore(straw, dir) gives the exact original ARW through the codec crate's own tool (checked against
the archive's SHA-256 on every restore). Captures are read-only; outputs go to the lane's scratch.
"""
import json
import os
import struct
import subprocess

import numpy as np

ARCHIVE = r"C:\strehl-scratch\impl\qh-shadow\target\release\strehl-raw-archive.exe"
TMP = r"C:\strehl-scratch\impl\qh-shadow\tmp"

TYPES = {1: ("B", 1), 2: ("s", 1), 3: ("H", 2), 4: ("I", 4), 5: ("II", 8), 7: ("B", 1),
         8: ("h", 2), 9: ("i", 4), 10: ("ii", 8), 13: ("I", 4)}


def restore(straw, outdir=None):
    outdir = outdir or TMP
    os.makedirs(outdir, exist_ok=True)
    name = os.path.basename(straw)[: -len(".straw")]
    out = os.path.join(outdir, name)
    if not os.path.exists(out):
        r = subprocess.run([ARCHIVE, "restore", straw, "--output-dir", outdir], capture_output=True,
                           text=True)
        if r.returncode != 0:
            raise RuntimeError(f"restore failed {r.returncode}: {r.stderr}")
    return out


def _ifd(buf, off):
    n = struct.unpack_from("<H", buf, off)[0]
    tags = {}
    for i in range(n):
        tag, typ, cnt, val = struct.unpack_from("<HHII", buf, off + 2 + 12 * i)
        fmt, size = TYPES.get(typ, ("B", 1))
        total = size * cnt
        pos = off + 2 + 12 * i + 8 if total <= 4 else val
        if typ in (5, 10):
            vals = struct.unpack_from("<" + fmt[0] * (2 * cnt), buf, pos)
        elif typ in (1, 2, 7):
            vals = bytes(buf[pos:pos + cnt])
        else:
            vals = struct.unpack_from("<" + fmt * cnt, buf, pos)
        tags[tag] = vals
    nxt = struct.unpack_from("<I", buf, off + 2 + 12 * n)[0]
    return tags, nxt


def read_tiff(path):
    """Full sensor strip as u16, plus levels. Asserts an uncompressed 14-bit strip."""
    buf = open(path, "rb").read()
    assert buf[:4] == b"II*\x00", "not little-endian TIFF"
    ifd0, _ = _ifd(buf, struct.unpack_from("<I", buf, 4)[0])
    best = None
    for sub in ifd0.get(0x14A, ()):
        t, _ = _ifd(buf, sub)
        if t.get(0x106, (0,))[0] == 32803:
            best = t
    assert best is not None, "no CFA SubIFD"
    w, h = best[0x100][0], best[0x101][0]
    bits = best[0x102][0]
    comp = best[0x103][0]
    assert comp == 1, f"compression {comp}, not uncompressed"
    off, cnt = best[0x111][0], best[0x117][0]
    assert cnt == w * h * 2, (cnt, w, h)
    a = np.frombuffer(buf, dtype="<u2", count=w * h, offset=off).reshape(h, w).copy()
    info = dict(width=w, height=h, bits=bits, compression=comp,
                black=list(best.get(0x7310, ())), white=list(best.get(0x7312, ())),
                cfa_dim=list(best.get(0x828D, ())), cfa=list(best.get(0x828E, b"")),
                crop_origin=list(best.get(0xC61F, ())), crop_size=list(best.get(0xC620, ())),
                model=ifd0.get(0x110, b"").rstrip(b"\x00").decode(errors="replace"))
    return a, info


def read_rawpy(path):
    import rawpy
    with rawpy.imread(path) as r:
        vis = r.raw_image_visible.copy()
        full = r.raw_image.copy()
        info = dict(black=list(r.black_level_per_channel), white=int(r.white_level),
                    cam_white=list(r.camera_white_level_per_channel or []),
                    pattern=r.raw_pattern.tolist(), colors=r.color_desc.decode(),
                    sizes=r.sizes._asdict())
    return vis, full, info


def frame_index(run):
    """frame name -> dict(plane, tier, member, group, shutter_s, iso, focus, t_ms)."""
    out = {}
    for line in open(os.path.join(run, "events.jsonl")):
        e = json.loads(line)
        if e["event"] not in ("capture_buffered", "capture_complete"):
            continue
        d = e["data"]
        ex = d.get("exposure") or {}
        sh = ex.get("shutter")
        r = d.get("response", {})
        cam = {f.get("member_index"): f for f in r.get("camera_reply", {}).get("files", [])}
        for f in r.get("files", []):
            c = cam.get(f.get("member_index"), {})
            out[f["name"]] = dict(plane=f.get("plane"), tier=f.get("tier", d.get("tier")) or "base",
                                  member=f.get("member_index"), group=f.get("group_id"),
                                  shutter_s=((sh >> 16) / (sh & 0xFFFF)) if sh else None,
                                  iso=ex.get("iso"), focus=c.get("focus", d.get("target")),
                                  cam_s=c.get("seconds"), t_ms=e["unix_ms"],
                                  ordinal=d.get("ordinal"))
    return out


def active(a, info):
    """Active area of a read_tiff array (crop tags when present, else the full strip)."""
    if info.get("crop_origin") and info.get("crop_size"):
        x0, y0 = info["crop_origin"][:2]
        cw, ch = info["crop_size"][:2]
        return a[y0:y0 + ch, x0:x0 + cw], (x0, y0)
    return a, (0, 0)
