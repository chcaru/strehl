"""Review of lane restore-gear, beetle pass: every RAW of the four beetle stacks, measured from the RAW itself.

  python frames.py <codec exe> <out.jsonl> <stack folder> [<stack folder> ...]

Read only: each `frame-NNNNNN.ARW.straw` is restored by `strehl-raw-archive restore` into a private temporary
folder outside the capture, read with rawpy (`raw_image_visible` copied inside the context), and deleted.

Per frame, on one green site parity (a half-resolution plane, black subtracted), a grid of 256 px tiles:
- `s_mid`, `s_hi`: windowed power in 0.06-0.15 and 0.15-0.30 cycles per plane pixel over the tile's mean squared
  (exposure-free), per tile;
- `dir`: in 0.06-0.20, the power within 22.5 degrees of the x axis over that within 22.5 degrees of the y axis
  (a one-axis blur lowers one of them);
- `shift`: phase correlation of the central 1024 px against the first frame of the stack (whole-stack drift) and
  against the first member of its own group, sub-pixel by a parabola, in plane pixels.
Frames map to groups through `events.jsonl` (`capture_buffered`, in order; retakes are extra groups).
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy

T = 256
f1 = np.fft.fftfreq(T)
FX, FY = np.meshgrid(f1, f1)
FR = np.hypot(FX, FY)
HANN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
MID = (FR >= 0.06) & (FR < 0.15)
HI = (FR >= 0.15) & (FR < 0.30)
DIRB = (FR >= 0.06) & (FR < 0.20)
ANG = np.degrees(np.arctan2(np.abs(FY), np.abs(FX)))
XAX = DIRB & (ANG <= 22.5)
YAX = DIRB & (ANG >= 67.5)


def green_plane(path, full=False):
    with rawpy.imread(str(path)) as r:
        raw = r.raw_image_visible.copy()
        pat = r.raw_pattern.copy()
        colors = r.color_desc.decode()
        black = float(np.mean(r.black_level_per_channel))
    if full:
        # the frame's whole green lattice at full resolution; red and blue sites filled with the mean of their
        # four green neighbours (the same plain fill for every frame)
        g = raw.astype(np.float32) - black
        isg = np.zeros((2, 2), bool)
        for dy in range(2):
            for dx in range(2):
                isg[dy, dx] = colors[pat[dy, dx]] == 'G'
        mask = np.tile(isg, (g.shape[0] // 2 + 1, g.shape[1] // 2 + 1))[:g.shape[0], :g.shape[1]]
        p = np.pad(g, 1, mode='edge')
        fill = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        return np.where(mask, g, fill)
    # the first green site of the 2x2 pattern
    for dy in range(2):
        for dx in range(2):
            if colors[pat[dy, dx]] == 'G':
                return raw[dy::2, dx::2].astype(np.float32) - black
    raise RuntimeError('no green')


TF = 512
ff = np.fft.fftfreq(TF)
FRF = np.hypot(ff[:, None], ff[None, :])
HANNF = np.outer(np.hanning(TF), np.hanning(TF)).astype(np.float32)
FINE = [(FRF >= lo) & (FRF < hi) for lo, hi in ((0.05, 0.15), (0.15, 0.25), (0.25, 0.35))]


def fine_tiles(gf):
    """Full-resolution green, 512 px tiles on the same grid as `tiles` (twice its coordinates): ring power
    0.05-0.15 / 0.15-0.25 / 0.25-0.35 cycles/px over the tile's mean squared."""
    h, w = gf.shape[0] // 2, gf.shape[1] // 2
    out = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            t = gf[2 * y:2 * y + TF, 2 * x:2 * x + TF]
            m = float(t.mean())
            f = np.abs(np.fft.fft2((t - m) * HANNF)) ** 2
            d = max(m, 1.0) ** 2
            out.append([float(f[k].sum() / d) for k in FINE])
    return out


def tiles(g):
    h, w = g.shape
    ys = range(T, h - 2 * T, T)
    xs = range(T, w - 2 * T, T)
    mid, hi, dr = [], [], []
    for y in ys:
        for x in xs:
            t = g[y:y + T, x:x + T]
            m = float(t.mean())
            f = np.abs(np.fft.fft2((t - m) * HANN)) ** 2
            d = max(m, 1.0) ** 2
            mid.append(float(f[MID].sum() / d))
            hi.append(float(f[HI].sum() / d))
            dr.append(float(f[XAX].sum() / max(f[YAX].sum(), 1e-30)))
    return mid, hi, dr


def centre(g, n=1024):
    h, w = g.shape
    c = g[h // 2 - n // 2:h // 2 + n // 2, w // 2 - n // 2:w // 2 + n // 2]
    c = c - c.mean()
    return c * np.outer(np.hanning(n), np.hanning(n))


def phase_shift(a, b):
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    r = A * np.conj(B)
    r /= np.maximum(np.abs(r), 1e-12)
    c = np.fft.ifft2(r).real
    n = c.shape[0]
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def sub(v0, v1, v2):
        den = v0 - 2 * v1 + v2
        return 0.0 if den == 0 else 0.5 * (v0 - v2) / den
    dy = iy + sub(c[(iy - 1) % n, ix], c[iy, ix], c[(iy + 1) % n, ix])
    dx = ix + sub(c[iy, (ix - 1) % n], c[iy, ix], c[iy, (ix + 1) % n])
    if dy > n / 2:
        dy -= n
    if dx > n / 2:
        dx -= n
    return float(dx), float(dy)


def frame_map(folder):
    rows = []
    for line in (folder / 'events.jsonl').read_text().splitlines():
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        files = d['response']['camera_reply']['files']
        for f in sorted(files, key=lambda f: f['member_index']):
            rows.append(dict(ordinal=d['ordinal'], member=f['member_index'], group=f['group_id'],
                             focus=f.get('focus'), t_ms=e['unix_ms'], member_s=f.get('seconds')))
    return rows


def work(args):
    codec, path, idx = args
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/review-gear/tmp') as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        if out.returncode != 0:
            return idx, None, out.stderr[-300:]
        arw = next(pathlib.Path(td).glob('*.ARW'))
        g = green_plane(arw)
        fine = fine_tiles(green_plane(arw, full=True))
        arw.unlink()
    mid, hi, dr = tiles(g)
    return idx, dict(mid=mid, hi=hi, dir=dr, fine=fine, level=float(np.median(g)),
                     centre=centre(g).astype(np.float32)), None


def main():
    codec, outp = sys.argv[1], pathlib.Path(sys.argv[2])
    pathlib.Path('C:/strehl-scratch/impl/review-gear/tmp').mkdir(parents=True, exist_ok=True)
    with open(outp, 'w') as out:
        for folder in map(pathlib.Path, sys.argv[3:]):
            frames = sorted(folder.glob('frame-*.ARW.straw'))
            fmap = frame_map(folder)
            assert len(fmap) == len(frames), (folder, len(fmap), len(frames))
            res = {}
            with ProcessPoolExecutor(max_workers=6) as ex:
                for idx, r, err in ex.map(work, [(codec, p, i) for i, p in enumerate(frames)]):
                    if err:
                        raise RuntimeError(err)
                    res[idx] = r
                    print('%s %d/%d' % (folder.name, idx + 1, len(frames)), flush=True)
            first = res[0]['centre']
            group_first = {}
            for i, fm in enumerate(fmap):
                key = (fm['ordinal'], fm['group'])
                if fm['member'] == 1:
                    group_first[key] = res[i]['centre']
                r = res[i]
                sx, sy = phase_shift(r['centre'], first)
                gx, gy = phase_shift(r['centre'], group_first[key]) if key in group_first else (np.nan, np.nan)
                row = dict(stack=folder.name, frame=frames[i].name, **fm, level=r['level'],
                           s_mid=r['mid'], s_hi=r['hi'], dir=r['dir'], fine=r['fine'], drift=[sx, sy],
                           in_group=[gx, gy])
                out.write(json.dumps(row) + '\n')
            out.flush()
            del res


if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    main()
