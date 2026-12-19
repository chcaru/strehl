"""Review qf-review-aperture, step 1: tile spectra of rig day 12's aperture series for a coherent estimator.

    python -I rscan.py ref           f/8 round 1: per-tile stats of all 33 frames, the registration crops, candidates
    python -I rscan.py spec [run..]  every run (or those named, e.g. r1-f710): per-tile stats and candidate spectra
    python -I rscan.py units         white-noise transfer of this pipeline per band (for the noise floor only)
    python -I rscan.py decodecheck   rawpy against an independent read of the restored ARW's strip

Differs in kind from the lane's estimator (aperture-closeup.md section 1), which reads POWER: here every detail
number is a CROSS-spectrum between two different frames, kept as complex spectra, so that the analysis
(ran.py) can form coherent transfer ratios through an independent probe frame. Nothing is debiased for noise.

RAW route (AGENTS.md): each .straw restored by this worktree's own release strehl-raw-archive (its `restore`
verifies every original byte) into scratch, read by rawpy with raw_image_visible copied INSIDE the context, cut to
the active area (9504 x 6336, RGGB, black 512 asserted), the restored file deleted at once. Nothing is written
under the capture folder.

Per frame:
- green: the quincunx as measured, red and blue sites filled with the mean of their four green neighbours (one
  fixed linear filter for every frame; it cancels in any ratio of apertures);
- for ALL tiles of the fixed 64 px grid (99 x 148): Hann-weighted mean m, Hann^2-weighted mean m2, green band power
  P_b (radial bands of 0.05 cycles/px inside the quincunx diamond, axis lines left out), red and blue means, and the
  tile's largest raw value;
- an EVEN whole-pixel shift (dy, dx) to f/8 round 1's frame at the same lens position: per candidate tile, the
  cross-correlation of a 128 px window (Hann, mean removed) against f/8 round 1's window there, its integer peak;
  the median over candidates, rounded to even (so the colour pattern keeps its phase). A first version correlated
  the frame's central 2048 px, as the lane did between rounds; across apertures it failed (shifts of 20 to 90 px
  that jumped from frame to frame): the centre holds only out-of-focus blur, whose size changes with the aperture;
- for the CANDIDATE tiles only (chosen from f/8 round 1 alone, rule in `ref`): the complex rfft of the Hann-
  windowed, mean-removed tile taken at the shifted place, green bins 0.02 to 0.5 cycles/px inside the diamond;
  red and blue on their own lattices (32 px tiles), bins 0.02 to 0.25 sensor cycles/px.
Stored in scratch `rscan/` as memmaps (33, candidates, bins) per run.
"""
import json
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
import scipy.fft as sfft

CAP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture')
ARCH = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-aperture/target/release/strehl-raw-archive.exe')
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-aperture')
TMP = SCR / 'tmp-raw'
OUT = SCR / 'rscan'
HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'

T, TC = 64, 32
H, W = 6336, 9504
NY, NX = H // T, W // T
BLACK = 512.0
G_EDGES = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
NPOS = 33
CROP = 1024          # half size of the registration crop


def hann(n):
    w = 0.5 - 0.5 * np.cos(2 * np.pi * (np.arange(n) + 0.5) / n)
    return np.outer(w, w).astype(np.float32)


WG, WC = hann(T), hann(TC)


def rmask(n, scale, lo, hi, diamond):
    """rfft2 bins of an n x n tile: radius in [lo, hi) sensor cycles/px, no axis line, optional quincunx diamond.
    `scale` = sensor px per sample. Returns the flat index into (n, n//2+1), fy, fx (sensor cycles/px)."""
    fy = sfft.fftfreq(n)[:, None] / scale * np.ones((1, n // 2 + 1))
    fx = sfft.rfftfreq(n)[None, :] / scale * np.ones((n, 1))
    fr = np.hypot(fy, fx)
    ok = (fr >= lo) & (fr < hi) & (np.abs(fy) > 1e-12) & (np.abs(fx) > 1e-12)
    ok &= np.abs(fx) < 0.5 / scale - 1e-9          # drop the Nyquist column
    if diamond:
        ok &= np.abs(fx) + np.abs(fy) < 0.5 - 1e-9
    idx = np.nonzero(ok.ravel())[0]
    return idx, fy.ravel()[idx], fx.ravel()[idx]


GI, GFY, GFX = rmask(T, 1, 0.02, 0.5, True)
CI, CFY, CFX = rmask(TC, 2, 0.02, 0.25, False)

# full-plane band matrix for the per-tile powers of all tiles (as the lane's bands, to compare like with like)
_f = sfft.fftfreq(T)
_fy, _fx = np.meshgrid(_f, _f, indexing='ij')
_fr = np.hypot(_fy, _fx)
_ok = (np.abs(_fy) > 1e-12) & (np.abs(_fx) > 1e-12) & (np.abs(_fx) + np.abs(_fy) < 0.5 - 1e-9)
MB = np.zeros((T * T, len(G_EDGES) - 1), np.float32)
for _b in range(len(G_EDGES) - 1):
    MB[((_fr >= G_EDGES[_b]) & (_fr < G_EDGES[_b + 1]) & _ok).ravel(), _b] = 1


def manifest():
    return json.loads((CAP / 'manifest.json').read_text())


def rows_by_run():
    m = manifest()
    runs = {}
    for r in m['raws']:
        key = 'r%d-f%d' % (r['round'], r['f_set'])
        runs.setdefault(key, {})[r['position_commanded']] = r
    pos = m['positions']
    return {k: [v[p] for p in pos] for k, v in runs.items()}, pos


def decode(rel):
    TMP.mkdir(parents=True, exist_ok=True)
    src = CAP / rel
    sub = TMP / ('%d' % (abs(hash(rel)) % 10 ** 8))
    sub.mkdir(exist_ok=True)
    path = sub / src.name[:-len('.straw')]
    if path.exists():
        path.unlink()
    r = subprocess.run([str(ARCH), 'restore', str(src), '--output-dir', str(sub)], capture_output=True, text=True)
    assert r.returncode == 0, (r.returncode, r.stderr)
    try:
        with rawpy.imread(str(path)) as raw:
            img = raw.raw_image_visible.copy()
            s = raw.sizes
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            blk = list(raw.black_level_per_channel)
    finally:
        path.unlink()
        sub.rmdir()
    assert (s.crop_top_margin, s.crop_left_margin, s.crop_height, s.crop_width) == (20, 32, H, W), s
    assert [desc[pat[y, x]] for y in (0, 1) for x in (0, 1)] == ['R', 'G', 'G', 'B'], (pat, desc)
    assert blk == [512, 512, 512, 512], blk
    return img[20:20 + H, 32:32 + W]


def green_fill(a):
    g = a.astype(np.float32) - BLACK
    p = np.pad(g, 1, mode='reflect')
    nb = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
    g[0::2, 0::2] = nb[0::2, 0::2]
    g[1::2, 1::2] = nb[1::2, 1::2]
    return g


def tiles(img, n, ny, nx):
    return img[:ny * n, :nx * n].reshape(ny, n, nx, n).transpose(0, 2, 1, 3).reshape(ny * nx, n, n)


def all_stats(a, g):
    t = tiles(g, T, NY, NX)
    sw, sw2 = WG.sum(), (WG * WG).sum()
    m = (t * WG).sum((1, 2)) / sw
    m2 = (t * WG * WG).sum((1, 2)) / sw2
    st = dict(m=m.astype(np.float32), m2=m2.astype(np.float32))
    P = np.zeros((len(t), len(G_EDGES) - 1), np.float32)
    for s0 in range(0, len(t), 2048):
        F = sfft.fft2((t[s0:s0 + 2048] - m[s0:s0 + 2048, None, None]) * WG, workers=8)
        P[s0:s0 + 2048] = ((F.real ** 2 + F.imag ** 2).reshape(len(F), -1) @ MB) / sw2
    st['P'] = P
    for ch, (oy, ox) in (('R', (0, 0)), ('B', (1, 1))):
        c = tiles(a[oy::2, ox::2].astype(np.float32) - BLACK, TC, NY, NX)
        st['m' + ch] = ((c * WC).sum((1, 2)) / WC.sum()).astype(np.float32)
    st['max'] = tiles(a, T, NY, NX).max((1, 2)).astype(np.float32)
    return st


def crop(g):
    cy, cx = H // 2, W // 2
    return g[cy - CROP:cy + CROP, cx - CROP:cx + CROP].copy()


_W2 = hann(2 * CROP)
_f2 = sfft.fftfreq(2 * CROP)
_LP = np.exp(-(_f2[:, None] ** 2 + _f2[None, :] ** 2) / 0.04 ** 2)


def even_shift(ref_crop, g):
    """(dy, dx), both even, with g(y + dy, x + dx) ~ ref(y, x). Phase correlation of the window against the reference
    peaks at d where window(y) ~ ref(y - d); the window is then moved by +d (selftest plants a shift and checks the
    sign)."""
    FA = sfft.fft2((ref_crop - ref_crop.mean()) * _W2, workers=8)
    n = 2 * CROP
    tot = (0, 0)
    for _ in range(3):
        cy, cx = H // 2 + tot[0], W // 2 + tot[1]
        B = g[cy - CROP:cy + CROP, cx - CROP:cx + CROP]
        FB = sfft.fft2((B - B.mean()) * _W2, workers=8)
        X = FB * np.conj(FA)
        r = sfft.ifft2(X / (np.abs(X) + 1e-9) * _LP, workers=8).real
        iy, ix = np.unravel_index(np.argmax(r), r.shape)
        dy = iy if iy < CROP else iy - n
        dx = ix if ix < CROP else ix - n
        new = (2 * int(round((tot[0] + dy) / 2)), 2 * int(round((tot[1] + dx) / 2)))
        if new == tot:
            break
        tot = new
    return tot


WIN = 128
_WW = hann(WIN)


def windows(g, cand, dy=0, dx=0):
    ty, tx = np.divmod(cand, NX)
    y0, x0 = ty * T + T // 2 - WIN // 2 + dy, tx * T + T // 2 - WIN // 2 + dx
    return np.stack([g[y:y + WIN, x:x + WIN] for y, x in zip(y0, x0)])


def win_shift(refw, g, cand):
    """Even (dy, dx) with g(y + dy, x + dx) ~ ref(y, x), from the candidates' windows; and the per-tile spread."""
    tot = (0, 0)
    for _ in range(3):
        xw = windows(g, cand, *tot)
        A = refw - refw.mean((1, 2), keepdims=True)
        B = xw - xw.mean((1, 2), keepdims=True)
        X = sfft.fft2(B * _WW, workers=8) * np.conj(sfft.fft2(A * _WW, workers=8))
        r = sfft.ifft2(X / np.sqrt(np.abs(X) + 1e-6), workers=8).real
        k = r.reshape(len(cand), -1).argmax(1)
        iy, ix = np.divmod(k, WIN)
        dy = np.where(iy < WIN // 2, iy, iy - WIN)
        dx = np.where(ix < WIN // 2, ix, ix - WIN)
        my, mx = float(np.median(dy)), float(np.median(dx))
        new = (tot[0] + 2 * int(round(my / 2)), tot[1] + 2 * int(round(mx / 2)))
        spread = (float(np.median(np.abs(dy - my))), float(np.median(np.abs(dx - mx))))
        if new == tot:
            break
        tot = new
    return tot, spread


def cand_spectra(a, g, cand, dy, dx):
    ty, tx = np.divmod(cand, NX)
    y0, x0 = ty * T + dy, tx * T + dx
    G = np.empty((len(cand), len(GI)), np.complex64)
    R = np.empty((len(cand), len(CI)), np.complex64)
    Bc = np.empty((len(cand), len(CI)), np.complex64)
    gt = np.stack([g[y:y + T, x:x + T] for y, x in zip(y0, x0)])
    mg = (gt * WG).sum((1, 2)) / WG.sum()
    G[:] = sfft.rfft2((gt - mg[:, None, None]) * WG, workers=8).reshape(len(cand), -1)[:, GI]
    for ch, (oy, ox), out in (('R', (0, 0), R), ('B', (1, 1), Bc)):
        c = a[oy::2, ox::2]
        ct = np.stack([c[y // 2:y // 2 + TC, x // 2:x // 2 + TC] for y, x in zip(y0, x0)]).astype(np.float32) - BLACK
        mc = (ct * WC).sum((1, 2)) / WC.sum()
        out[:] = sfft.rfft2((ct - mc[:, None, None]) * WC, workers=8).reshape(len(cand), -1)[:, CI]
    return G, R, Bc


def prefetch(rows, ahead=2):
    """Decode in a pool, at most `ahead` frames ahead of the consumer (bounded memory)."""
    with ThreadPoolExecutor(ahead + 1) as ex:
        futs = [ex.submit(decode, r['file']) for r in rows[:ahead + 1]]
        for i in range(len(rows)):
            a = futs[i].result()
            futs[i] = None
            if i + ahead + 1 < len(rows):
                futs.append(ex.submit(decode, rows[i + ahead + 1]['file']))
            yield i, a


def ref():
    runs, pos = rows_by_run()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = runs['r1-f800']
    stats = []
    cand = np.load(OUT / 'candidates.npy') if (OUT / 'candidates.npy').exists() else None
    wins = None
    for i, a in prefetch(rows):
        g = green_fill(a)
        stats.append(all_stats(a, g))
        if cand is not None:
            if wins is None:
                wins = np.lib.format.open_memmap(OUT / 'ref-windows.npy', 'w+', np.float32, (NPOS, len(cand), WIN, WIN))
            wins[i] = windows(g, cand)
        print('ref', i, flush=True)
    st = {k: np.stack([s[k] for s in stats]) for k in stats[0]}
    np.savez(OUT / 'stats-r1-f800.npz', **st)
    if cand is None:
        select(st)
        print('candidates chosen: run `ref` again for the registration windows', flush=True)
    else:
        wins.flush()


def select(st):
    """The candidate rule, fixed before any other aperture was read: from f/8 round 1 alone, a tile is a candidate
    if it is lit (m over 150 DN at its brightest), never near clipping (raw under 15000 in every frame), its
    focus-band (0.10 to 0.20) power at the peak is over 30 times the white-noise floor of the review's per-site
    model (0.404 m2 + 1.78 DN^2 per site through this pipeline: `units`), its peak lies at positions 3 to 29 (index
    2..28 inside 0..32), and it is at least one tile from the frame's edge. If more than 2000 pass, the 2000 with
    the highest focus-band ratio are kept."""
    U = np.array(json.loads((RES / 'r-units.json').read_text())['UG'])
    m, m2, P, mx = st['m'], st['m2'], st['P'], st['max']
    N = (0.404 * m2 + 1.78)[..., None] * U[None, None, :]
    foc = (P[..., 2] + P[..., 3]) / (N[..., 2] + N[..., 3])
    ip = np.argmax(foc, 0)
    pk = foc.max(0)
    ty, tx = np.divmod(np.arange(NY * NX), NX)
    edge = (ty >= 1) & (ty <= NY - 2) & (tx >= 1) & (tx <= NX - 2)
    ok = (m.max(0) > 150) & (mx.max(0) < 15000) & (pk > 30) & (ip >= 2) & (ip <= 28) & edge
    cand = np.nonzero(ok)[0]
    if len(cand) > 2000:
        cand = cand[np.argsort(-pk[cand])[:2000]]
    cand = np.sort(cand)
    np.save(OUT / 'candidates.npy', cand)
    rad = np.hypot(ty * T + T / 2 - H / 2, tx * T + T / 2 - W / 2) / np.hypot(H / 2, W / 2)
    lit = m.max(0) > 150
    info = dict(passing=int(ok.sum()), kept=int(len(cand)), lit=int(lit.sum()),
                lit_radius_under_0p3=int((lit & (rad < 0.3)).sum()),
                passing_radius_under_0p3=int((ok & (rad < 0.3)).sum()),
                kept_radius_p10_p50_p90=[float(v) for v in np.percentile(rad[cand], [10, 50, 90])])
    RES.mkdir(exist_ok=True)
    (RES / 'r-candidates.json').write_text(json.dumps(info, indent=1) + '\n')
    print(info, flush=True)


def spec(only):
    runs, pos = rows_by_run()
    cand = np.load(OUT / 'candidates.npy')
    wins = np.load(OUT / 'ref-windows.npy', mmap_mode='r')
    keys = sorted(runs) if not only else only
    for key in keys:
        done = OUT / ('%s.done' % key)
        if done.exists():
            continue
        rows = runs[key]
        Gm = np.lib.format.open_memmap(OUT / ('%s-G.npy' % key), 'w+', np.complex64, (NPOS, len(cand), len(GI)))
        Rm = np.lib.format.open_memmap(OUT / ('%s-R.npy' % key), 'w+', np.complex64, (NPOS, len(cand), len(CI)))
        Bm = np.lib.format.open_memmap(OUT / ('%s-B.npy' % key), 'w+', np.complex64, (NPOS, len(cand), len(CI)))
        stats, shifts, spreads = [], [], []
        t0 = time.time()
        for i, a in prefetch(rows):
            g = green_fill(a)
            stats.append(all_stats(a, g))
            (dy, dx), spread = win_shift(np.asarray(wins[i]), g, cand)
            spreads.append(spread)
            ty, tx = np.divmod(cand, NX)
            assert (ty * T + dy >= 0).all() and (ty * T + dy + T <= H).all(), (dy, dx)
            assert (tx * T + dx >= 0).all() and (tx * T + dx + T <= W).all(), (dy, dx)
            Gm[i], Rm[i], Bm[i] = cand_spectra(a, g, cand, dy, dx)
            shifts.append((dy, dx))
            print(key, i, (dy, dx), 'spread', spread, '%.0fs' % (time.time() - t0), flush=True)
        Gm.flush(), Rm.flush(), Bm.flush()
        del Gm, Rm, Bm
        st = {k: np.stack([s[k] for s in stats]) for k in stats[0]}
        np.savez(OUT / ('stats-%s.npz' % key), shifts=np.array(shifts), spreads=np.array(spreads), **st)
        done.write_text('ok\n')


def units():
    """Band power of unit-variance white noise on every site through the fill and the 64 px Hann tiles."""
    rng = np.random.default_rng(11)
    acc = []
    for _ in range(2):
        a = (rng.standard_normal((H, W)) + BLACK).astype(np.float32)
        acc.append(all_stats(a, green_fill(a))['P'])
    P = np.concatenate(acc)
    RES.mkdir(exist_ok=True)
    (RES / 'r-units.json').write_text(json.dumps(dict(UG=P.mean(0).tolist(), edges=G_EDGES), indent=1) + '\n')
    print(P.mean(0))


def selftest():
    """Planted shift: a frame moved by (+6, -4) px must read (dy, dx) = (+6, -4) against the original."""
    runs, _ = rows_by_run()
    a = decode(runs['r1-f800'][16]['file'])
    g = green_fill(a)
    ref_crop = crop(g)
    moved = np.zeros_like(g)
    moved[6:, :-4] = g[:-6, 4:]          # moved(y, x) = g(y - 6, x + 4): scene sits +6 down, -4 left
    got = even_shift(ref_crop, moved)
    print('planted (+6, -4) read', got, '(central-crop method)', flush=True)
    assert got == (6, -4), got
    cand = np.load(OUT / 'candidates.npy')
    got2, spread = win_shift(windows(g, cand), moved, cand)
    print('planted (+6, -4) read', got2, 'spread', spread, '(window method)', flush=True)
    assert got2 == (6, -4), got2


def tiff_raw(path, shape):
    """An independent reader: walk IFD0's SubIFDs (tag 330) by hand, find the uncompressed 16-bit plane of `shape`,
    read its strips as little-endian u16. No LibRaw."""
    import struct
    b = open(path, 'rb').read()
    assert b[:2] == b'II'
    def ifd(off):
        n = struct.unpack_from('<H', b, off)[0]
        tags = {}
        for k in range(n):
            tag, typ, cnt, val = struct.unpack_from('<HHII', b, off + 2 + 12 * k)
            size = {1: 1, 3: 2, 4: 4, 7: 1}.get(typ, 4) * cnt
            if size <= 4:
                raw = b[off + 2 + 12 * k + 8: off + 2 + 12 * k + 8 + size]
            else:
                raw = b[val:val + size]
            if typ == 3:
                tags[tag] = list(struct.unpack('<%dH' % cnt, raw))
            elif typ == 4:
                tags[tag] = list(struct.unpack('<%dI' % cnt, raw))
            else:
                tags[tag] = raw
        return tags
    ifd0 = ifd(struct.unpack_from('<I', b, 4)[0])
    for off in ifd0.get(330, []):
        t = ifd(off)
        if (t.get(257, [0])[0], t.get(256, [0])[0]) == tuple(shape) and t.get(259, [0])[0] == 1:
            out = np.empty(shape[0] * shape[1], np.uint16)
            pos = 0
            for so, sc in zip(t[273], t[279]):
                v = np.frombuffer(b, '<u2', sc // 2, so)
                out[pos:pos + len(v)] = v
                pos += len(v)
            assert pos == out.size, (pos, out.size)
            return out.reshape(shape)
    return None


def decodecheck():
    """rawpy (LibRaw) against tiff_raw (by hand) on one restored ARW: every sensor value must be equal."""
    runs, _ = rows_by_run()
    res = []
    for key, i in (('r1-f800', 16), ('r1-f560', 3)):
        rel = runs[key][i]['file']
        TMP.mkdir(parents=True, exist_ok=True)
        src = CAP / rel
        path = TMP / src.name[:-len('.straw')]
        r = subprocess.run([str(ARCH), 'restore', str(src), '--output-dir', str(TMP)], capture_output=True, text=True)
        try:
            with rawpy.imread(str(path)) as raw:
                full = raw.raw_image.copy()
                vis = raw.raw_image_visible.copy()
                s = raw.sizes
            ind = tiff_raw(str(path), full.shape)
            row = dict(file=rel, restore_exit=r.returncode, shape=list(full.shape), independent=ind is not None)
            if ind is not None:
                row['max_abs_diff'] = int(np.abs(ind.astype(np.int32) - full.astype(np.int32)).max())
                row['visible_equal'] = bool(np.array_equal(
                    vis, ind[s.top_margin:s.top_margin + s.height, s.left_margin:s.left_margin + s.width]))
            res.append(row)
            print(row, flush=True)
        finally:
            path.unlink(missing_ok=True)
    RES.mkdir(exist_ok=True)
    (RES / 'r-decodecheck.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'ref':
        ref()
    elif cmd == 'select':
        select(dict(np.load(OUT / 'stats-r1-f800.npz')))
    elif cmd == 'spec':
        spec(sys.argv[2:])
    elif cmd == 'units':
        units()
    elif cmd == 'selftest':
        selftest()
    elif cmd == 'decodecheck':
        decodecheck()
