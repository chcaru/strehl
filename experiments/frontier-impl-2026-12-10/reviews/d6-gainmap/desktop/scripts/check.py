"""Review: the desktop's one-file AVIF against the reviewed round-3 file's properties.

- its primary image (libavif via imagecodecs) equals the desktop's own SDR AVIF export of the same edits;
- its `tmap` payload passes an independent strict check written here from ISO 21496-1's field list (version 0,
  versions 0, reserved bits clear, length for its channel count, no zero denominator, min <= max, gamma > 0,
  offsets >= 0, headrooms differ), and carries the round-3 design (offsets 1/64, gamma 1);
- libavif's own reader accepts it (avifdec and avifgainmaputil printmetadata, exit 0).

  python check.py <both.avif> <sdr.avif> <libavif-dir>
"""
import json
import subprocess
import sys
from pathlib import Path

import imagecodecs
import numpy as np


def be(b, o, n, signed=False):
    return int.from_bytes(b[o:o + n], 'big', signed=signed)


def boxes(b, off, end):
    out = []
    while off + 8 <= end:
        size = be(b, off, 4)
        assert size >= 8 and off + size <= end, f'bad box at {off}'
        out.append((b[off + 4:off + 8], off, off + size))
        off += size
    return out


def tmap_payload(b):
    meta = [x for x in boxes(b, 0, len(b)) if x[0] == b'meta'][0]
    kids = boxes(b, meta[1] + 12, meta[2])
    iinf = [x for x in kids if x[0] == b'iinf'][0]
    tmap_id = None
    for t, s, e in boxes(b, iinf[1] + 14, iinf[2]):
        if b[s + 16:s + 20] == b'tmap':
            tmap_id = be(b, s + 12, 2)
    iloc = [x for x in kids if x[0] == b'iloc'][0]
    s = iloc[1] + 12
    n = be(b, s + 2, 2)
    p = s + 4
    for _ in range(n):
        if be(b, p, 2) == tmap_id:
            o, l = be(b, p + 6, 4), be(b, p + 10, 4)
            return b[o:o + l]
        p += 14
    raise SystemExit('no tmap item')


def strict(p):
    problems = []
    rat = lambda o, signed: (be(p, o, 4, signed), be(p, o + 4, 4))
    if p[0] != 0:
        problems.append('version')
    if be(p, 1, 2) or be(p, 3, 2):
        problems.append('minimum/writer version')
    ch = 3 if p[5] & 0x80 else 1
    if p[5] & 0x3f:
        problems.append('reserved bits')
    if len(p) != 6 + 16 + 40 * ch:
        problems.append('length')
        return problems, None
    vals = {}
    for name, o in (('base_headroom', 6), ('alternate_headroom', 14)):
        n, d = rat(o, False)
        if d == 0:
            problems.append(f'{name} denominator 0')
        vals[name] = n / d if d else None
    if vals['base_headroom'] == vals['alternate_headroom']:
        problems.append('equal headrooms')
    chans = []
    for c in range(ch):
        o = 22 + 40 * c
        v = {}
        for i, name in enumerate(('min', 'max', 'gamma', 'base_offset', 'alt_offset')):
            n, d = rat(o + 8 * i, name != 'gamma')
            if d == 0:
                problems.append(f'channel {c} {name} denominator 0')
            v[name] = n / d if d else None
        if v['min'] is not None and v['max'] is not None and v['min'] > v['max']:
            problems.append(f'channel {c} min above max')
        if not (v['gamma'] or 0) > 0:
            problems.append(f'channel {c} gamma')
        if (v['base_offset'] or 0) < 0 or (v['alt_offset'] or 0) < 0:
            problems.append(f'channel {c} negative offset')
        chans.append(v)
    vals['channels'] = chans
    vals['use_base_colour_space'] = bool(p[5] & 0x40)
    return problems, vals


both, sdr, av = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
b = both.read_bytes()
ftyp = boxes(b, 0, len(b))[0]
res = {'file': both.name, 'bytes': len(b), 'brands': [b[i:i + 4].decode() for i in range(ftyp[1] + 16, ftyp[2], 4)]}
problems, vals = strict(tmap_payload(b))
res['strict_problems'] = problems
res['metadata'] = vals
res['round3_design'] = bool(vals) and all(abs(c['base_offset'] - 1 / 64) < 1e-9 and abs(c['alt_offset'] - 1 / 64) < 1e-9
                                         and c['gamma'] == 1 for c in vals['channels'])
pa = imagecodecs.avif_decode(b)
pb = imagecodecs.avif_decode(sdr.read_bytes())
res['primary_vs_sdr_export'] = {'shape': list(pa.shape), 'dtype': str(pa.dtype),
                                'max_abs_code': int(np.abs(pa.astype(int) - pb.astype(int)).max()) if pa.shape == pb.shape else 'shape differs'}
for tool, cmd in (('avifdec', [av / 'avifdec.exe', both, both.with_suffix('.check.png')]),
                  ('printmetadata', [av / 'avifgainmaputil.exe', 'printmetadata', both])):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    res[tool] = r.returncode
both.with_suffix('.check.png').unlink(missing_ok=True)
print(json.dumps(res, indent=1))
