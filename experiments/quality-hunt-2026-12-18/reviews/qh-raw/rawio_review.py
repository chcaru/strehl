"""Frame access for the review of qh-raw.

restore: the codec crate's own `strehl-raw-archive restore` (built in this review's scratch at aafb59bad),
which checks every restored byte against the archive. read_tiff: a direct TIFF walk (IFD0 -> SubIFD with
photometric 32803, uncompressed 14-bit strip, Sony black 0x7310), the same walk as the lane's rawio.py.
check_against_libraw: the full strip against LibRaw's raw_image, copied inside the rawpy context (AGENTS).
Every restored file is deleted after it is read.
"""
import json
import os
import struct
import subprocess

import numpy as np

ARCHIVE = r"C:\strehl-scratch\impl\qh-review-raw\target\release\strehl-raw-archive.exe"
TMP = r"C:\strehl-scratch\impl\qh-review-raw\tmp"
TYPES = {1: ("B", 1), 2: ("s", 1), 3: ("H", 2), 4: ("I", 4), 5: ("II", 8), 7: ("B", 1),
         8: ("h", 2), 9: ("i", 4), 10: ("ii", 8), 13: ("I", 4)}


def restore(straw):
    os.makedirs(TMP, exist_ok=True)
    name = os.path.basename(straw)[: -len(".straw")]
    out = os.path.join(TMP, name)
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([ARCHIVE, "restore", straw, "--output-dir", TMP], capture_output=True, text=True)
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
    return tags


def read_tiff(path):
    buf = open(path, "rb").read()
    assert buf[:4] == b"II*\x00"
    ifd0 = _ifd(buf, struct.unpack_from("<I", buf, 4)[0])
    best = None
    for sub in ifd0.get(0x14A, ()):
        t = _ifd(buf, sub)
        if t.get(0x106, (0,))[0] == 32803:
            best = t
    assert best is not None
    w, h = best[0x100][0], best[0x101][0]
    assert best[0x103][0] == 1 and best[0x102][0] == 14
    off, cnt = best[0x111][0], best[0x117][0]
    assert cnt == w * h * 2
    a = np.frombuffer(buf, dtype="<u2", count=w * h, offset=off).reshape(h, w).copy()
    info = dict(black=list(best.get(0x7310, ())), white=list(best.get(0x7312, ())),
                crop_origin=list(best.get(0xC61F, ())), crop_size=list(best.get(0xC620, ())))
    return a, info


def read_straw(straw, keep=False):
    p = restore(straw)
    try:
        return read_tiff(p)
    finally:
        if not keep:
            os.remove(p)


def check_against_libraw(straw):
    import rawpy
    p = restore(straw)
    try:
        a, _ = read_tiff(p)
        with rawpy.imread(p) as r:
            full = r.raw_image.copy()
        return a.shape == full.shape and bool(np.array_equal(a, full))
    finally:
        os.remove(p)


def active(a, info):
    x0, y0 = info["crop_origin"][:2]
    cw, ch = info["crop_size"][:2]
    return a[y0:y0 + ch, x0:x0 + cw], (x0, y0)


def frame_index(run):
    """frame file name (without .straw) -> plane, tier, member, group, shutter, iso, ordinal."""
    out = {}
    for line in open(os.path.join(run, "events.jsonl")):
        e = json.loads(line)
        if e["event"] not in ("capture_buffered", "capture_complete"):
            continue
        d = e["data"]
        ex = d.get("exposure") or {}
        sh = ex.get("shutter")
        for f in d.get("response", {}).get("files", []):
            out[f["name"]] = dict(plane=f.get("plane"), tier=f.get("tier", d.get("tier")) or "base",
                                  member=f.get("member_index"), group=f.get("group_id"),
                                  shutter_s=((sh >> 16) / (sh & 0xFFFF)) if sh else None,
                                  iso=ex.get("iso"), ordinal=d.get("ordinal"))
    return out
