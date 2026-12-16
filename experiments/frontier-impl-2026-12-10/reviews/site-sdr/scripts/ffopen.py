"""Try ffmpeg (the site's tool, as a program) on AVIF files; list the HEIF items of each.

Usage: python ffopen.py FILE...   Prints one JSON line per file. Reads only.
"""
import json
import struct
import subprocess
import sys


def boxes(buf, start, end):
    i = start
    while i + 8 <= end:
        size, kind = struct.unpack(">I4s", buf[i:i + 8])
        hdr = 8
        if size == 1:
            size = struct.unpack(">Q", buf[i + 8:i + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - i
        yield kind.decode("latin1"), i, i + hdr, i + size
        i += size


def items(path):
    with open(path, "rb") as f:
        head = f.read(1 << 20)
    out = {"items": [], "iref": False, "colr": []}
    for kind, s, b, e in boxes(head, 0, len(head)):
        if kind != "meta":
            continue
        for k2, s2, b2, e2 in boxes(head, b + 4, min(e, len(head))):
            if k2 == "iinf":
                ver = head[b2]
                n_off = b2 + 4
                count = struct.unpack(">H" if ver == 0 else ">I", head[n_off:n_off + (2 if ver == 0 else 4)])[0]
                p = n_off + (2 if ver == 0 else 4)
                for k3, s3, b3, e3 in boxes(head, p, e2):
                    if k3 == "infe":
                        v = head[b3]
                        if v >= 2:
                            q = b3 + 4 + (2 if v == 2 else 4) + 2
                            out["items"].append(head[q:q + 4].decode("latin1"))
            elif k2 == "iref":
                out["iref"] = True
            elif k2 == "iprp":
                for k3, s3, b3, e3 in boxes(head, b2, e2):
                    if k3 == "ipco":
                        for k4, s4, b4, e4 in boxes(head, b3, e3):
                            if k4 == "colr":
                                t = head[b4:b4 + 4].decode("latin1")
                                if t == "nclx":
                                    cp, tc, mc = struct.unpack(">HHH", head[b4 + 4:b4 + 10])
                                    full = head[b4 + 10] >> 7
                                    out["colr"].append(f"nclx {cp}/{tc}/{mc} full={full}")
                                else:
                                    out["colr"].append(f"{t} {e4 - b4 - 4} bytes")
                            if k4 == "pixi":
                                n = head[b4 + 4]
                                out.setdefault("pixi", list(head[b4 + 5:b4 + 5 + n]))
    return out


for path in sys.argv[1:]:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", path, "-frames:v", "1", "-f", "null", "-"],
                       capture_output=True)
    err = p.stderr.decode(errors="replace").strip().splitlines()
    print(json.dumps({"file": path, "ffmpeg_exit": p.returncode, "ffmpeg_err": err[:2], **items(path)}))
