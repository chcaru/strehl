"""Review qf-huekeep round 3: the form-B files' Exif items and AV1 sequence headers, side against side.

usage: python exif3.py <owner-pairs-r3 dir>
"""
import glob
import os
import sys


def iloc_items(b):
    i = b.find(b'iloc') - 4
    n = int.from_bytes(b[i:i + 4], 'big')
    ver = b[i + 8]
    p = i + 12
    sizes = b[p]
    off_size, len_size = sizes >> 4, sizes & 15
    base_size = b[p + 1] >> 4
    idx_size = b[p + 1] & 15 if ver in (1, 2) else 0
    p += 2
    if ver < 2:
        count = int.from_bytes(b[p:p + 2], 'big'); p += 2
    else:
        count = int.from_bytes(b[p:p + 4], 'big'); p += 4
    items = {}
    for _ in range(count):
        if ver < 2:
            iid = int.from_bytes(b[p:p + 2], 'big'); p += 2
        else:
            iid = int.from_bytes(b[p:p + 4], 'big'); p += 4
        if ver in (1, 2):
            p += 2
        p += 2  # data_reference_index
        base = int.from_bytes(b[p:p + base_size], 'big'); p += base_size
        ec = int.from_bytes(b[p:p + 2], 'big'); p += 2
        ext = []
        for _ in range(ec):
            p += idx_size
            o = int.from_bytes(b[p:p + off_size], 'big'); p += off_size
            ln = int.from_bytes(b[p:p + len_size], 'big'); p += len_size
            ext.append((base + o, ln))
        items[iid] = ext
    assert p <= i + n
    return items


def item_types(b):
    out = {}
    i = 0
    while True:
        i = b.find(b'infe', i + 1)
        if i < 0:
            return out
        ver = b[i + 4]
        p = i + 8
        if ver >= 2:
            iid = int.from_bytes(b[p:p + 2], 'big')
            typ = b[p + 4:p + 8].decode('latin1')
            out[iid] = typ


def data(b, ext):
    return b''.join(b[o:o + n] for o, n in ext)


for t in sorted(glob.glob(f'{sys.argv[1]}/form-b/*-today.avif')):
    h = t.replace('-today.avif', '-hue-light.avif')
    bt, bh = open(t, 'rb').read(), open(h, 'rb').read()
    it, ih = iloc_items(bt), iloc_items(bh)
    tt, th = item_types(bt), item_types(bh)
    print(os.path.basename(t)[:-11], 'items', tt, th)
    for iid in sorted(it):
        dt, dh = data(bt, it[iid]), data(bh, ih[iid])
        if tt.get(iid) == 'Exif':
            print(f'  Exif: {len(dt)} / {len(dh)} bytes, equal {dt == dh}')
            if dt != dh:
                d = [k for k in range(min(len(dt), len(dh))) if dt[k] != dh[k]]
                print('   differ at', d[:20], len(d))
            txt = bytes(c if 32 <= c < 127 else 46 for c in dt)
            print('   text:', txt.decode()[:600])
        else:
            # AV1: OBU walk to the sequence header
            k = 0
            seq = {}
            for name, buf in (('today', dt), ('hue-light', dh)):
                q = 0
                while q < len(buf):
                    hdr = buf[q]
                    typ = (hdr >> 3) & 15
                    ext = (hdr >> 2) & 1
                    q2 = q + 1 + ext
                    sz, sh, j = 0, 0, q2
                    while True:
                        c = buf[j]; sz |= (c & 127) << sh; sh += 7; j += 1
                        if c < 128:
                            break
                    if typ == 1:
                        seq[name] = buf[j:j + sz].hex()
                        break
                    q = j + sz
            print(f'  AV1 item {iid}: {len(dt)} / {len(dh)} bytes; sequence header equal '
                  f'{seq.get("today") == seq.get("hue-light")}: {seq.get("today")}')
