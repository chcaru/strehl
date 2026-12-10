"""Long-base test analysis (lb.py's arms): per pair of single RAWs (long L, short S = L/4 nominal), green
photosites only, black from the RAW's metadata:

  shift      S against L, phase correlation on the half-resolution green (px of that grid); S is resampled
             onto L by it before anything below
  k          median of L/S over 4x4 cells of half-res green with L < 0.45 pin and S > 40 DN (the gate's
             "well exposed in both" in spirit, not its code)
  handover   median of S*k/L where L is 0.50-0.75 of the pin and nothing within 2 px is over 0.75
             (the gate's definition, highlight-fusion.rs; limit 1 +- 0.03)
  curve      median L/S / k by L level bin: a constant offset in L bends it up at low levels, a
             compressed response bends it down at high levels
  ob         mean of the optical-black margin minus the metadata black, per frame
  level      median S and median L over the frame (lamp stability between shots)

  python analyse.py <lb.json> <out.json>
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy
from scipy import ndimage

RAWDIR = pathlib.Path('C:/strehl-scratch/sw/rig3/raw')
ARCHIVE = str(pathlib.Path.home() / 'AppData/Local/StrehlCaptureReceiver/strehl-raw-archive.exe')


def shutters_of(folder):
    """Each RAW's commanded shutter code, from the capture's events.jsonl."""
    out = {}
    for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8'):
        d = json.loads(line).get('data') or {}
        for f in (d.get('response') or {}).get('files') or []:
            out[f['name']] = (d.get('exposure') or {}).get('shutter')
    return out


BINS = [0.01, 0.03, 0.06, 0.12, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 0.9]


def load(path):
    with rawpy.imread(str(path)) as r:
        vis = r.raw_image_visible.astype(np.float32).copy()
        full = r.raw_image.astype(np.float32).copy()
        colors = r.raw_colors_visible.copy()
        black = np.array(r.black_level_per_channel, dtype=np.float32)
        white = float(r.white_level)
        top, left = r.sizes.top_margin, r.sizes.left_margin
        desc = [chr(c) for c in r.color_desc]
    # green photosites: colour index whose description is G (two of the four)
    gidx = [i for i, d in enumerate(desc) if d == 'G']
    b = black[colors]
    x = vis - b
    # optical black: the full array's left/top margin beyond the visible area
    ob = []
    if left > 8:
        ob.append(full[:, 2:left - 2])
    if top > 8:
        ob.append(full[2:top - 2, :])
    obm = float(np.mean(np.concatenate([o.ravel() for o in ob]))) - float(black.mean()) if ob else None
    # half-res green: mean of the two greens in each 2x2 block
    h, w = (x.shape[0] // 2) * 2, (x.shape[1] // 2) * 2
    g = np.zeros((h // 2, w // 2), np.float32)
    n = 0
    for dy in (0, 1):
        for dx in (0, 1):
            if colors[dy, dx] in gidx:
                g += x[dy:h:2, dx:w:2]
                n += 1
    g /= n
    rawmax = float(vis.max())
    pin = min(white, rawmax) - float(black.mean())
    return g, pin, obm, white, rawmax


def shift_of(a, b):
    """b's shift against a (phase correlation, parabolic subpixel), on the centre 2048 px."""
    cy, cx = a.shape[0] // 2, a.shape[1] // 2
    s = 1024
    A = a[cy - s:cy + s, cx - s:cx + s]
    B = b[cy - s:cy + s, cx - s:cx + s]
    A = (A - A.mean()) / (A.std() + 1e-6)
    B = (B - B.mean()) / (B.std() + 1e-6)
    F = np.fft.fft2(A) * np.conj(np.fft.fft2(B))
    c = np.real(np.fft.ifft2(F / (np.abs(F) + 1e-9)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def sub(cm, c0, cp):
        d = cm - 2 * c0 + cp
        return 0.0 if d == 0 else 0.5 * (cm - cp) / d
    dy = iy + sub(c[(iy - 1) % c.shape[0], ix], c[iy, ix], c[(iy + 1) % c.shape[0], ix])
    dx = ix + sub(c[iy, (ix - 1) % c.shape[1]], c[iy, ix], c[iy, (ix + 1) % c.shape[1]])
    if dy > c.shape[0] / 2:
        dy -= c.shape[0]
    if dx > c.shape[1] / 2:
        dx -= c.shape[1]
    return float(dy), float(dx)  # roll b by (dy, dx) to match a


def pair(L, S):
    gl, pin, obl, white, maxl = L
    gs, _, obs, _, maxs = S
    dy, dx = shift_of(gl, gs)
    gs2 = ndimage.shift(gs, (dy, dx), order=1, mode='nearest')
    # cells
    ch, cw = gl.shape[0] // 4, gl.shape[1] // 4
    cl = gl[:ch * 4, :cw * 4].reshape(ch, 4, cw, 4)
    cs = gs2[:ch * 4, :cw * 4].reshape(ch, 4, cw, 4)
    ok = (cl.max(axis=(1, 3)) < 0.45 * pin) & (cs.mean(axis=(1, 3)) > 40)
    k = float(np.median(cl.mean(axis=(1, 3))[ok] / cs.mean(axis=(1, 3))[ok]))
    # hand-over
    near = ndimage.maximum_filter(gl, size=5)
    m = (gl >= 0.5 * pin) & (gl <= 0.75 * pin) & (near <= 0.75 * pin)
    ho = gs2[m] * k / gl[m]
    q = np.percentile(ho, [25, 50, 75]) if m.sum() > 50 else [np.nan] * 3
    # curve, guarded like the hand-over (nothing near over 0.9)
    near9 = ndimage.maximum_filter(gl, size=5) <= 0.9 * pin
    curve = []
    for a, b in zip(BINS[:-1], BINS[1:]):
        mm = (gl >= a * pin) & (gl < b * pin) & near9 & (gs2 > 5)
        curve.append(None if mm.sum() < 200 else round(float(np.median(gl[mm] / gs2[mm]) / k), 4))
    return {'shift_px': [round(dy, 3), round(dx, 3)], 'k': round(k, 4), 'cells': int(ok.sum()),
            'handover': round(float(q[1]), 4), 'handover_spread': round(float(0.7413 * (q[2] - q[0])), 4),
            'handover_sites': int(m.sum()), 'curve': curve, 'pin': pin, 'white': white,
            'rawmax_L': maxl, 'rawmax_S': maxs, 'ob_L': obl, 'ob_S': obs,
            'median_L': float(np.median(gl)), 'median_S': float(np.median(gs))}


def main():
    rec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = {'bins': BINS, 'arms': {}}
    for tag, r in rec['arms'].items():
        # The capture keeps archives (.ARW.straw); restore copies into scratch, never into the capture.
        raw = RAWDIR / tag
        if not raw.exists():
            raw.mkdir(parents=True)
            subprocess.run([ARCHIVE, 'restore', r['folder'], '--output-dir', str(raw)], check=True,
                           capture_output=True)
        files = sorted(raw.glob('*.ARW'))
        assert len(files) == len(r['codes']), (tag, len(files), len(r['codes']))
        shut = shutters_of(r['folder'])
        assert [shut[f.name] for f in files] == r['codes'], (tag, [shut[f.name] for f in files], r['codes'])
        frames = [load(f) for f in files]
        res = []
        for i in range(0, len(frames), 2):
            p = pair(frames[i], frames[i + 1])
            p['files'] = [files[i].name, files[i + 1].name]
            res.append(p)
            print(tag, i // 2, 'shift', p['shift_px'], 'k %.4f' % p['k'], 'handover %.4f (%d sites, spread %.3f)' % (
                p['handover'], p['handover_sites'], p['handover_spread']), 'ob L/S', p['ob_L'], p['ob_S'],
                'med L/S %.1f/%.1f' % (p['median_L'], p['median_S']), flush=True)
            print('   curve', p['curve'], flush=True)
        out['arms'][tag] = {'iso': r['iso'], 'position': r['position'], 'lamp': r['lamp'], 'seconds': r['seconds'], 'pairs': res}
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
