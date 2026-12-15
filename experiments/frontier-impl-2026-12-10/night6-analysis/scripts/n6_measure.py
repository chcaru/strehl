"""Night 6 analysis: one pass over each RAW with the blur reviewer's measures, unchanged, plus a stored crop.

  python n6_measure.py <codec exe> <out dir> <tag>=<stack folder> [...]

This imports `reviews/frame-blur/rb_measure.py` and calls its `identity`, `my_measure` and the lane's `fb_measure`
exactly as `rb_measure.work` does. Two things differ from running rb_measure.py itself:
- the restored ARW goes to this lane's scratch (`C:/strehl-scratch/impl/night6-analysis/tmp`), not the reviewer's;
- per frame, the first green lattice's native 1024 x 1024 window at lattice origin (y 1100, x 1800) is also kept
  (uint16, black not subtracted) in `<out>/crop/<stack>/<frame>.npz`, for the drift between groups.
Read only: each archive is restored into a private temporary folder, read with rawpy (`raw_image_visible` copied
inside the context) and deleted.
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
EXP = HERE.parents[2]                                   # experiments/frontier-impl-2026-12-10
RB = EXP / 'reviews' / 'frame-blur'
LANE = EXP / 'frame-blur' / 'scripts'
GEAR = EXP / 'reviews' / 'restore-gear'
TMP = pathlib.Path('C:/strehl-scratch/impl/night6-analysis/tmp')
CY, CX, CS = 1100, 1800, 1024


def _paths():
    for p in (str(RB), str(LANE), str(GEAR)):
        if p not in sys.path:
            sys.path.insert(0, p)


def work(args):
    codec, path, outdir, lane_only = args
    os.environ['FB_HALF'] = '1'
    _paths()
    import fb_measure  # the lane's measure, unchanged
    import rb_measure  # the reviewer's measure, unchanged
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
    g = [(dy, dx) for dy in range(2) for dx in range(2) if desc[pat[dy, dx]] == 'G'][0]
    crop = raw[g[0]::2, g[1]::2][CY:CY + CS, CX:CX + CS].copy()
    cp = pathlib.Path(outdir) / 'crop' / path.parent.name
    cp.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cp / (path.name + '.npz'), g=crop, black=black, phase=np.array(g), origin=np.array([CY, CX]))
    if lane_only:
        return str(path), lane, None
    mine = rb_measure.my_measure(raw, pat, desc, black, white)
    sp = pathlib.Path(outdir) / 'spec' / path.parent.name
    sp.mkdir(parents=True, exist_ok=True)
    flat = {}
    for k, d in mine.items():
        for kk, v in d.items():
            flat['%s_%s' % (k, kk)] = v
    np.savez_compressed(sp / (path.name + '.npz'), black=black, white=white, **flat)
    return str(path), lane, None


def main():
    _paths()
    import rb_measure
    codec, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    for spec in sys.argv[3:]:
        tag, folder = spec.split('=', 1)
        lane_only = tag.startswith('-')
        tag = tag.lstrip('-')
        folder = pathlib.Path(folder)
        outp = outdir / ('rows-%s.jsonl.gz' % tag)
        if outp.exists():
            print('exists, skipped', outp, flush=True)
            continue
        fr = sorted(folder.glob('frame-*.ARW.straw'))
        ident = rb_measure.identity(folder)
        missing = [p.name for p in fr if p.name not in ident]
        print('%s: %d frames, %d without a journal identity' % (tag, len(fr), len(missing)), flush=True)
        jobs = [(codec, str(p), str(outdir), lane_only) for p in fr if p.name in ident]
        tmpp = outp.with_suffix('.part')
        with gzip.open(tmpp, 'wt') as out, ProcessPoolExecutor(max_workers=8) as ex:
            for n, (path, lane, err) in enumerate(ex.map(work, jobs, chunksize=1)):
                if err:
                    raise RuntimeError(err)
                name = pathlib.Path(path).name
                out.write(json.dumps(dict(tag=tag, stack=folder.name, frame=name, **ident[name], **lane)) + '\n')
                if (n + 1) % 32 == 0 or n + 1 == len(jobs):
                    print('%s %d/%d' % (tag, n + 1, len(jobs)), flush=True)
        tmpp.rename(outp)


if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
