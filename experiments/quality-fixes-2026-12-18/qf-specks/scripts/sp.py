"""qf-specks: shared parts. Decode (LibRaw through rawpy, independent of the engine), journals, the injected noise model
and the speck test on a four-shot group."""
import json
import os
import pathlib
import subprocess
import tempfile

import numpy as np
import rawpy

ROOT = pathlib.Path(r'C:\strehl-scratch\impl\qf-specks')
TOOL = str(ROOT / 'bin' / 'strehl-raw-archive.exe')
W, H, X0, Y0, BLACK = 9504, 6336, 32, 20, 512
GAIN100, READ_LOW, READ_HIGH400 = 0.4040, 1.334, 2.2395      # strehl-core profile.rs, A7CR
CLIP = int(0.95 * (15360 - BLACK))                            # the engine's white, over black
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]                      # (sy, sx): member m's site q sees member 0's site q + s
K, WITNESS = 8.0, 0.25
N11 = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11')
STACKS = {
    'weevil': r'D:\StrehlCaptures\stack-1795460665629-8651',
    'scarab': r'D:\StrehlCaptures\stack-1796268703331-23913',
    'dragonfly': r'D:\StrehlCaptures\stack-1795713444768-14989',
    'gold-scarab': r'D:\StrehlCaptures\stack-1796516720085-650',
    'night11': str(N11 / 'product' / 'stack-1797591159745-115392'),
    'survey': str(N11 / 'calibration' / 'A5-survey-stack-1797590217326-115392'),
}


def colour(x, y):
    """RGGB on the active area: 0 red, 1 green, 2 blue."""
    return (x & 1) + (y & 1)


def sigma(level, iso=100):
    """The injected model (NoiseModel::sigma): gain * level + read floor squared, DN."""
    g = GAIN100 * iso / 100
    r = READ_LOW * iso / 100 if iso < 400 else READ_HIGH400 * iso / 400
    return np.sqrt(g * np.maximum(level, 0) + r * r)


def decode(folder, name):
    """One frame's active area, DN over black, int16. The capture is only read; the restored file lives in scratch."""
    (ROOT / 'tmp').mkdir(exist_ok=True)
    src = pathlib.Path(folder) / (name + '.straw')
    with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as t:
        if src.exists():
            subprocess.run([TOOL, 'restore', str(src), '--output-dir', t], check=True, capture_output=True)
            p = pathlib.Path(t) / name
        else:
            p = pathlib.Path(folder) / name
        with rawpy.imread(str(p)) as r:
            v = r.raw_image_visible.copy()                    # inside the context
            assert r.sizes.top_margin == 0 and r.sizes.left_margin == 0, r.sizes
            assert (r.raw_pattern == np.array([[0, 1], [3, 2]])).all(), r.raw_pattern
    return v[Y0:Y0 + H, X0:X0 + W].astype(np.int16) - BLACK


def groups(folder):
    """The journal's groups: ordinal, shutter in s, iso, tier, unix_ms, files in member order."""
    out, last = [], None
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        d = e['data']
        if e['event'] == 'capture_intent':
            v = d.get('camera_status', {}).get('properties', {}).get('ShutterSpeed', {}).get('value')
            last = v or last
        if e['event'] != 'capture_buffered':
            continue
        x = d.get('exposure') or {}
        s = x.get('shutter') or last
        f = sorted(d['response']['files'], key=lambda f: f['member_index'])
        out.append(dict(ordinal=d.get('ordinal', f[0].get('plane', 0)), shutter=(s >> 16) / (s & 0xffff) if s else None,
                        iso=x.get('iso') or 100, tier=f[0].get('tier') or d.get('tier') or 'base', ms=e['unix_ms'],
                        files=[v['name'] for v in f]))
    return out


def base(folder):
    """ordinal -> the last complete base group (four shots at the longest shutter of its tier)."""
    o = {}
    for g in groups(folder):
        if g['tier'] == 'base' and len(g['files']) == 4:
            o[g['ordinal']] = g
    return o


def shifted(a, dy, dx, fill):
    """b[y, x] = a[y + dy, x + dx], fill outside."""
    b = np.full_like(a, fill)
    ys, xs = slice(max(0, -dy), H - max(0, dy)), slice(max(0, -dx), W - max(0, dx))
    b[ys, xs] = a[max(0, dy):H - max(0, -dy), max(0, dx):W - max(0, -dx)]
    return b


RB = [(2, 0), (-2, 0), (0, 2), (0, -2), (2, 2), (2, -2), (-2, 2), (-2, -2)]
GR = [(1, 1), (1, -1), (-1, 1), (-1, -1), (2, 0), (-2, 0), (0, 2), (0, -2)]


def lone(a, iso=100, k=K):
    """Sites over their eight nearest same-colour sites' largest by more than k sigma of the model at that level."""
    p = np.zeros((H, W), np.int16)
    for off, green in ((RB, False), (GR, True)):
        m = np.full((H, W), -32768, np.int16)
        for dy, dx in off:
            np.maximum(m, shifted(a, dy, dx, -32768), out=m)
        for y in (0, 1):
            for x in (0, 1):
                if (x + y == 1) == green:
                    p[y::2, x::2] = m[y::2, x::2]
    e = a.astype(np.int32) - p
    q = e > k * sigma(np.float32(0), iso)                       # a cheap first pass, then the level's own sigma
    q[:8] = q[-8:] = False
    q[:, :8] = q[:, -8:] = False
    y, x = np.nonzero(q)
    keep = e[y, x] > k * sigma(p[y, x].astype(np.float32), iso)
    return y[keep], x[keep], p[y, x][keep]


def specks(members, iso=100, k=K, witness=WITNESS, gains=None):
    """One four-shot group. -> rows (member, x, y, value, over the largest neighbour, median of the eight, largest
    witness share, near clipping) of every lone site; a speck is one with share under `witness` and not near clipping."""
    out = []
    for m, a in enumerate(members):
        y, x, nb = lone(a, iso, k)
        if not len(y):
            continue
        g = (x + y) & 1 == 1
        eight = np.empty((8, len(y)), np.int16)
        for i in range(8):
            dy = np.where(g, GR[i][0], RB[i][0]); dx = np.where(g, GR[i][1], RB[i][1])
            eight[i] = a[y + dy, x + dx]
        med = np.median(eight, 0)
        v = a[y, x].astype(np.float32)
        c = (x & 1) + (y & 1)
        near = np.zeros(len(y), bool)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dy or dx:
                    near |= a[y + dy, x + dx] >= CLIP
        best = np.full(len(y), -1e9, np.float32)
        for n, b in enumerate(members):
            if n == m:
                continue
            oy, ox = SEQ[m][0] - SEQ[n][0], SEQ[m][1] - SEQ[n][1]   # member n sees the point at q + s_m - s_n
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    yy, xx = y + oy + dy, x + ox + dx
                    s = b[yy, xx]
                    near |= s >= CLIP
                    same = ((xx & 1) + (yy & 1)) == c
                    w = s * (1.0 if gains is None else gains[m] / gains[n])
                    best = np.where(same & (w > best), w, best)
        share = (best - med) / (v - med)
        out.append(np.c_[np.full(len(y), m), x, y, v, v - nb, med, share, near].astype(np.float32))
    return np.concatenate(out) if out else np.zeros((0, 8), np.float32)


def taken(r, witness=WITNESS):
    return r[(r[:, 6] < witness) & (r[:, 7] == 0)]
