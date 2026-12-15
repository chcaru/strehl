"""Lane d6-gainmap: a detailed box dump of an AVIF (ftyp, every meta box with its fields: infe flags, iloc
entries, iref, ipco properties with indices, ipma associations, grpl/altr, the tmap payload as ISO 21496-1
fields). Used to compare Strehl's writer with libavif's and as the experiment's independent parser.

  python boxdump.py <file.avif> [...]
"""
import struct
import sys


def u(b, o, n):
    return int.from_bytes(b[o:o + n], 'big')


def boxes(b, off, end):
    while off + 8 <= end:
        size, typ = struct.unpack('>I4s', b[off:off + 8])
        hdr = 8
        if size == 1:
            size = u(b, off + 8, 8)
            hdr = 16
        elif size == 0:
            size = end - off
        if size < hdr or off + size > end:
            raise ValueError(f'bad box {typ!r} at {off} size {size}')
        yield typ.decode('latin1'), off, off + hdr, off + size
        off += size


def tmap_payload(p):
    out = {'version': p[0], 'minimum_version': u(p, 1, 2), 'writer_version': u(p, 3, 2)}
    flags = p[5]
    multi = flags >> 7
    out['is_multichannel'] = multi
    out['use_base_colour_space'] = (flags >> 6) & 1
    o = 6

    def rat(signed):
        nonlocal o
        n = struct.unpack('>i' if signed else '>I', p[o:o + 4])[0]
        d = u(p, o + 4, 4)
        o += 8
        return n / d if d else float('nan')
    out['base_headroom'] = rat(False)
    out['alternate_headroom'] = rat(False)
    ch = []
    for _ in range(3 if multi else 1):
        ch.append({'min': rat(True), 'max': rat(True), 'gamma': rat(False), 'base_offset': rat(True),
                   'alternate_offset': rat(True)})
    out['channels'] = ch
    out['bytes'] = len(p)
    out['trailing'] = len(p) - o
    return out


def dump(path):
    b = open(path, 'rb').read()
    lines = []
    items = {}
    idat = None
    for typ, start, body, stop in boxes(b, 0, len(b)):
        if typ == 'ftyp':
            lines.append(f'ftyp major {b[body:body+4].decode()} minor {u(b, body+4, 4)} compatible '
                         f'{[b[i:i+4].decode("latin1") for i in range(body + 8, stop, 4)]}')
        elif typ == 'mdat':
            lines.append(f'mdat {stop - start} B at {start}')
        elif typ == 'meta':
            lines.append('meta')
            for t, s2, b2, e2 in boxes(b, body + 4, stop):
                if t == 'hdlr':
                    lines.append(f'  hdlr {b[b2+8:b2+12].decode()}')
                elif t == 'pitm':
                    lines.append(f'  pitm {u(b, b2+4, 2)}')
                elif t == 'idat':
                    idat = (b2, e2)
                    lines.append(f'  idat {e2 - b2} B')
                elif t == 'iinf':
                    v = b[b2]
                    n = u(b, b2 + 4, 2 if v == 0 else 4)
                    lines.append(f'  iinf {n} entries')
                    for t3, s3, b3, e3 in boxes(b, b2 + 4 + (2 if v == 0 else 4), e2):
                        v3, fl = b[b3], u(b, b3 + 1, 3)
                        p = b3 + 4
                        iid = u(b, p, 2) if v3 < 3 else u(b, p, 4)
                        p += 2 if v3 < 3 else 4
                        p += 2
                        ityp = b[p:p+4].decode('latin1')
                        name = b[p+4:e3].split(b'\0')[0].decode('latin1')
                        items[iid] = ityp
                        lines.append(f'    infe v{v3} flags {fl} id {iid} type {ityp} name {name!r}')
                elif t == 'iloc':
                    v = b[b2]
                    p = b2 + 4
                    os_, ls = b[p] >> 4, b[p] & 15
                    bos, isz = b[p+1] >> 4, (b[p+1] & 15 if v in (1, 2) else 0)
                    p += 2
                    n = u(b, p, 2 if v < 2 else 4)
                    p += 2 if v < 2 else 4
                    lines.append(f'  iloc v{v} offset_size {os_} length_size {ls} base_offset_size {bos}')
                    for _ in range(n):
                        iid = u(b, p, 2 if v < 2 else 4)
                        p += 2 if v < 2 else 4
                        cm = 0
                        if v in (1, 2):
                            cm = u(b, p, 2) & 15
                            p += 2
                        p += 2  # data_reference_index
                        base = u(b, p, bos)
                        p += bos
                        ne = u(b, p, 2)
                        p += 2
                        ext = []
                        for _ in range(ne):
                            if v in (1, 2) and isz:
                                p += isz
                            eo, el = u(b, p, os_), u(b, p + os_, ls)
                            p += os_ + ls
                            ext.append((base + eo, el))
                        lines.append(f'    item {iid} construction {cm} extents {ext}')
                        if items.get(iid) == 'tmap' or True:
                            items.setdefault(('loc', iid), (cm, ext))
                elif t == 'iref':
                    v = b[b2]
                    lines.append('  iref')
                    for t3, s3, b3, e3 in boxes(b, b2 + 4, e2):
                        w = 2 if v == 0 else 4
                        frm = u(b, b3, w)
                        n = u(b, b3 + w, 2)
                        to = [u(b, b3 + w + 2 + i * w, w) for i in range(n)]
                        lines.append(f'    {t3} from {frm} to {to}')
                elif t == 'iprp':
                    for t3, s3, b3, e3 in boxes(b, b2, e2):
                        if t3 == 'ipco':
                            lines.append('  ipco')
                            for k, (t4, s4, b4, e4) in enumerate(boxes(b, b3, e3), 1):
                                extra = ''
                                if t4 == 'colr' and b[b4:b4+4] == b'nclx':
                                    cp, tc, mc = struct.unpack('>HHH', b[b4+4:b4+10])
                                    extra = f' nclx {cp}/{tc}/{mc} full {b[b4+10] >> 7}'
                                elif t4 == 'ispe':
                                    extra = f' {u(b, b4+4, 4)}x{u(b, b4+8, 4)}'
                                elif t4 == 'pixi':
                                    n = b[b4+4]
                                    extra = f' {list(b[b4+5:b4+5+n])}'
                                elif t4 == 'clli':
                                    extra = f' {u(b, b4, 2)},{u(b, b4+2, 2)}'
                                elif t4 == 'av1C':
                                    extra = ' ' + b[b4:e4].hex()
                                lines.append(f'    [{k}] {t4}{extra}')
                        elif t3 == 'ipma':
                            v, fl = b[b3], u(b, b3 + 1, 3)
                            p = b3 + 4
                            n = u(b, p, 4)
                            p += 4
                            lines.append('  ipma')
                            for _ in range(n):
                                iid = u(b, p, 2 if v < 1 else 4)
                                p += 2 if v < 1 else 4
                                c = b[p]
                                p += 1
                                ass = []
                                for _ in range(c):
                                    if fl & 1:
                                        x = u(b, p, 2)
                                        p += 2
                                        ass.append(('!' if x >> 15 else '') + str(x & 0x7fff))
                                    else:
                                        x = b[p]
                                        p += 1
                                        ass.append(('!' if x >> 7 else '') + str(x & 0x7f))
                                lines.append(f'    item {iid}: {ass}')
                elif t == 'grpl':
                    lines.append('  grpl')
                    for t3, s3, b3, e3 in boxes(b, b2, e2):
                        gid = u(b, b3 + 4, 4)
                        n = u(b, b3 + 8, 4)
                        ents = [u(b, b3 + 12 + 4 * i, 4) for i in range(n)]
                        lines.append(f'    {t3} group {gid} entities {ents}')
                else:
                    lines.append(f'  {t} ({e2 - s2} B)')
        else:
            lines.append(f'{typ} ({stop - start} B)')
    for iid, ityp in list(items.items()):
        if ityp == 'tmap':
            cm, ext = items[('loc', iid)]
            if cm == 1 and idat:
                p = b''.join(b[idat[0] + o:idat[0] + o + n] for o, n in ext)
            else:
                p = b''.join(b[o:o + n] for o, n in ext)
            lines.append(f'tmap payload: {tmap_payload(p)}')
    return '\n'.join(lines)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(f'== {p}')
        print(dump(p))
