"""Lane frame-blur: per-frame measures for the smear detector, on the reviewer's measure.

  python fb_measure.py <codec exe> <out.jsonl.gz> <tag>=<stack folder> [...]
  python fb_measure.py --plant <codec exe> <out.jsonl.gz> <plants.json>

Read only: each `frame-NNNNNN.ARW.straw` is restored by `strehl-raw-archive restore` into a private temporary folder
in this lane's scratch, read with rawpy and deleted. The reviewer's functions are imported unchanged from
`reviews/restore-gear/frames.py`: `green_plane` (one green site parity, black subtracted; or the full-resolution
green with red and blue sites filled), `tiles` (s_mid, s_hi, dir on 256 px tiles of the half-resolution plane),
`fine_tiles` (full-resolution rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 on 512 px tiles), `frame_map`.

Added here, per frame, on the same tile grids:
- `sec`: half-resolution plane, 256 px tiles, band H 0.15-0.45 cycles per plane pixel, power over the tile's mean
  squared in four orientation sectors of the frequency plane, each 45 degrees wide, centred on the fx axis (detail
  that varies along x), 45 degrees, the fy axis (detail that varies along y) and 135 degrees. A smear along y lowers
  the third first.
- `secf`: the full-resolution green, 512 px tiles, band F 0.15-0.35 cycles per pixel, the same four sectors.
- `clip`: per 256 px tile, the share of the tile's green sites at or above 0.98 of (white - black).
- `level`, `t_ms`, ordinal, member, group, focus as the reviewer's frame map.

With FB_HALF=1 in the environment, only the half-resolution measures are taken (`fine` and `secf` empty).

Plants (`--plant`): a list of {tag, folder, frame, lengths, kind}. The RAW is restored once; for each length L (full
photosites, along y) every 2x2 colour phase of the mosaic is convolved along its rows' axis by a kernel of L / 2
plane pixels (box, or `arcsine` for a sine vibration of that peak-to-peak), and the noise the blur removed is put
back: white noise shaped along y by sqrt(1 - |K(fy)|^2), scaled to the A7CR ISO 100 model's sigma (0.404 DN/e:
variance 0.404 s + 1.78 DN^2), so the plant neither removes noise nor adds any where the smear removed none. The reviewer's green_plane then reads the planted mosaic (rawpy is replaced by a stand-in that
serves the planted array), so the measure is the same code path as for real frames.
"""
import gzip
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'restore-gear'))
import frames  # noqa: E402  (the reviewer's measure, unchanged)

TMP = pathlib.Path('C:/strehl-scratch/impl/frame-blur/tmp')
T = frames.T
f1 = np.fft.fftfreq(T)
FX, FY = np.meshgrid(f1, f1)
FR = np.hypot(FX, FY)
ANG = np.degrees(np.arctan2(FY, FX)) % 180.0
HBAND = (FR >= 0.15) & (FR < 0.45)


def sectors(ang, band):
    out = []
    for c in (0.0, 45.0, 90.0, 135.0):
        d = np.abs((ang - c + 90.0) % 180.0 - 90.0)
        out.append(band & (d < 22.5))
    return out


SEC = sectors(ANG, HBAND)
TF = frames.TF
ff = np.fft.fftfreq(TF)
FXF, FYF = np.meshgrid(ff, ff)
FRF = np.hypot(FXF, FYF)
ANGF = np.degrees(np.arctan2(FYF, FXF)) % 180.0
SECF = sectors(ANGF, (FRF >= 0.15) & (FRF < 0.35))


def sec_tiles(g):
    h, w = g.shape
    out = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            t = g[y:y + T, x:x + T]
            m = float(t.mean())
            f = np.abs(np.fft.fft2((t - m) * frames.HANN)) ** 2
            d = max(m, 1.0) ** 2
            out.append([float(f[k].sum() / d) for k in SEC])
    return out


def secf_tiles(gf):
    h, w = gf.shape[0] // 2, gf.shape[1] // 2
    out = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            t = gf[2 * y:2 * y + TF, 2 * x:2 * x + TF]
            m = float(t.mean())
            f = np.abs(np.fft.fft2((t - m) * frames.HANNF)) ** 2
            d = max(m, 1.0) ** 2
            out.append([float(f[k].sum() / d) for k in SECF])
    return out


def clip_tiles(g, top):
    h, w = g.shape
    out = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            out.append(float((g[y:y + T, x:x + T] >= top).mean()))
    return out


def measure(path):
    with rawpy.imread(str(path)) as r:
        white = float(r.white_level)
        black = float(np.mean(r.black_level_per_channel))
    g = frames.green_plane(path)
    mid, hi, dr = frames.tiles(g)
    if os.environ.get('FB_HALF') == '1':
        # half-resolution measures only (the detector's), for series that are not stacks
        return dict(s_mid=mid, s_hi=hi, dir=dr, fine=[], sec=sec_tiles(g), secf=[],
                    clip=clip_tiles(g, 0.98 * (white - black)), level=float(np.median(g)))
    gf = frames.green_plane(path, full=True)
    return dict(s_mid=mid, s_hi=hi, dir=dr, fine=frames.fine_tiles(gf), sec=sec_tiles(g), secf=secf_tiles(gf),
                clip=clip_tiles(g, 0.98 * (white - black)), level=float(np.median(g)))


def restore(codec, path, td):
    out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-300:])
    return next(pathlib.Path(td).glob('*.ARW'))


def work(args):
    codec, path, idx = args
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        arw = restore(codec, path, td)
        r = measure(arw)
        arw.unlink()
    return idx, r


# ---- plants ----

def kernel(length_plane, kind):
    """A smear of `length_plane` plane pixels (peak to peak), sampled at 1/64 pixel and binned to whole pixels."""
    if length_plane <= 0:
        return np.array([1.0])
    n = 64
    half = length_plane / 2.0
    if kind == 'arcsine':
        ph = (np.arange(4096) + 0.5) / 4096 * np.pi
        pos = half * np.cos(ph)
    else:
        pos = np.linspace(-half, half, int(max(2, length_plane * n)) + 1)
    r = int(np.ceil(half + 1))
    k = np.zeros(2 * r + 1)
    # linear split between neighbouring whole pixels
    for p in pos:
        i = int(np.floor(p))
        a = p - i
        k[i + r] += 1 - a
        k[i + 1 + r] += a
    return k / k.sum()


class _Fake:
    def __init__(self, raw, pat, desc, black):
        self.raw_image_visible = raw
        self.raw_pattern = pat
        self.color_desc = desc
        self.black_level_per_channel = black

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _FakeRawpy:
    def __init__(self, fake):
        self.fake = fake

    def imread(self, _):
        return self.fake


def plant_one(args):
    codec, path, lengths, kind, seed = args
    rng = np.random.default_rng(seed)
    res = []
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        arw = restore(codec, path, td)
        with rawpy.imread(str(arw)) as r:
            raw = r.raw_image_visible.copy()
            pat = r.raw_pattern.copy()
            desc = r.color_desc
            blk = list(r.black_level_per_channel)
            white = float(r.white_level)
        arw.unlink()
    black = float(np.mean(blk))
    real = frames.rawpy
    try:
        for L in lengths:
            k = kernel(L / 2.0, kind)
            p = raw.astype(np.float64)
            for dy in range(2):
                for dx in range(2):
                    ph = p[dy::2, dx::2]
                    if len(k) > 1:
                        pad = len(k) // 2
                        q = np.pad(ph, ((pad, pad), (0, 0)), mode='edge')
                        sm = np.zeros_like(ph)
                        for i, c in enumerate(k):
                            sm += c * q[i:i + ph.shape[0]]
                        s = np.maximum(sm - black, 0.0)
                        # the noise the blur removed, put back with its own spectrum: white noise shaped along y
                        # by sqrt(1 - |K(fy)|^2) (unit variance where nothing was removed), scaled to the model's
                        # sigma at each site. (The first version added white noise of variance (1 - sum k^2): that
                        # also added noise at fy = 0, where a smear along y removes none, and raised the planted
                        # member's x-sector power above its group's.)
                        n = ph.shape[0]
                        kk = np.zeros(n)
                        kk[:len(k)] = k
                        kk = np.roll(kk, -(len(k) // 2))
                        shape = np.sqrt(np.maximum(0.0, 1.0 - np.abs(np.fft.fft(kk)) ** 2))
                        w = rng.standard_normal(sm.shape)
                        eta = np.fft.ifft(np.fft.fft(w, axis=0) * shape[:, None], axis=0).real
                        sm = sm + eta * np.sqrt(0.404 * s + 1.78)
                        p[dy::2, dx::2] = sm
            planted = np.clip(np.rint(p), 0, 65535).astype(np.uint16)
            frames.rawpy = _FakeRawpy(_Fake(planted, pat, desc, blk))
            g = frames.green_plane('planted')
            gf = frames.green_plane('planted', full=True)
            frames.rawpy = real
            mid, hi, dr = frames.tiles(g)
            res.append(dict(length=L, kind=kind, s_mid=mid, s_hi=hi, dir=dr, fine=frames.fine_tiles(gf),
                            sec=sec_tiles(g), secf=secf_tiles(gf), clip=clip_tiles(g, 0.98 * (white - black)),
                            level=float(np.median(g))))
    finally:
        frames.rawpy = real
    return str(path), res


def main_frames(codec, outp, specs):
    """`specs`: <tag>=<folder> arguments, or @<file> with one `<tag>\t<folder>` a line."""
    TMP.mkdir(parents=True, exist_ok=True)
    pairs = []
    for spec in specs:
        if spec.startswith('@'):
            for line in pathlib.Path(spec[1:]).read_text().splitlines():
                if line.strip():
                    # optional third field: a comma list of frame file names to measure (others skipped)
                    pairs.append(line.split('\t', 2))
        else:
            pairs.append(spec.split('=', 1))
    meta = []
    for item in pairs:
        tag, folder = item[0], pathlib.Path(item[1])
        only = set(item[2].split(',')) if len(item) > 2 and item[2].strip() else None
        fr = sorted(folder.glob('frame-*.ARW.straw'))
        fmap = frames.frame_map(folder)
        assert len(fmap) == len(fr), (folder, len(fmap), len(fr))
        mo = int(os.environ.get('FB_MAX_ORD', '1000000'))
        # FB_MAX_ORD: only the groups of the first planes (a sample of a long stack)
        meta += [(tag, folder, p, m) for p, m in zip(fr, fmap) if m['ordinal'] < mo and (only is None or p.name in only)]
    with gzip.open(outp, 'wt') as out, ProcessPoolExecutor(max_workers=6) as ex:
        for idx, r in ex.map(work, [(codec, m[2], i) for i, m in enumerate(meta)], chunksize=1):
            tag, folder, p, fm = meta[idx]
            out.write(json.dumps(dict(tag=tag, stack=folder.name, frame=p.name, **fm, **r)) + '\n')
            if (idx + 1) % 20 == 0 or idx + 1 == len(meta):
                print('%d/%d %s' % (idx + 1, len(meta), tag), flush=True)
                out.flush()


def main_plants(codec, outp, plan):
    TMP.mkdir(parents=True, exist_ok=True)
    items = json.loads(pathlib.Path(plan).read_text())
    jobs = [(codec, str(pathlib.Path(it['folder']) / it['frame']), it['lengths'], it.get('kind', 'box'), 1000 + i)
            for i, it in enumerate(items)]
    with gzip.open(outp, 'wt') as out, ProcessPoolExecutor(max_workers=5) as ex:
        for i, (path, res) in enumerate(ex.map(plant_one, jobs)):
            it = items[i]
            for r in res:
                out.write(json.dumps(dict(tag=it['tag'], stack=pathlib.Path(it['folder']).name, frame=it['frame'],
                                          ordinal=it['ordinal'], member=it['member'], group=it['group'], **r)) + '\n')
            print('plant %d/%d' % (i + 1, len(jobs)), flush=True)


if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    import ctypes
    # below-normal priority; the pool's workers inherit it
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    if sys.argv[1] == '--plant':
        main_plants(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main_frames(sys.argv[1], sys.argv[2], sys.argv[3:])
