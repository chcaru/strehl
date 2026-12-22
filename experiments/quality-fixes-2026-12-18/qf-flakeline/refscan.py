"""Copied from the reviewer's refscan.py (lane qf-review-flakeline); only the folders and the map's path differ.

Reviewer's whole-frame reference from the raws, independent of the engine's fusion, fold and restoration.

    python refscan.py <out folder> <capture> <tag of the default render> [<x>,<y> ...]        (under the lock)

The map and the grid's scale come from that render's own folder (the map the render chose).

One shot (member 1) of every plane that has a highlight group is read in every exposure it has. Per quad: the base
exposure where its largest sample is under 0.72 of the pin, else the longest short exposure whose largest sample is
(the shortest takes the rest), each short exposure scaled by a ratio measured here, on this plane, from quads where
both exposures are well lit. The planes are laid on the picture's grid at half size by the map. At each point the
plane with the most fine detail (Laplacian-of-Gaussian energy, pooled) gives the light: `ref` pools over sigma 2.5
half pixels, `ref6` over sigma 6. `refc`, `refc6`: the same with the detail over the light (contrast squared), which does
not favour bright blur over dim detail in focus; the first run on the dragonfly showed that `ref` does. For every x, y
given, the planes themselves in a 360 px window round it (cube-<x>-<y>.npy). Also kept: the largest and smallest light over the planes, the chosen plane, the
base exposure's largest light (what decides replacement).
"""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import rawpy

SCR = pathlib.Path('C:/strehl-scratch/impl/qf-glintsquares/flakes')
TOOL = str(SCR / 'strehl-raw-archive.exe')
SW, SH, PIN = 9504, 6336, 15872.0
cv2.setNumThreads(4)


def code_seconds(c):
    return (c >> 16) / (c & 0xffff)


def quads(path):
    """R, G, B planes at quad resolution, DN over black, and the quad's largest sample."""
    with tempfile.TemporaryDirectory(dir=SCR / 'local') as t:
        subprocess.run([TOOL, 'restore', str(path) + '.straw', '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / path.name)) as r:
            a = r.raw_image[20:20 + SH, 32:32 + SW].astype(np.float32).copy()
    a -= 512
    r, g1, g2, b = a[0::2, 0::2], a[0::2, 1::2], a[1::2, 0::2], a[1::2, 1::2]
    return np.stack([r, (g1 + g2) / 2, b]), np.maximum.reduce([r, g1, g2, b])


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def chosen_map(tag):
    return SCR / 'maps' / (tag + '.txt')


def unused(tag):
    maps = {p: p.read_text(encoding='utf-8') for p in (SCR / 'work' / tag / 'cache').rglob('*.warpmap.txt')}
    pick = [p for p, t in maps.items() if 'in-focus map chosen' in t] or [p for p, t in maps.items() if 'strategy S4' not in t]
    assert len(pick) == 1, list(maps)
    return pick[0]


def main(out, cap, tag, *wins):
    wins = [tuple(int(v) // 2 for v in q.split(',')) for q in wins]
    cubes = {q: [] for q in wins}
    mp, depth = chosen_map(tag), SCR / 'runs' / tag / 'result.depth.json'
    print('map', mp)
    out, cap = pathlib.Path(out), pathlib.Path(cap)
    out.mkdir(parents=True, exist_ok=True)
    (SCR / 'local').mkdir(exist_ok=True)
    d = json.load(open(depth))
    K = d['cover']['k'] if isinstance(d.get('cover'), dict) else 1.0
    index = {n.replace('.straw', ''): i for i, n in enumerate(d['frames'])}
    w = placements(mp)
    base, short = {}, {}
    for s in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] != 'capture_buffered':
            continue
        q = e['data']
        f = [x['name'] for x in q['response']['files']]
        if (q.get('tier') or 'base') == 'base':
            if f[0] in index:
                base[q['ordinal']] = f[0]
        else:
            short.setdefault(q['ordinal'], {})[code_seconds(q['exposure']['shutter'])] = f[0]
    planes = [p for p in sorted(base) if p in short and index[base[p]] in w]
    print('planes', len(planes), 'exposures', sorted({len(short[p]) for p in planes}), 'K', K, flush=True)

    ys, xs = np.mgrid[0:SH // 2, 0:SW // 2].astype(np.float32)
    X = (2 * xs + 0.5 + 0.5 - SW / 2) * K
    Y = (2 * ys + 0.5 + 0.5 - SH / 2) * K
    del xs, ys
    H, W = SH // 2, SW // 2
    best = np.full((H, W), -1, np.float32)
    best6 = best.copy()
    ref = np.zeros((3, H, W), np.float32)
    ref6 = np.zeros((H, W), np.float32)
    idx = np.full((H, W), -1, np.int16)
    cbest, cbest6 = best.copy(), best.copy()
    refc, refc6, cidx = np.zeros((3, H, W), np.float32), np.zeros((3, H, W), np.float32), idx.copy()
    top = np.zeros((H, W), np.float32)
    low = np.full((H, W), 9e9, np.float32)
    trig = np.zeros((H, W), np.float32)

    def load(p):
        return p, quads(cap / base[p]), [(s, quads(cap / f)) for s, f in sorted(short[p].items(), reverse=True)]

    ratios = []
    with ThreadPoolExecutor(3) as ex:
        for lo in range(0, len(planes), 3):
            for p, (b, bm), sh in ex.map(load, planes[lo:lo + 3]):
                light, k, line = b.copy(), 1.0, []
                use = bm > 0.72 * PIN
                prev, prevm = b, bm
                for j, (sec, (s, sm)) in enumerate(sh):
                    ok = (prevm < 0.6 * PIN) & (prev[1] > 0.12 * PIN) & (s[1] > 40)
                    r = float(prev[1][ok].sum() / s[1][ok].sum()) if ok.sum() > 300 else float('nan')
                    line.append('%.3f(%d)' % (r, ok.sum()))
                    k *= r
                    for c in range(3):
                        light[c][use] = s[c][use] * k
                    use = use & (sm > 0.72 * PIN)
                    prev, prevm = s, sm
                ratios.append(line)
                a, i, bx, by = w[index[base[p]]]
                sx = a * X - i * Y + 2 * bx + SW / 2 - 0.5
                sy = i * X + a * Y + 2 * by + SH / 2 - 0.5
                g = np.empty((3, H, W), np.float32)
                for c, o in enumerate((0.0, 0.5, 1.0)):
                    g[c] = cv2.remap(light[c] / PIN, ((sx - o) / 2).astype(np.float32), ((sy - o) / 2).astype(np.float32),
                                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                m = cv2.remap(bm / PIN, ((sx - 0.5) / 2).astype(np.float32), ((sy - 0.5) / 2).astype(np.float32),
                              cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                lap = cv2.GaussianBlur(g[1], (0, 0), 0.8) - cv2.GaussianBlur(g[1], (0, 0), 1.8)
                e = lap * lap
                e25, e6 = cv2.GaussianBlur(e, (0, 0), 2.5), cv2.GaussianBlur(e, (0, 0), 6)
                t = e25 > best
                best[t] = e25[t]
                idx[t] = p
                for c in range(3):
                    ref[c][t] = g[c][t]
                t = e6 > best6
                best6[t] = e6[t]
                ref6[t] = g[1][t]
                for s, bb, rr in ((2.5, cbest, refc), (6, cbest6, refc6)):
                    c2 = (e25 if s == 2.5 else e6) / (cv2.GaussianBlur(g[1], (0, 0), s) ** 2 + 0.01 ** 2)
                    t = c2 > bb
                    bb[t] = c2[t]
                    for c in range(3):
                        rr[c][t] = g[c][t]
                    if s == 2.5:
                        cidx[t] = p
                for (x, y), q in cubes.items():
                    q.append(g[:, max(y - 90, 0):y + 90, max(x - 90, 0):x + 90].astype(np.float32))
                gs = cv2.GaussianBlur(g[1], (0, 0), 1.5)
                np.maximum(top, gs, out=top)
                np.minimum(low, gs, out=low)
                np.maximum(trig, m, out=trig)
                print('plane', p, 'ratios', line, flush=True)
    for n, v in dict(ref=ref, ref6=ref6, idx=idx, top=top, low=low, trig=trig, energy=best, refc=refc, refc6=refc6, cidx=cidx, contrast=cbest).items():
        np.save(out / (n + '.npy'), v)
    for (x, y), q in cubes.items():
        np.save(out / ('cube-%d-%d.npy' % (2 * x, 2 * y)), np.stack(q))
    np.save(out / 'planes.npy', planes)
    print('done')


if __name__ == '__main__':
    main(*sys.argv[1:])
