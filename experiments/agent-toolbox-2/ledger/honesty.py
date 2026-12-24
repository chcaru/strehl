"""The honesty channel and the underlay: size, and whether readers still open
the file. Reads the output of `develop-probe class`.
  python honesty.py <class folder> <width> <height> <a real HDR export.avif>
Writes only into the class folder."""
import hashlib
import io
import os
import struct
import subprocess
import sys
import time
import uuid
import zlib

import numpy as np
import tifffile
from PIL import Image

d, w, h, avif = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
c = np.fromfile(f"{d}/class.raw", np.uint8).reshape(h, w)
print("classes, share of the picture %:", {k: round(100 * float((c == k).mean()), 3) for k in (0, 1, 2)})


def png(a):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG", optimize=False)
    return b.getvalue()


# 1. The class map, whole size, exact.
t = time.time()
packed = zlib.compress(np.packbits(np.stack([(c >> 1) & 1, c & 1], -1).reshape(-1)).tobytes(), 6)
print(f"class map 2 bits, deflate: {len(packed) / 1e3:.1f} kB, {time.time() - t:.2f} s")
b = io.BytesIO()
t = time.time()
Image.fromarray(c * 100).save(b, "AVIF", quality=100, subsampling="4:0:0", speed=6)
back = np.array(Image.open(io.BytesIO(b.getvalue())).convert("L"))
print(f"class map as an AV1 picture: {len(b.getvalue()) / 1e3:.1f} kB, {time.time() - t:.2f} s, equal {bool((back == c * 100).all())}")

# 2. The Web size: a share per pixel instead of a class. The share of light
# that came from healed pixels goes through the export's own resize, as the
# picture does, so the number is exact and not a guess about an edge.
healed = (c == 1).astype(np.float32)
web = Image.fromarray(healed, "F").resize((2546, round(2546 * h / w)), Image.BOX)
share = np.array(web)
s8 = np.clip(np.ceil(share * 255), 0, 255).astype(np.uint8)
print(f"Web size share map: {len(png(s8)) / 1e3:.1f} kB; pixels with a share between 0 and 1: {int(((s8 > 0) & (s8 < 255)).sum())}, wholly healed {int((s8 == 255).sum())}")

# 3. The underlay: the captured picture under the healed pixels, kept exact.
cap = np.fromfile(f"{d}/captured16.raw", "<u2").reshape(h, w, 3)
fin = np.fromfile(f"{d}/finished16.raw", "<u2").reshape(h, w, 3)
ys, xs = np.nonzero(c == 1)
n = len(ys)
exact = np.array_equal(np.where((c == 1)[..., None], cap, fin), np.where((c == 2)[..., None], fin, cap))
under = cap[ys, xs]
delta = np.diff(under.astype(np.int32), axis=0, prepend=0).astype("<i2")
bytes_ = np.concatenate([(delta & 255).astype(np.uint8).T.reshape(-1), ((delta >> 8) & 255).astype(np.uint8).T.reshape(-1)])
z = zlib.compress(bytes_.tobytes(), 9)
print(f"underlay: {n} healed px ({100 * n / (w * h):.3f} %), 16 bit exact {len(z) / 1e3:.0f} kB ({8 * len(z) / n:.1f} bits a px)")
changed = int((cap != fin).any(-1).sum())
outside = int(((cap != fin).any(-1) & (c != 1)).sum())
print(f"  finished and captured differ at {changed} px, {outside} of them outside the marked pixels")
tiles = sorted({(y // 64, x // 64) for y, x in zip(ys, xs)})
atlas = np.concatenate([np.pad(cap[y * 64 : y * 64 + 64, x * 64 : x * 64 + 64], ((0, max(0, 64 - (h - y * 64))), (0, max(0, 64 - (w - x * 64))), (0, 0))) for y, x in tiles], 1)
b = io.BytesIO()
Image.fromarray((atlas >> 8).astype(np.uint8)).save(b, "AVIF", quality=90, speed=6)
print(f"  as an 8-bit picture of {len(tiles)} tiles of 64 px at quality 90: {len(b.getvalue()) / 1e3:.0f} kB")
print(f"  the real export is {os.path.getsize(avif) / 1e6:.1f} MB")

# 4. A real AVIF with the channel in a `uuid` box: do readers still open it,
# and are the pixels the same? Once at the end, once before `mdat`, where
# Content Credentials want theirs (then every file offset in `iloc` moves).
raw = open(avif, "rb").read()


def boxes(b):
    at, out = 0, []
    while at < len(b):
        n, k = struct.unpack(">I4s", b[at : at + 8])
        n = n or len(b) - at
        if n == 1:
            n = struct.unpack(">Q", b[at + 8 : at + 16])[0]
        out.append((k.decode("latin1"), at, n))
        at += n
    return out


print("top boxes of the export:", [(k, n) for k, _, n in boxes(raw)])
mine = uuid.uuid5(uuid.NAMESPACE_URL, "probe of a per-pixel channel").bytes
body = mine + packed
box = struct.pack(">I4s", 8 + len(body), b"uuid") + body
end = f"{d}/channel-end.avif"
open(end, "wb").write(raw + box)
naive = f"{d}/channel-before-mdat-naive.avif"
at = next(a for k, a, _ in boxes(raw) if k == "mdat")
open(naive, "wb").write(raw[:at] + box + raw[at:])


def pillow(p):
    try:
        return hashlib.sha256(np.array(Image.open(p)).tobytes()).hexdigest()[:16]
    except Exception as e:
        return f"refused ({type(e).__name__})"


def ffmpeg(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "md5", "-"], capture_output=True, text=True)
    return r.stdout.strip()[4:20] if r.returncode == 0 else "refused"


for name, p in (("the export", avif), ("channel at the end", end), ("before mdat, offsets not moved (must fail)", naive)):
    print(f"  {name:44} Pillow/libavif {pillow(p):34} ffmpeg {ffmpeg(p)}")
got = open(end, "rb").read()
k, a, n = boxes(got)[-1]
m = np.unpackbits(np.frombuffer(zlib.decompress(got[a + 24 : a + n]), np.uint8))[: w * h * 2].reshape(h, w, 2)
print("  channel read back from the file equals the map:", bool(((m[..., 0] << 1 | m[..., 1]) == c).all()))

# 5. A TIFF: the channel as a second page and as a private tag.
small = fin[: h // 4, : w // 4]
p = f"{d}/channel.tiff"
with tifffile.TiffWriter(p) as t:
    t.write(small, photometric="rgb", compression="zlib", extratags=[(65000, 7, len(packed), packed, True)])
    t.write(c[: h // 4, : w // 4], photometric="minisblack", compression="zlib", subfiletype=1)
first = np.array(tifffile.imread(p, key=0))
print("TIFF: first page unchanged", bool((first == small).all()), "; pages", len(tifffile.TiffFile(p).pages), "; Pillow opens", Image.open(p).size)
