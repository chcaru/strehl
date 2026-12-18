"""Read an ICC profile's description, colourant and white tags (read only); print xy chromaticities."""
import struct
import sys

data = open(sys.argv[1], "rb").read()
count = struct.unpack(">I", data[128:132])[0]
tags = {}
for i in range(count):
    sig, off, size = struct.unpack(">4sII", data[132 + 12 * i: 144 + 12 * i])
    tags[sig.decode("latin1")] = data[off: off + size]
print("version", data[8:12].hex(), "class", data[12:16], "space", data[16:20], "pcs", data[20:24])
print("tags", sorted(tags))


def xyz(t):
    x, y, z = (struct.unpack(">i", t[8 + 4 * k: 12 + 4 * k])[0] / 65536 for k in range(3))
    s = x + y + z
    return (round(x / s, 4), round(y / s, 4)), (round(x, 4), round(y, 4), round(z, 4))


for k in ("rXYZ", "gXYZ", "bXYZ", "wtpt", "lumi"):
    if k in tags:
        print(k, *xyz(tags[k]))
if "desc" in tags:
    t = tags["desc"]
    if t[:4] == b"desc":
        n = struct.unpack(">I", t[8:12])[0]
        print("desc", t[12: 12 + n - 1].decode("latin1"))
    else:
        print("desc", t[:80])
if "chad" in tags:
    t = tags["chad"]
    m = [struct.unpack(">i", t[8 + 4 * k: 12 + 4 * k])[0] / 65536 for k in range(9)]
    print("chad", [round(v, 4) for v in m])
