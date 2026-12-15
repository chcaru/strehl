"""Lane d6-gainmap: the box structure of a gain-map AVIF (ftyp brands, items, references, groups, the order of the
colr properties), and what the site's HDR test (tools/photos/build_photos.py, source_is_hdr, copied here
unchanged in logic) answers for each file.

  python inspect_boxes.py <file> [<file> ...]
"""
import struct
import sys


def boxes(b, off, end):
    while off + 8 <= end:
        size, typ = struct.unpack('>I4s', b[off:off + 8])
        hdr = 8
        if size == 1:
            size = struct.unpack('>Q', b[off + 8:off + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - off
        yield typ.decode('latin1'), off, off + hdr, off + size
        off += size


def walk(b, off, end, depth=0, out=None):
    out = [] if out is None else out
    for typ, start, body, stop in boxes(b, off, end):
        line = '  ' * depth + f'{typ} ({stop - start} B)'
        if typ == 'ftyp':
            brands = [b[i:i + 4].decode('latin1') for i in range(body + 8, stop, 4)]
            line += f' major {b[body:body + 4].decode("latin1")} compatible {brands}'
        if typ == 'colr' and b[body:body + 4] == b'nclx':
            line += ' nclx %d/%d/%d' % struct.unpack('>HHH', b[body + 4:body + 10])
        if typ == 'infe':
            v = b[body]
            p = body + 4
            item_id = struct.unpack('>H', b[p:p + 2])[0] if v < 3 else struct.unpack('>I', b[p:p + 4])[0]
            p += 2 if v < 3 else 4
            p += 2
            line += f' id {item_id} type {b[p:p + 4].decode("latin1")}'
        if typ == 'pitm':
            line += f' primary {struct.unpack(">H", b[body + 4:body + 6])[0]}'
        out.append(line)
        if typ in ('meta',):
            walk(b, body + 4, stop, depth + 1, out)
        elif typ in ('iprp', 'ipco', 'grpl', 'dinf'):
            walk(b, body, stop, depth + 1, out)
        elif typ == 'iinf':
            v = b[body]
            walk(b, body + 4 + (2 if v == 0 else 4), stop, depth + 1, out)
        elif typ == 'iref':
            walk(b, body + 4, stop, depth + 1, out)
    return out


def source_is_hdr(path):
    """The site's test, same logic: the first colr nclx before mdat decides."""
    head = open(path, 'rb').read(1 << 20)
    end = head.find(b'mdat')
    region = head[:end] if end > 0 else head
    i = 0
    while True:
        j = region.find(b'colr', i)
        if j < 0:
            return False
        if region[j + 4:j + 8] == b'nclx':
            _cp, tc, _mc = struct.unpack('>HHH', region[j + 8:j + 14])
            return tc in (16, 18)
        i = j + 4


for p in sys.argv[1:]:
    b = open(p, 'rb').read()
    print(f'== {p}  site source_is_hdr: {source_is_hdr(p)}')
    print('\n'.join(walk(b, 0, len(b))))
