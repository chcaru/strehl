"""Review of the night 6 analysis: an independent per-frame directional detail measure.

  python rv_measure.py <codec exe> <out dir> <tag>=<stack folder> [<tag>=<folder> ...]
  python rv_measure.py <codec exe> <out dir> <tag>=@<file listing one folder per line>

Shares no code with the lane (n6_*.py), the blur reviewer (rb_*.py) or the frame-blur lane (fb_*.py).

Per frame (read only: each `.ARW.straw` restored by the archive tool into a private temporary folder in this
review's scratch, read with rawpy, `raw_image_visible` copied inside the context, the ARW deleted at once):
- the two green lattices G1, G2 taken alone (half resolution), black subtracted;
- Gaussian-derivative gradients gx, gy at two scales (sigma 1.0 and 0.6 lattice px: peak response near 0.16 and
  0.27 cycles per lattice px); per 16 x 16 block the sums Sxx = sum gx^2, Syy = sum gy^2, Sxy = sum gx gy. The
  energy along any direction theta follows: E(theta) = c^2 Sxx + s^2 Syy + 2 c s Sxy (c = cos, s = sin; theta 90 =
  detail varying along the sensor's columns, y);
- per block, a data-driven white-noise variance: the mean square of the lattice's 2 x 2 checker filter
  [[1, -1], [-1, 1]] / 2 (its noise gain is 1; at f/8 the scene leaks little into the lattice's corner frequency);
- per block the mean level and the share of sites at or above 98 % of the white level.
Saved as `<out>/<tag>/<frame>.npz` (float32 maps) plus `<out>/<tag>/ident.json`.

Frame identity and time come from the capture's own journal (`capture_buffered`, by file name): plane, group,
member, tier, focus, the buffered time and the member's seconds after its `capture_intent`.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np

TMP = pathlib.Path('C:/strehl-scratch/impl/review-night6/tmp')
B = 16
SCALES = (1.0, 0.6)
PLANT = float(os.environ.get('RV_PLANT_Y', '0') or 0)


def identity(folder):
    ev = [json.loads(l) for l in open(folder / 'events.jsonl', encoding='utf-8')]
    intent = {}
    out = {}
    for e in ev:
        d = e.get('data') or {}
        if e['event'] == 'capture_intent':
            intent[d.get('ordinal')] = e['unix_ms']
        if e['event'] != 'capture_buffered':
            continue
        r = d['response']
        reply = {f.get('member_index'): f for f in (r.get('camera_reply') or {}).get('files', [])}
        lamp = d.get('lamp') or {}
        for f in r.get('files') or []:
            cr = reply.get(f.get('member_index'), {})
            t0 = intent.get(d.get('ordinal'))
            sec = cr.get('seconds')
            out[f['name'] + '.straw'] = dict(
                ordinal=d.get('ordinal'), plane=f.get('plane'), group=f.get('group_id'), member=f.get('member_index'),
                tier=f.get('tier') or d.get('tier') or 'base', t_buf=e['unix_ms'],
                t_member=(t0 + 1000 * sec) if (t0 is not None and sec is not None) else None,
                focus=cr.get('focus'), shutter=(d.get('exposure') or {}).get('shutter'),
                lamp_on_s=lamp.get('on_for_s'))
    return out


def gauss_deriv(p, s):
    from scipy.ndimage import gaussian_filter
    gx = gaussian_filter(p, s, order=(0, 1), mode='reflect')
    gy = gaussian_filter(p, s, order=(1, 0), mode='reflect')
    return gx, gy


def blocks(a):
    h, w = a.shape
    h2, w2 = h // B * B, w // B * B
    return a[:h2, :w2].reshape(h2 // B, B, w2 // B, B).sum(axis=(1, 3))


def lattice_maps(pl, top):
    res = {}
    pl = pl.astype(np.float32)
    for k, s in enumerate(SCALES):
        gx, gy = gauss_deriv(pl, s)
        res['xx%d' % k] = blocks(gx * gx)
        res['yy%d' % k] = blocks(gy * gy)
        res['xy%d' % k] = blocks(gx * gy)
    ch = np.zeros_like(pl)
    ch[:-1, :-1] = 0.5 * (pl[:-1, :-1] - pl[:-1, 1:] - pl[1:, :-1] + pl[1:, 1:])
    res['nz'] = blocks(ch * ch) / (B * B)
    res['mu'] = blocks(pl) / (B * B)
    res['clip'] = blocks((pl >= top).astype(np.float32)) / (B * B)
    return {k: v.astype(np.float32) for k, v in res.items()}


def work(args):
    codec, path, outp = args
    import rawpy
    path = pathlib.Path(path)
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        r = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        if r.returncode != 0:
            return str(path), 'restore exit %d: %s' % (r.returncode, r.stderr[-300:])
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as rp:
            raw = rp.raw_image_visible.copy()
            pat = rp.raw_pattern.copy()
            desc = rp.color_desc.decode()
            blk = np.array(rp.black_level_per_channel, float)
            white = float(rp.white_level)
        arw.unlink()
    maps = {}
    gi = 0
    for dy in range(2):
        for dx in range(2):
            ci = pat[dy, dx]
            if desc[ci] != 'G':
                continue
            gi += 1
            pl = raw[dy::2, dx::2].astype(np.float32) - blk[ci]
            if PLANT:  # a planted smear along y, the 3-tap kernel [a, 1 - 2a, a] (variance 2a lattice px^2;
                # amplitude kept at 0.25 cycles per lattice px: 1 - 2a): the positive control of the cross-night read
                from scipy.ndimage import convolve1d
                pl = convolve1d(pl, np.array([PLANT, 1 - 2 * PLANT, PLANT], np.float32), axis=0, mode='reflect')
            m = lattice_maps(pl, 0.98 * (white - blk[ci]))
            for k, v in m.items():
                maps['G%d_%s' % (gi, k)] = v
    np.savez_compressed(outp, **maps)
    return str(path), None


def main():
    codec, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
    TMP.mkdir(parents=True, exist_ok=True)
    for spec in sys.argv[3:]:
        tag, folder = spec.split('=', 1)
        folders = ([pathlib.Path(l.strip()) for l in open(folder[1:]) if l.strip()] if folder.startswith('@')
                   else [pathlib.Path(folder)])
        od = outdir / tag
        od.mkdir(parents=True, exist_ok=True)
        ident = {}
        jobs = []
        for fo in folders:
            idf = identity(fo)
            for p in sorted(fo.glob('frame-*.ARW.straw')):
                key = fo.name + '__' + p.name
                ident[key] = dict(stack=fo.name, frame=p.name, **idf[p.name])
                outp = od / (key + '.npz')
                if not outp.exists():
                    jobs.append((codec, str(p), str(outp)))
        json.dump(ident, open(od / 'ident.json', 'w'), indent=0)
        print('%s: %d frames, %d to measure' % (tag, len(ident), len(jobs)), flush=True)
        with ProcessPoolExecutor(max_workers=8) as ex:
            for n, (path, err) in enumerate(ex.map(work, jobs, chunksize=1)):
                if err:
                    raise RuntimeError(path + ' ' + err)
                if (n + 1) % 40 == 0 or n + 1 == len(jobs):
                    print('%s %d/%d' % (tag, n + 1, len(jobs)), flush=True)


if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
