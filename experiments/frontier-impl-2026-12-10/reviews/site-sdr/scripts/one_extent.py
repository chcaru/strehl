"""Test of the cure for ffmpeg 8.1.1 (review of site-sdr): rewrite a COPY of a Strehl AVIF so that its Exif
item is stored as one extent (the 4-byte TIFF offset and the block, contiguous), as avif-serialize writes
when it is handed an already framed Exif item. Nothing else changes; extent offsets after the shorter iloc
are moved by the bytes saved. Then ffmpeg can be asked to open the copy.

  python one_extent.py IN OUT
"""
import struct
import sys


def box_at(buf, i):
    size, kind = struct.unpack('>I4s', buf[i:i + 8])
    return size, kind.decode('latin1')


def main(src, dst):
    buf = bytearray(open(src, 'rb').read())
    # top level: ftyp, meta, mdat
    i = 0
    while True:
        size, kind = box_at(buf, i)
        if kind == 'meta':
            meta_at, meta_size = i, size
            break
        i += size
    j = meta_at + 12
    while j < meta_at + meta_size:
        size, kind = box_at(buf, j)
        if kind == 'iloc':
            iloc_at, iloc_size = j, size
            break
        j += size
    p = iloc_at + 8
    ver = buf[p]; p += 4
    a, c = buf[p], buf[p + 1]; p += 2
    off_sz, len_sz, base_sz = a >> 4, a & 15, c >> 4
    idx_sz = c & 15 if ver in (1, 2) else 0
    assert ver in (0, 1) and idx_sz == 0 and base_sz == 0, (ver, idx_sz, base_sz)
    n = struct.unpack('>H', buf[p:p + 2])[0]; p += 2
    entries = []
    for _ in range(n):
        item = struct.unpack('>H', buf[p:p + 2])[0]; p += 2
        method = 0
        if ver == 1:
            method = struct.unpack('>H', buf[p:p + 2])[0]; p += 2
        dref = struct.unpack('>H', buf[p:p + 2])[0]; p += 2
        cnt = struct.unpack('>H', buf[p:p + 2])[0]; p += 2
        ext = []
        for _ in range(cnt):
            o = int.from_bytes(buf[p:p + off_sz], 'big'); p += off_sz
            ln = int.from_bytes(buf[p:p + len_sz], 'big'); p += len_sz
            ext.append([o, ln])
        entries.append([item, method, dref, ext])
    saved = 0
    for e in entries:
        if len(e[3]) == 2:
            (o1, l1), (o2, l2) = e[3]
            assert o1 + l1 == o2, 'extents are not contiguous'
            e[3] = [[o1, l1 + l2]]
            saved += off_sz + len_sz
    assert saved, 'no two-extent item'
    for e in entries:
        for x in e[3]:
            x[0] -= saved
    body = bytearray(buf[iloc_at + 8:iloc_at + 8 + 6])
    body += struct.pack('>H', n)
    for item, method, dref, ext in entries:
        body += struct.pack('>H', item)
        if ver == 1:
            body += struct.pack('>H', method)
        body += struct.pack('>HH', dref, len(ext))
        for o, ln in ext:
            body += o.to_bytes(off_sz, 'big') + ln.to_bytes(len_sz, 'big')
    new_iloc = struct.pack('>I4s', 8 + len(body), b'iloc') + body
    assert len(new_iloc) == iloc_size - saved
    out = buf[:iloc_at] + new_iloc + buf[iloc_at + iloc_size:]
    struct.pack_into('>I', out, meta_at, meta_size - saved)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(entries)} items, {saved} bytes saved')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
