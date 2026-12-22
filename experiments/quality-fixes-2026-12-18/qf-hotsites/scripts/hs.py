"""qf-hotsites: shared parts. Decode (LibRaw through rawpy, independent of the engine), the journal's groups, the injected
noise model and the same-colour neighbour statistics. Captures are read only; restored files live in scratch."""
import json
import os
import pathlib
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numba as nb
import numpy as np
import rawpy

ROOT = pathlib.Path(r'C:\strehl-scratch\impl\qf-hotsites')
TOOL = str(ROOT / 'bin' / 'strehl-raw-archive.exe')
CAPS = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps')
P1 = CAPS / 'javanica' / 'stack-1797937805213-651'
W, H, X0, Y0, BLACK = 9504, 6336, 32, 20, 512
GAIN100, READ_LOW, READ_HIGH400 = 0.4040, 1.334, 2.2395      # strehl-core profile.rs, A7CR
CLIP = int(0.95 * (15360 - BLACK))
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]                      # (sy, sx): member m's site q sees member 0's site q + s


def sigma(level, iso=100):
    g = GAIN100 * iso / 100
    r = READ_LOW * iso / 100 if iso < 400 else READ_HIGH400 * iso / 400
    return np.sqrt(g * np.maximum(level, 0) + r * r)


def decode(folder, name):
    """One frame's active area, DN over black, int16."""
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
    """The journal's groups in capture order: ordinal, shutter in s, iso, tier, unix_ms, files in member order."""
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


def frames(folder, names, workers=3):
    """Decoded frames in order, `workers` ahead at most."""
    with ThreadPoolExecutor(workers) as ex:
        q, it = [], iter(names)
        for n in it:
            q.append(ex.submit(decode, folder, n))
            if len(q) >= workers + 1:
                yield q.pop(0).result()
        while q:
            yield q.pop(0).result()


@nb.njit(cache=True, inline='always')
def ring(a, y, x, s):
    """The eight nearest same-colour sites, sorted, into s."""
    if (x + y) & 1:
        s[0] = a[y - 1, x - 1]; s[1] = a[y - 1, x + 1]; s[2] = a[y + 1, x - 1]; s[3] = a[y + 1, x + 1]
        s[4] = a[y - 2, x]; s[5] = a[y + 2, x]; s[6] = a[y, x - 2]; s[7] = a[y, x + 2]
    else:
        s[0] = a[y - 2, x - 2]; s[1] = a[y - 2, x]; s[2] = a[y - 2, x + 2]; s[3] = a[y, x - 2]
        s[4] = a[y, x + 2]; s[5] = a[y + 2, x - 2]; s[6] = a[y + 2, x]; s[7] = a[y + 2, x + 2]
    for i in range(1, 8):
        v = s[i]
        j = i
        while j > 0 and s[j - 1] > v:
            s[j] = s[j - 1]
            j -= 1
        s[j] = v


@nb.njit(parallel=True, cache=True)
def over(a, med, top):
    """med = median of the eight (mean of the middle two, truncated); top = the SECOND largest, so that one hot neighbour does
    not hide a hot site (the beetle's red line is two sites two apart, each the other's neighbour)."""
    h, w = a.shape
    for y in nb.prange(h):
        if y < 2 or y >= h - 2:
            med[y] = a[y]
            top[y] = a[y]
            continue
        s = np.empty(8, np.int32)
        for x in range(2, w - 2):
            ring(a, y, x, s)
            med[y, x] = (s[3] + s[4]) // 2
            top[y, x] = s[6]
        for x in (0, 1, w - 2, w - 1):
            med[y, x] = a[y, x]
            top[y, x] = a[y, x]
