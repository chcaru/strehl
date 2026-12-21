"""Review qf-smallfixes, Q63: read and plant samples in an uncompressed Sony ARW (a restored scratch copy only).

    python -I arw.py info <file.ARW>
    python -I arw.py clipped <file.ARW> <block>          blocks of <block> photosites fully at the frame's top code
    python -I arw.py plant <in.ARW> <out.ARW> <x> <y> <w> <h> <value>   every photosite of the rectangle set to value

The CFA strip is found by walking the TIFF IFDs (IFD0 and its SubIFDs) for the IFD with Compression 1 and the
largest strip; samples are 16-bit little-endian words. Nothing is written except <out.ARW>, which must not exist.
"""
import os
import struct
import sys

import numpy as np

TYPES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8, 13: 4}


def ifd(buf, off):
    n = struct.unpack_from('<H', buf, off)[0]
    tags = {}
    for i in range(n):
        tag, typ, cnt, val = struct.unpack_from('<HHII', buf, off + 2 + 12 * i)
        size = TYPES.get(typ, 1) * cnt
        if size <= 4:
            raw = buf[off + 2 + 12 * i + 8: off + 2 + 12 * i + 8 + size]
        else:
            raw = buf[val: val + size]
        if typ == 3:
            v = list(struct.unpack('<%dH' % cnt, raw))
        elif typ in (4, 13):
            v = list(struct.unpack('<%dI' % cnt, raw))
        else:
            v = raw
        tags[tag] = v
    nxt = struct.unpack_from('<I', buf, off + 2 + 12 * n)[0]
    return tags, nxt


def strip(buf):
    assert buf[:4] == b'II*\x00', 'not a little-endian TIFF'
    todo, seen, best = [struct.unpack_from('<I', buf, 4)[0]], set(), None
    while todo:
        off = todo.pop()
        if not off or off in seen or off >= len(buf):
            continue
        seen.add(off)
        tags, nxt = ifd(buf, off)
        todo.append(nxt)
        for sub in tags.get(0x014A, []) if isinstance(tags.get(0x014A), list) else []:
            todo.append(sub)
        if tags.get(0x0103, [0])[0] == 1 and 0x0111 in tags and 0x0117 in tags:
            w, h = tags[0x0100][0], tags[0x0101][0]
            bps = tags.get(0x0102, [0])[0]
            so, sc = tags[0x0111], tags[0x0117]
            if len(so) == 1 and (best is None or sc[0] > best[4]):
                best = (w, h, bps, so[0], sc[0])
    assert best, 'no uncompressed strip'
    w, h, bps, so, sc = best
    assert bps == 16 or sc == w * h * 2, best
    return w, h, so


def load(path):
    buf = open(path, 'rb').read()
    w, h, so = strip(buf)
    a = np.frombuffer(buf, dtype='<u2', count=w * h, offset=so).reshape(h, w)
    return buf, a, w, h, so


def main():
    cmd = sys.argv[1]
    if cmd == 'info':
        buf, a, w, h, so = load(sys.argv[2])
        print('size', w, h, 'offset', so, 'min', int(a.min()), 'max', int(a.max()),
              'at max', int((a == a.max()).sum()), 'p999', int(np.percentile(a[::7, ::7], 99.9)))
    elif cmd == 'clipped':
        buf, a, w, h, so = load(sys.argv[2])
        b = int(sys.argv[3])
        top = int(a.max())
        hb, wb = h // b, w // b
        full = (a[:hb * b, :wb * b] >= top).reshape(hb, b, wb, b).all(axis=(1, 3))
        ys, xs = np.nonzero(full)
        print('top', top, 'full blocks', len(ys))
        # Blocks nearest the frame centre first.
        order = np.argsort((ys - hb / 2) ** 2 + (xs - wb / 2) ** 2)
        for i in order[:12]:
            print('block x %d y %d' % (xs[i] * b, ys[i] * b))
    elif cmd == 'plant':
        src, dst = sys.argv[2], sys.argv[3]
        x, y, ww, hh, value = (int(v) for v in sys.argv[4:9])
        if os.path.exists(dst):
            raise SystemExit('REFUSED: output exists')
        buf, a, w, h, so = load(src)
        out = bytearray(buf)
        b = np.frombuffer(out, dtype='<u2', count=w * h, offset=so).reshape(h, w)
        before = b[y:y + hh, x:x + ww].copy()
        b[y:y + hh, x:x + ww] = value
        open(dst, 'wb').write(bytes(out))
        print('planted %dx%d at (%d, %d) value %d; before min %d max %d mean %.1f' % (
            ww, hh, x, y, value, before.min(), before.max(), before.mean()))
    else:
        raise SystemExit('unknown command')


if __name__ == '__main__':
    main()
