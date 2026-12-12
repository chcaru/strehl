"""Review of lane frame-blur: one pass over each RAW, two measures.

  python rb_measure.py <codec exe> <out dir> <tag>=<stack folder> [...]

Read only: each `frame-NNNNNN.ARW.straw` is restored by `strehl-raw-archive restore` into a private temporary folder in
this review's scratch, read with rawpy (`raw_image_visible` copied inside the context) and deleted.

Per frame:

1. The lane's detector input, unchanged: `fb_measure.measure(arw)` from the lane's script with FB_HALF=1 (one green
   parity, 256 px tiles, four orientation sectors). Written to `<out>/rows-<tag>.jsonl.gz` with the frame identity, so
   that the lane's `fb_detect.detector` runs on it unchanged.
2. This review's own measure, sharing no code with the lane or the earlier reviewer: each of the four CFA colour
   planes (R, G1, G2, B) taken alone at half resolution, black subtracted; a grid of 256 px tiles offset from theirs
   (origin 192); per tile the Hann-windowed power spectrum binned on the half plane fy >= 0: 16 bins in |fy| (0 to
   0.5 cycles per plane pixel) by 32 bins in fx (-0.5 to 0.5). Raw power (not normalised) plus each tile's mean and
   clipped share, so any normalisation can be chosen later. Plus each colour plane's row profile (mean over the
   central half of the columns) and column profile (mean over the central half of the rows). Saved as
   `<out>/spec/<stack>/<frame>.npz`.

The frame identity comes from the journal by file name (`capture_buffered` / `response.files`: name -> plane, group,
member, tier), not by sort order; the reviewer's order-based `frame_map` is compared with it and any mismatch is
printed.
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
import scipy.fft as sfft

HERE = pathlib.Path(__file__).resolve()
LANE = HERE.parents[2] / 'frame-blur' / 'scripts'
TMP = pathlib.Path('C:/strehl-scratch/impl/review-blur/tmp')
T = 256
G0 = 192
HANN = np.outer(np.hanning(T), np.hanning(T))


def identity(folder):
    by_name = {}
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] != 'capture_buffered':
            continue
        d = e['data']
        reply = {f['member_index']: f for f in d['response'].get('camera_reply', {}).get('files', [])}
        for f in d['response'].get('files') or []:
            cr = reply.get(f.get('member_index'), {})
            by_name[f['name'] + '.straw'] = dict(
                ordinal=d['ordinal'], plane=f.get('plane'), group=f.get('group_id'), member=f.get('member_index'),
                members=f.get('members'), tier=f.get('tier') or d.get('tier') or 'base', t_ms=e['unix_ms'],
                member_s=cr.get('seconds'), focus=cr.get('focus'),
                shutter=(d.get('exposure') or {}).get('shutter'))
    return by_name


def planes(raw, pat, desc, black):
    out = {}
    names = {'R': 'R', 'B': 'B'}
    gi = 0
    for dy in range(2):
        for dx in range(2):
            c = desc[pat[dy, dx]]
            if c == 'G':
                gi += 1
                key = 'G%d' % gi
            else:
                key = names[c]
            out[key] = (raw[dy::2, dx::2].astype(np.float64) - black, (dy, dx))
    return out


def binned(p):
    # p: fft power T x T (unshifted). Half plane fy >= 0: rows 0..T/2-1 of the shifted array's lower half.
    s = np.fft.fftshift(p)                      # rows: fy -T/2 .. T/2-1
    h = s[T // 2:, :]                           # fy 0 .. T/2-1
    return h.reshape(16, T // 32, 32, T // 32).sum(axis=(1, 3))


def my_measure(raw, pat, desc, black, white):
    res = {}
    top = 0.98 * (white - black)
    for key, (pl, phase) in planes(raw, pat, desc, black).items():
        h, w = pl.shape
        ys = list(range(G0, h - T - G0 + 1, T))
        xs = list(range(G0, w - T - G0 + 1, T))
        spec = np.zeros((len(ys) * len(xs), 16, 32), np.float32)
        mean = np.zeros(len(ys) * len(xs), np.float32)
        clip = np.zeros(len(ys) * len(xs), np.float32)
        i = 0
        for y in ys:
            for x in xs:
                t = pl[y:y + T, x:x + T]
                m = t.mean()
                f = np.abs(sfft.fft2(((t - m) * HANN).astype(np.float32))) ** 2
                spec[i] = binned(f)
                mean[i] = m
                clip[i] = (t >= top).mean()
                i += 1
        rows = pl[:, w // 4:3 * w // 4].mean(1).astype(np.float32)
        cols = pl[h // 4:3 * h // 4, :].mean(0).astype(np.float32)
        res[key] = dict(spec=spec, mean=mean, clip=clip, rows=rows, cols=cols, grid=np.array([len(ys), len(xs)]),
                        phase=np.array(phase))
    return res


def work(args):
    codec, path, outdir, ident = args
    os.environ['FB_HALF'] = '1'
    sys.path.insert(0, str(LANE))
    sys.path.insert(0, str(HERE.parents[1] / 'restore-gear'))
    import fb_measure  # the lane's measure, unchanged
    path = pathlib.Path(path)
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        if out.returncode != 0:
            return str(path), None, out.stderr[-300:]
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as r:
            raw = r.raw_image_visible.copy()
            pat = r.raw_pattern.copy()
            desc = r.color_desc.decode()
            black = float(np.mean(r.black_level_per_channel))
            white = float(r.white_level)
        lane = fb_measure.measure(arw)
        arw.unlink()
    if ident == 'lane-only':
        return str(path), lane, None
    mine = my_measure(raw, pat, desc, black, white)
    sp = pathlib.Path(outdir) / 'spec' / path.parent.name
    sp.mkdir(parents=True, exist_ok=True)
    flat = {}
    for k, d in mine.items():
        for kk, v in d.items():
            flat['%s_%s' % (k, kk)] = v
    np.savez_compressed(sp / (path.name + '.npz'), black=black, white=white, **flat)
    return str(path), lane, None


def main():
    codec, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(HERE.parents[1] / 'restore-gear'))
    import frames  # only to compare the reviewer's order-based frame map with the name-based one
    for spec in sys.argv[3:]:
        tag, folder = spec.split('=', 1)
        lane_only = tag.startswith('-')          # `-tag=folder`: the lane's measure only (out-of-sample stacks)
        tag = tag.lstrip('-')
        folder = pathlib.Path(folder)
        outp = outdir / ('rows-%s.jsonl.gz' % tag)
        if outp.exists():
            print('exists, skipped', outp, flush=True)
            continue
        fr = sorted(folder.glob('frame-*.ARW.straw'))
        ident = identity(folder)
        fmap = frames.frame_map(folder)
        mism = 0
        if len(fmap) != len(fr):
            print('frame_map length differs', tag, len(fmap), len(fr), flush=True)
        else:
            for p, fm in zip(fr, fmap):
                i = ident.get(p.name)
                if i is None or (i['ordinal'], i['group'], i['member']) != (fm['ordinal'], fm['group'], fm['member']):
                    mism += 1
        print('%s: %d frames, order-vs-name mismatches %d' % (tag, len(fr), mism), flush=True)
        jobs = [(codec, str(p), str(outdir), 'lane-only' if lane_only else None) for p in fr]
        tmpp = outp.with_suffix('.part')
        with gzip.open(tmpp, 'wt') as out, ProcessPoolExecutor(max_workers=8) as ex:
            for n, (path, lane, err) in enumerate(ex.map(work, jobs, chunksize=1)):
                if err:
                    raise RuntimeError(err)
                name = pathlib.Path(path).name
                i = ident[name]
                out.write(json.dumps(dict(tag=tag, stack=folder.name, frame=name, **i, **lane)) + '\n')
                if (n + 1) % 20 == 0 or n + 1 == len(jobs):
                    print('%s %d/%d' % (tag, n + 1, len(jobs)), flush=True)
        tmpp.rename(outp)


if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
