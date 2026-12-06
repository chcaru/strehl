"""Extract the primary av01 item of an AVIF as a raw OBU stream.

Usage: python avif-extract.py in.avif out.obu
Prints width, height and payload size. Handles iloc versions 0..2 and a single
extent per item, which is what avif-serialize writes.
"""

import struct
import sys


def boxes(data, start, end):
    pos = start
    while pos < end:
        size, kind = struct.unpack(">I4s", data[pos : pos + 8])
        header = 8
        if size == 1:
            size = struct.unpack(">Q", data[pos + 8 : pos + 16])[0]
            header = 16
        elif size == 0:
            size = end - pos
        yield kind.decode("latin1"), pos + header, pos + size
        pos += size


def read_uint(data, pos, size):
    if size == 0:
        return 0, pos
    return int.from_bytes(data[pos : pos + size], "big"), pos + size


def main():
    src, dst = sys.argv[1], sys.argv[2]
    data = open(src, "rb").read()
    meta = next((s, e) for k, s, e in boxes(data, 0, len(data)) if k == "meta")
    children = {k: (s, e) for k, s, e in boxes(data, meta[0] + 4, meta[1])}
    # pitm
    s, _ = children["pitm"]
    version = data[s]
    primary = struct.unpack(">H" if version == 0 else ">I", data[s + 4 : s + (6 if version == 0 else 8)])[0]
    # iloc
    s, _ = children["iloc"]
    version = data[s]
    pos = s + 4
    b1, b2 = data[pos], data[pos + 1]
    pos += 2
    offset_size, length_size, base_size = b1 >> 4, b1 & 15, b2 >> 4
    index_size = b2 & 15 if version in (1, 2) else 0
    if version < 2:
        count = struct.unpack(">H", data[pos : pos + 2])[0]
        pos += 2
    else:
        count = struct.unpack(">I", data[pos : pos + 4])[0]
        pos += 4
    for _ in range(count):
        if version < 2:
            item = struct.unpack(">H", data[pos : pos + 2])[0]
            pos += 2
        else:
            item = struct.unpack(">I", data[pos : pos + 4])[0]
            pos += 4
        if version in (1, 2):
            pos += 2  # construction method
        pos += 2  # data reference index
        base, pos = read_uint(data, pos, base_size)
        extents = struct.unpack(">H", data[pos : pos + 2])[0]
        pos += 2
        parts = []
        for _ in range(extents):
            _, pos = read_uint(data, pos, index_size)
            off, pos = read_uint(data, pos, offset_size)
            length, pos = read_uint(data, pos, length_size)
            parts.append(data[base + off : base + off + length])
        if item == primary:
            payload = b"".join(parts)
            open(dst, "wb").write(payload)
            print(f"primary item {item}: {len(payload)} bytes")
            return
    raise SystemExit("primary item not found")


if __name__ == "__main__":
    main()
