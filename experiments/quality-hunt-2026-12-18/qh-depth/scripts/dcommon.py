"""Shared helpers for lane qh-depth (quality hunt 2026-12-18).

Frame access follows lane qh-raw's rawio.py (a direct TIFF walk of the restored ARW, Sony's black
level tag); the archive is restored with the codec crate's own tool, built by lane qh-raw and run in
place. Captures are read only; restored ARWs go to this lane's scratch and are deleted after reading.

Geometry: the engine's warp sidecar (`strehl-cli align --out`), placements reference -> frame on
plane px (one plane px = one 2x2 Bayer quad), about the plane centre (w/2, h/2), as
`strehl_core::warpmap::gather_checked` applies them.
"""
import json
import os
import struct
import subprocess

import numpy as np

ARCHIVE = r"C:\strehl-scratch\impl\qh-depth\target\release\strehl-raw-archive.exe"
SCRATCH = r"C:\strehl-scratch\impl\qh-depth"
TMP = os.path.join(SCRATCH, "tmp")
N11 = r"C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392"
ATLAS = r"C:\strehl-scratch\impl\qh-atlas\r"

TYPES = {1: ("B", 1), 2: ("s", 1), 3: ("H", 2), 4: ("I", 4), 5: ("II", 8), 7: ("B", 1),
         8: ("h", 2), 9: ("i", 4), 10: ("ii", 8), 13: ("I", 4)}


def restore(straw, outdir=TMP):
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


def read_cfa(path):
    """Active-area CFA (float32, black subtracted per channel) and the 2x2 pattern."""
    buf = open(path, "rb").read()
    assert buf[:4] == b"II*\x00"
    ifd0, _ = _ifd(buf, struct.unpack_from("<I", buf, 4)[0])
    best = None
    for sub in ifd0.get(0x14A, ()):
        t, _ = _ifd(buf, sub)
        if t.get(0x106, (0,))[0] == 32803:
            best = t
    assert best is not None
    w, h = best[0x100][0], best[0x101][0]
    assert best[0x103][0] == 1
    off = best[0x111][0]
    a = np.frombuffer(buf, dtype="<u2", count=w * h, offset=off).reshape(h, w)
    x0, y0 = (best.get(0xC61F) or (0, 0))[:2]
    cw, ch = (best.get(0xC620) or (w, h))[:2]
    a = a[y0:y0 + ch, x0:x0 + cw].astype(np.float32)
    black = list(best.get(0x7310, (512, 512, 512, 512)))
    pat = list(best.get(0x828E, b"\x00\x01\x01\x02"))
    for i in range(4):
        a[i // 2::2, i % 2::2] -= black[i]
    return a, pat


def quad_rgb(cfa, pat):
    """One plane px per 2x2 quad: (R, mean G, B), float32 (h/2, w/2, 3)."""
    h, w = cfa.shape
    out = np.zeros((h // 2, w // 2, 3), np.float32)
    gs = []
    for i in range(4):
        s = cfa[i // 2::2, i % 2::2][: h // 2, : w // 2]
        if pat[i] == 1:
            gs.append(s)
        else:
            out[..., pat[i]] = s
    out[..., 1] = 0.5 * (gs[0] + gs[1])
    return out


def _f64(hexbits):
    return struct.unpack(">d", bytes.fromhex(hexbits))[0]


def read_warpmap(path):
    """{index: (a complex, b complex)} for placed frames, and (w, h)."""
    out, size = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if not line:
            continue
        p = line.split()
        if p[0] == "plane":
            size = tuple(int(v) for v in p[1].split("x"))
        elif p[0].isdigit() and len(p) >= 6 and p[1] == "placed":
            a = complex(_f64(p[2]), _f64(p[3]))
            b = complex(_f64(p[4]), _f64(p[5]))
            out[int(p[0])] = (a, b)
    return out, size


def pull_maps(a, b, w, h, x0=0, y0=0, cw=None, ch=None):
    """Source coordinates (map_x, map_y) for destination plane px in a window."""
    cw = cw or w
    ch = ch or h
    cx, cy = w * 0.5, h * 0.5
    xs = np.arange(x0, x0 + cw, dtype=np.float64) - cx
    ys = np.arange(y0, y0 + ch, dtype=np.float64) - cy
    X, Y = np.meshgrid(xs, ys)
    Z = a * (X + 1j * Y) + b
    return (Z.real + cx).astype(np.float32), (Z.imag + cy).astype(np.float32)


def depth_map(tag_dir):
    """(focus page, contrast page, sidecar) of a render's result.depth.tif."""
    import tifffile
    with tifffile.TiffFile(os.path.join(tag_dir, "result.depth.tif")) as t:
        d = t.pages[0].asarray()
        c = t.pages[1].asarray()
    meta = json.load(open(os.path.join(tag_dir, "result.depth.json")))
    return d, c, meta


def focus_positions(capture):
    return json.load(open(os.path.join(capture, "manifest.json")))["focus_positions"]


def page_to_stream_affine(tag_dir, con):
    """Affine map from the render's master/page geometry (plane px) to the aligned reference frame's
    (where volume.py and streamdepth.py work), by an ECC fit of the page's log contrast to the
    stream map's. MEASURED on four renders: a scale of 0.987 to 0.992 about the centre (the master is
    about 1 % larger than the alignment reference frame)."""
    import cv2
    H, W = con.shape
    d, c, _ = depth_map(tag_dir)
    pc = cv2.resize(np.log1p(c).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    fc = cv2.GaussianBlur(np.log1p(np.minimum(con, 50)).astype(np.float32), (0, 0), 6)
    fs = 8
    A = cv2.resize(cv2.GaussianBlur(pc, (0, 0), 4), (W // fs, H // fs), interpolation=cv2.INTER_AREA)
    B = cv2.resize(fc, (W // fs, H // fs), interpolation=cv2.INTER_AREA)
    w = np.eye(2, 3, dtype=np.float32)
    cc, w = cv2.findTransformECC(A, B, w, cv2.MOTION_AFFINE,
                                 (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7), None, 5)
    w[:, 2] *= fs
    return w, cc


def to_master(a, w, nearest=True):
    """A plane-px map on the reference frame's grid, resampled onto the master's grid."""
    import cv2
    H, W = a.shape
    return cv2.warpAffine(a.astype(np.float32), w, (W, H),
                          flags=(cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP,
                          borderValue=0)
