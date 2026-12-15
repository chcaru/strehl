"""Lane avif-exif: are two desktop JPEG, TIFF or PNG exports the same file but for the export time? Reads only.

  python -I nonavif.py OLD NEW

The desktop stamps the time of the export. Each file's times are found in the forms Strehl writes them
(Exif/TIFF "YYYY:MM:DD HH:MM:SS"; XMP "YYYY-MM-DDTHH:MM:SS" with its offset); OLD's are replaced by NEW's
(same lengths). A PNG chunk whose data held a time then has a different CRC; those CRCs are recomputed in
OLD and must then equal NEW's. Prints the byte positions still different (none expected) as JSON.
"""
import json
import re
import struct
import sys
import zlib

EXIF = re.compile(rb"\d{4}:\d\d:\d\d \d\d:\d\d:\d\d")
XMP = re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d")


def times(b):
    return sorted(set(EXIF.findall(b))), sorted(set(XMP.findall(b)))


def fix_png_crcs(b):
    out = bytearray(b)
    at = 8
    while at < len(out):
        n = struct.unpack(">I", out[at:at + 4])[0]
        body = bytes(out[at + 4:at + 8 + n])
        struct.pack_into(">I", out, at + 8 + n, zlib.crc32(body) & 0xFFFFFFFF)
        at += 12 + n
    return bytes(out)


def main(old_path, new_path):
    old, new = open(old_path, "rb").read(), open(new_path, "rb").read()
    to, tn = times(old), times(new)
    res = {"old": old_path, "new": new_path, "sizes": [len(old), len(new)],
           "times old": [[x.decode() for x in t] for t in to], "times new": [[x.decode() for x in t] for t in tn]}
    sub = old
    for a_list, b_list in zip(to, tn):
        if len(a_list) != len(b_list):
            res["error"] = "different numbers of times"
            print(json.dumps(res))
            sys.exit(1)
        for a, b in zip(a_list, b_list):
            sub = sub.replace(a, b)
    if old[:8] == b"\x89PNG\r\n\x1a\n":
        sub = fix_png_crcs(sub)
        res["png crcs recomputed"] = True
    if len(sub) != len(new):
        diff = None
    elif sub == new:
        diff = []
    else:
        diff = [i for i in range(len(new)) if sub[i] != new[i]][:20]
    res["different bytes after the times"] = diff[:20] if diff is not None else "sizes differ"
    res["identical but for the times"] = diff == []
    print(json.dumps(res))
    sys.exit(0 if diff == [] else 1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
