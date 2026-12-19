"""Review qf-cutoff: per-tile green spectra of the day 12 aperture series, single-shot RAWs (read-only).

    python -I raw_band.py <strehl-raw-archive.exe> <scratch dir> <manifest.json> <f_set e.g. 800> <out.npz>

For each of the 33 positions: round 1's RAW, round 1's next position, and round 2's RAW at the same position are
restored from their `.ARW.straw` into the scratch folder, decoded (rawpy; `raw_image_visible` copied inside the
context) and deleted. Every 256 px tile on an even origin gives, for three pairs, the cross power (translation
removed) and both auto powers per 0.01 cycles/px bin on the green axis lines (`bandlib`):
  adj: round 1, position p and p+1 (two exposures, noise independent; the engine's reference is such a pair)
  rr:  round 1 and round 2 at position p (minutes apart; round 2's f/8 run had the furnace running at its start)
  plc: placebo, round 1 tile t against round 2 tile t+1 (different scene: its cross power must be zero)
Also each tile's highest raw value in either frame (clipped tiles are dropped later) and green mean level.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

tool, scratch, manifest_path, f_set, out = sys.argv[1:6]
f_set = int(f_set)
LEVEL_MIN = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
scratch = pathlib.Path(scratch)
scratch.mkdir(parents=True, exist_ok=True)
man = json.loads(pathlib.Path(manifest_path).read_text(encoding='utf-8'))
base = pathlib.Path(manifest_path).parent
rows = {}
for r in man['raws']:
    if r['f_set'] == f_set:
        rows.setdefault(r['round'], []).append(r)
for k in rows:
    rows[k].sort(key=lambda r: r['position_commanded'])
assert len(rows[1]) == 33 and len(rows[2]) == 33, {k: len(v) for k, v in rows.items()}
assert [r['position_commanded'] for r in rows[1]] == [r['position_commanded'] for r in rows[2]]
assert all(r['position_read'] == r['position_commanded'] for r in rows[1] + rows[2])

meta = {}


def decode(row):
    src = base / row['file']
    rr = subprocess.run([tool, 'restore', str(src), '--output-dir', str(scratch)], capture_output=True, text=True)
    if rr.returncode != 0:
        raise SystemExit('restore failed %s %s' % (src, rr.stderr[:300]))
    raw = scratch / src.name[: -len('.straw')]
    with rawpy.imread(str(raw)) as im:
        a = im.raw_image_visible.copy()
        pat = im.raw_pattern.copy()
        black = np.array(im.black_level_per_channel, dtype=np.float32)
        white = int(im.white_level)
        desc = im.color_desc.decode()
    raw.unlink()
    greens = [i for i, c in enumerate(desc) if c == 'G']
    gm = bl.green_mask(pat, greens, a.shape)
    blk = np.zeros(a.shape, dtype=np.float32)
    for dy in (0, 1):
        for dx in (0, 1):
            blk[dy::2, dx::2] = black[int(pat[dy, dx])]
    meta.setdefault('pattern', pat.tolist())
    meta.setdefault('black', black.tolist())
    meta.setdefault('white', white)
    meta.setdefault('shape', list(a.shape))
    return a, a.astype(np.float32) - blk, gm


def tiles_of(shape):
    h, w = shape
    return [(y, x) for y in range(0, h - bl.TILE + 1, bl.TILE) for x in range(0, w - bl.TILE + 1, bl.TILE)]


def spectra(vals, gm, tiles):
    return [bl.tile_spectrum(vals[y:y + bl.TILE, x:x + bl.TILE], gm[y:y + bl.TILE, x:x + bl.TILE])
            for y, x in tiles]


def tile_max(raw, tiles):
    return np.array([int(raw[y:y + bl.TILE, x:x + bl.TILE].max()) for y, x in tiles])


def tile_level(vals, gm, tiles):
    return np.array([float(vals[y:y + bl.TILE, x:x + bl.TILE][gm[y:y + bl.TILE, x:x + bl.TILE]].mean())
                     for y, x in tiles])


n = 33
prev = None
tiles = None
res = {k: None for k in ('adj', 'rr', 'plc')}
for p in range(n):
    raw1, v1, gm = decode(rows[1][p])
    raw2, v2, _ = decode(rows[2][p])
    if tiles is None:
        # Only tiles that hold the lit subject in the first frame (the black ground carries no signal): green
        # mean at least LEVEL_MIN DN over black, and green variance at least twice the photon model's.
        every = tiles_of(v1.shape)
        lv = tile_level(v1, gm, every)
        keep = []
        for (y, x), m in zip(every, lv):
            g = v1[y:y + bl.TILE, x:x + bl.TILE][gm[y:y + bl.TILE, x:x + bl.TILE]]
            if m >= LEVEL_MIN and g.var() >= 2.0 * (0.404 * max(m, 0.0) + 1.334 ** 2):
                keep.append((y, x))
        tiles = keep
        T = len(tiles)
        print('tiles kept %d of %d' % (T, len(every)), flush=True)
        for k in res:
            res[k] = np.zeros((n, T, 3, bl.BINS), dtype=np.float32)
        shifts = np.zeros((2, n, T, 2), dtype=np.float32)
        maxes = np.zeros((2, n, T), dtype=np.int32)
        levels = np.zeros((2, n, T), dtype=np.float32)
    maxes[0, p] = tile_max(raw1, tiles)
    maxes[1, p] = tile_max(raw2, tiles)
    levels[0, p] = tile_level(v1, gm, tiles)
    levels[1, p] = tile_level(v2, gm, tiles)

    def spec(v, t):
        y, x = tiles[t]
        return bl.tile_spectrum(v[y:y + bl.TILE, x:x + bl.TILE], gm[y:y + bl.TILE, x:x + bl.TILE])

    nxt = spec(v2, 0)
    for t in range(T):
        a = spec(v1, t)
        b = nxt
        nxt = spec(v2, (t + 1) % T)
        c, a1, a2, sh = bl.pair_terms(a, b)
        res['rr'][p, t] = (c, a1, a2)
        shifts[1, p, t] = sh
        c, a1, a2, _ = bl.pair_terms(a, nxt)
        res['plc'][p, t] = (c, a1, a2)
        if prev is not None:
            c, a1, a2, sh = bl.pair_terms(spec(prev, t), a)
            res['adj'][p - 1, t] = (c, a1, a2)
            shifts[0, p - 1, t] = sh
    prev = v1
    del raw1, raw2, v2
    print('position', p, rows[1][p]['position_commanded'], 'level r1 %.1f r2 %.1f' % (
        np.median(levels[0, p]), np.median(levels[1, p])), flush=True)
np.savez_compressed(out, adj=res['adj'], rr=res['rr'], plc=res['plc'], shifts=shifts, maxes=maxes, levels=levels,
                    tiles=np.array(tiles), positions=np.array([r['position_commanded'] for r in rows[1]]),
                    furnace_r2=np.array([r['thermostat']['state'] for r in rows[2]]),
                    meta=json.dumps(meta))
print('wrote', out, meta)
