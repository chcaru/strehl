"""Print the iloc entries (item id, extent count, extent lengths) of AVIF files. Reads only."""
import struct
import sys

from ffopen import boxes


def iloc(path):
    with open(path, "rb") as f:
        head = f.read(1 << 20)
    for kind, s, b, e in boxes(head, 0, len(head)):
        if kind != "meta":
            continue
        for k2, s2, b2, e2 in boxes(head, b + 4, min(e, len(head))):
            if k2 != "iloc":
                continue
            ver = head[b2]
            p = b2 + 4
            a, c = head[p], head[p + 1]
            off_sz, len_sz, base_sz = a >> 4, a & 15, c >> 4
            idx_sz = c & 15 if ver in (1, 2) else 0
            p += 2
            if ver < 2:
                n = struct.unpack(">H", head[p:p + 2])[0]; p += 2
            else:
                n = struct.unpack(">I", head[p:p + 4])[0]; p += 4

            def rd(size):
                nonlocal p
                v = int.from_bytes(head[p:p + size], "big") if size else 0
                p += size
                return v
            out = []
            for _ in range(n):
                item = rd(2 if ver < 2 else 4)
                if ver in (1, 2):
                    rd(2)
                rd(2)
                rd(base_sz)
                count = rd(2)
                lens = []
                for _ in range(count):
                    rd(idx_sz)
                    rd(off_sz)
                    lens.append(rd(len_sz))
                out.append((item, count, lens[:4]))
            return out


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(path.split("/")[-1], iloc(path))
