"""qf-review-specks: reading a four-shot capture, written for this review (nothing imported from the lane under review).

The restore tool is this review's own build of cef8a211c; the raw file is then decoded by LibRaw through rawpy, not by the
engine. A capture folder is only read. Restored files live in this lane's scratch for as long as one decode takes."""
import json
import os
import pathlib
import subprocess
import tempfile

import cv2
import numpy as np
import rawpy

SCR = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-specks')
TOOL = SCR / 'target' / 'release' / 'strehl-raw-archive.exe'
if not TOOL.exists():
    TOOL = SCR / 'bin' / 'strehl-raw-archive.exe'
W, H, X0, Y0, BLACK = 9504, 6336, 32, 20, 512
CAPS = {
    'jav1': r'C:\strehl-scratch\impl\rig\caps\javanica\stack-1797937805213-651',
    'jav2': r'C:\strehl-scratch\impl\rig\caps\javanica\stack-1797942814101-651',
    'jav3': r'C:\strehl-scratch\impl\rig\caps\javanica\stack-1797948399444-651',
    'n11': r'C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392',
}
# Member k reads the scene point that member 0 has at active site s at s + OFF[k], as (x, y). The engine measures the
# offsets per group and writes them in result.four-shot-groups.json; offsets() reads them from there.
OFF = [(0, 0), (0, -1), (1, -1), (1, 0)]


def groups(folder):
    out = []
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        s = d['exposure']['shutter']
        f = sorted(d['response']['files'], key=lambda f: f['member_index'])
        out.append(dict(plane=d['ordinal'], t=(s >> 16) / (s & 0xffff), iso=d['exposure']['iso'], ms=e['unix_ms'],
                        focus=f[0].get('focus') or d['response'].get('camera_reply', {}).get('focus'),
                        files=[v['name'] for v in f]))
    return out


def tiers(folder):
    """plane -> group at the longest shutter; plane -> group at a shorter one."""
    g = groups(folder)
    top = max(x['t'] for x in g)
    return ({x['plane']: x for x in g if x['t'] > .9 * top and len(x['files']) == 4},
            {x['plane']: x for x in g if x['t'] < .9 * top and len(x['files']) == 4})


def decode(folder, name):
    """Active area, DN over black, int16."""
    src = pathlib.Path(folder) / (name + '.straw')
    (SCR / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SCR / 'tmp') as t:
        if src.exists():
            subprocess.run([str(TOOL), 'restore', str(src), '--output-dir', t], check=True, capture_output=True)
            p = pathlib.Path(t) / name
        else:
            p = pathlib.Path(folder) / name
        with rawpy.imread(str(p)) as r:
            v = r.raw_image_visible.copy()
            assert (r.raw_pattern == np.array([[0, 1], [3, 2]])).all()
    return (v[Y0:Y0 + H, X0:X0 + W].astype(np.int32) - BLACK).astype(np.int16)


YY, XX = None, None


def masks():
    """Three boolean site masks: red, green, blue."""
    m = np.zeros((3, H, W), bool)
    m[0, ::2, ::2] = True
    m[1, ::2, 1::2] = True
    m[1, 1::2, ::2] = True
    m[2, 1::2, 1::2] = True
    return m


def colour(x, y):
    return (np.asarray(x) & 1) + (np.asarray(y) & 1)


def sigma(level, iso=100):
    """The injected model at ISO 100: 0.404 DN an electron, 1.334 DN read noise (strehl-core profile.rs)."""
    return np.sqrt(0.4040 * np.maximum(level, 0) + 1.334 ** 2)


def spread(a, m, r=2):
    """Per colour: the largest same-colour sample within r sites of every site (int16; -32768 where none)."""
    k = np.ones((2 * r + 1, 2 * r + 1), np.uint8)
    out = []
    for c in range(3):
        b = np.where(m[c], a, np.int16(-32768))
        out.append(cv2.dilate(b, k, borderType=cv2.BORDER_CONSTANT, borderValue=-32768))
    return out


def shift(a, dx, dy, fill=-32768):
    """b(x, y) = a(x + dx, y + dy)."""
    b = np.full_like(a, fill)
    b[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)] = \
        a[max(0, dy):H - max(0, -dy), max(0, dx):W - max(0, -dx)]
    return b


def offsets(run):
    """plane index in the stack -> four (x, y) offsets, and the verdict, from a render's groups file."""
    d = json.load(open(pathlib.Path(run) / 'result.four-shot-groups.json', encoding='utf-8'))
    out = {}
    for g in d['groups']:
        o = [(0, 0)]
        for q in sorted(g.get('members') or [], key=lambda q: q['member']):
            p = q.get('position') or q['offset']
            o.append((int(round(p[0])), int(round(p[1]))))
        out[g['frame']] = (o if len(o) == 4 else None, g['verdict'],
                           [q.get('position') for q in (g.get('members') or [])])
    return out


def read_map(path):
    """The engine's warp map: frame -> (a, b), half-resolution complex similarity z_frame = a z_ref + b about the centre."""
    import re
    import struct
    m = {}
    for line in open(path, encoding='utf-8'):
        q = re.match(r'^(\d+) placed ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})', line)
        if q:
            v = [struct.unpack('>d', bytes.fromhex(q.group(i)))[0] for i in range(2, 6)]
            m[int(q.group(1))] = (complex(v[0], v[1]), complex(v[2], v[3]))
    return m


def between(m, i, j, x, y):
    """A site of member 0 of frame i to the same scene place on member 0 of frame j."""
    zi = ((np.asarray(x, float) + .5 - W / 2) + 1j * (np.asarray(y, float) + .5 - H / 2)) / 2
    r = (zi - m[i][1]) / m[i][0]
    z = m[j][0] * r + m[j][1]
    return 2 * z.real + W / 2 - .5, 2 * z.imag + H / 2 - .5


def affine(m, i, j):
    """The same as a 2 x 3 matrix for cv2 (destination frame i sites -> source frame j sites)."""
    x, y = between(m, i, j, np.array([0., 1000., 0.]), np.array([0., 0., 1000.]))
    return np.array([[(x[1] - x[0]) / 1000, (x[2] - x[0]) / 1000, x[0]],
                     [(y[1] - y[0]) / 1000, (y[2] - y[0]) / 1000, y[0]]])
