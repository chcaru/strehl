"""The columns of a stack, for prototypes only: every plane assembled from its four shots, placed by the render's own map, half size.

    python -B columns.py SUBJECT PART OF      builds planes PART, PART + OF, ... (so that several processes can share the work)

Output, in G:/strehl-work/tb3-stack-space/<subject>/half.u16: planes x 3168 x 4752 x 3, camera colours, code = 48 * sqrt(DN + 16), so
that glints of a million DN and the noise of black fit in 16 bits. This is an aligned volume, which the engine must never make. It
stands in for a stage that would gather inside its own kernel.
"""
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np
import rawpy

W, H = 9504, 6336
ROOT = pathlib.Path('G:/strehl-work/tb3-stack-space')
I = 'C:/strehl-scratch/impl/'
S = {
    'weevil': dict(cap='D:/StrehlCaptures/stack-1795460665629-8651', run=I + 'qf-restack/work/gw', maps='*.warpmap.txt', cover=.9858, master=I + 'restack/glitter-weevil/master.tiff'),
    'dragonfly': dict(cap='D:/StrehlCaptures/stack-1795713444768-14989', run=I + 'qf-restack/work/dfly', maps='*.warpmap.txt', cover=.9872, master=I + 'restack/dragonfly/master.tiff'),
    'scarab': dict(cap='D:/StrehlCaptures/stack-1796516720085-650', run=I + 'qf-restack/work/ggs', maps='*.warpmap.txt', cover=.9907, master=I + 'restack/green-gold-scarab/master.tiff'),
    'sternocera': dict(cap=I + 'rig/caps/sternocera/stack-1798026419110-651', run=I + 'qf-sternocera/stage-c/out/A', maps='../../maps/A.txt', master=I + 'qf-sternocera/stage-c/out/A/master.tiff'),
}
EPS = (-464.6e-6, 0.0, 205.6e-6)                    # the lens's own lateral colour, optics.rs: a7cr-fe100gm-2xtc


def enc(v):
    return np.clip(48 * np.sqrt(np.maximum(v + 16, 0)) + .5, 0, 65535).astype(np.uint16)


def dec(c):
    c = c.astype(np.float32) * (1 / 48)
    return c * c - 16


def read_map(p):
    t = {}
    for x in open(p):
        x = x.split()
        if x and x[0].isdigit() and x[1] == 'placed':
            t[int(x[0])] = [struct.unpack('>d', bytes.fromhex(q))[0] for q in x[2:6]]
    return t


def info(subject):
    s = S[subject]
    run = pathlib.Path(s['run'])
    dj = json.load(open(run / 'result.depth.json'))
    rate = lambda p: float(open(p).read().count('S4-infocus'))      # noqa: E731
    mp = sorted(run.glob(s['maps']) if '*' in s['maps'] else [run / s['maps']], key=rate)[-1]
    g = json.load(open(run / 'result.four-shot-groups.json'))['groups']
    planes = [dict(first=int(q['member1'][-15:-10]) if q['member1'].endswith('.straw') else int(q['member1'][-9:-4]), off=[(0, 0)] + [tuple(m['offset']) for m in q['members']]) for q in g]
    n, rungs = 0, {}
    for x in open(s['cap'] + '/events.jsonl'):
        e = json.loads(x)
        if e['event'] == 'capture_buffered':
            d = e['data']
            k = len(d['response']['files'])
            if d.get('tier') == 'highlight' and k == 4:
                rungs.setdefault(d['ordinal'], []).append((n + 1, d.get('shutter')))
            n += k
    return dict(s, map=read_map(mp), mapfile=str(mp), cover=dj['cover']['k'] if 'cover' in dj else s['cover'], planes=planes, rungs=rungs, n=len(planes))


def raw(cap, i, tmp):
    p = pathlib.Path(cap) / ('frame-%06d.ARW.straw' % i)
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        subprocess.run([str(ROOT / 'strehl-raw-archive.exe'), 'restore', str(p), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(next(pathlib.Path(t).iterdir()))) as r:
            v = r.raw_image_visible.copy()
    return v[20:20 + H, 32:32 + W]                          # the crop the file declares, which is the engine's active area


def assemble(cap, first, off, tmp):
    """Full RGB on member 1's grid: every colour at every place was measured by one of the four shots."""
    out, cnt = np.zeros((H, W, 3), np.float32), np.zeros((2, 2, 3), np.float32)
    for m, (ox, oy) in enumerate(off):
        v = raw(cap, first + m, tmp).astype(np.float32) - 512
        v = cv2.copyMakeBorder(v, 2, 2, 2, 2, cv2.BORDER_REFLECT_101)
        for sy in (0, 1):
            for sx in (0, 1):
                a, b = (sx + ox) & 1, (sy + oy) & 1
                c = 0 if (a, b) == (0, 0) else 2 if (a, b) == (1, 1) else 1
                out[sy::2, sx::2, c] += v[2 + sy + oy:2 + oy + H, 2 + sx + ox:2 + ox + W][::2, ::2]
                cnt[sy, sx, c] += 1
    for sy in (0, 1):
        for sx in (0, 1):
            out[sy::2, sx::2] /= cnt[sy, sx]
    return out


def place(v, t, k, extra=None):
    """Pull a plane onto the picture's grid (p' = a p + b about the centre), then bin 2 x 2. `extra`: a 2 x 3 map applied first (a bend)."""
    ar, ai, br, bi = t
    c = np.array([(W - 1) / 2, (H - 1) / 2])
    out = np.empty((H // 2, W // 2, 3), np.float32)
    for i in range(3):
        s = k * (1 + EPS[i])
        m = s * np.array([[ar, -ai], [ai, ar]])
        o = c - m @ c + 2 * np.array([br, bi])
        f = cv2.warpAffine(v[..., i], np.column_stack([m, o]), (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        out[..., i] = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    return out


def plane(q, z, tmp, cache):
    """One plane, placed, with its short exposures where the long one is near its limit."""
    p = q['planes'][z]
    v = place(assemble(q['cap'], p['first'], p['off'], tmp), q['map'][z], q['cover'])
    if not q['rungs']:
        return v
    near = min(q['rungs'], key=lambda o: abs(o - z))
    if cache.get('z') != near:
        cache.update(z=near, r=[place(assemble(q['cap'], f, q['planes'][near]['off'], tmp), q['map'][near], q['cover']) for f, _ in q['rungs'][near]])
    lim = 14848 * .55
    r = cache['r']
    ok = lambda a, b: (a[..., 1] > .15 * 14848) & (a[..., 1] < .5 * 14848) & (b[..., 1] > 40)      # noqa: E731
    for i in range(len(r) - 1, -1, -1):
        lo = v if i == 0 else r[i - 1]
        w = ok(lo, r[i])
        g = float(np.median(lo[..., 1][w] / r[i][..., 1][w])) if w.sum() > 200 else cache.setdefault('g%d' % i, 8.0)
        cache['g%d' % i] = g
        m = np.clip((cv2.dilate(lo.max(-1), np.ones((3, 3))) - lim) / (.2 * 14848), 0, 1)[..., None]
        lo += (r[i] * g - lo) * m
    return v


if __name__ == '__main__':
    subject, part, of = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    cv2.setNumThreads(int(os.environ.get('CV', 2)))
    q = info(subject)
    d = ROOT / subject
    d.mkdir(parents=True, exist_ok=True)
    f = d / 'half.u16'
    size = H // 2 * (W // 2) * 6
    f.touch()
    cache = {}
    for z in range(part, q['n'], of) if len(sys.argv) < 5 else map(int, sys.argv[4].split(',')):
        t = time.time()
        if z not in q['map'] or (d / 'done').is_dir() and (d / 'done' / str(z)).exists():
            continue
        with open(f, 'r+b') as h:
            h.seek(z * size)
            h.write(enc(plane(q, z, d, cache)).tobytes())
        (d / 'done').mkdir(exist_ok=True)
        (d / 'done' / str(z)).write_text('')
        print(subject, z, 'of', q['n'], '%.1f s' % (time.time() - t), {k: round(v, 3) for k, v in cache.items() if k[0] == 'g'}, flush=True)
