"""Reduce one four-shot capture run to what the analyses need, then (optionally) delete its RAWs.

  python reduce.py <capture folder> <out folder> [--rois rois.json] [--workers 5] [--delete-after UNIX]
                   [--every N]

Per four-shot group (the audit's shared unit, experiments/audit-2026-12-08/capture, imported, not
re-implemented): decode the four members (common.decode: rawpy, raw_image_visible copied inside the
context, active area, black removed), member residuals (register.member_residuals, the A7CR's fixed
sequence), the two assembled full-resolution greens (bands.assemble_greens, nominal assembly) and their
per-tile powers (bands.pair_powers), member 0's lattice powers (bands.lattice_powers). Saved as
<out>/<index>.npz with the same keys as the audit's measure_stack.py, plus:
  - for each ROI in rois.json ({"name": [top, left, height, width]} in active-area photosites, even
    coordinates), the two assembled greens cropped (crop_<name>_a, crop_<name>_b, float32, black removed)
    and member 0's CFA crop (cfa0_<name>, float32);
  - a 1/8-size luma preview of member 0 (preview, float16) for the first group only.
<out>/groups.json holds the journal's groups (common.groups). The capture folder is only read; RAWs
are restored into scratch and deleted after decoding. With --delete-after, the whole capture folder is
deleted when every group reduced cleanly (rigx.delete_capture: survey or test kind, made after UNIX).
"""
import argparse
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time
import traceback

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\rig\audit')
import bands  # noqa: E402
import common  # noqa: E402
import register  # noqa: E402

ROIS = {}
PLANT = {'blur': 0.0}


def init(rois, blur=0.0):
    ROIS.clear()
    ROIS.update(rois)
    PLANT['blur'] = blur


def work(args):
    folder, out, gi, g, first = args
    path = pathlib.Path(out) / ('%04d.npz' % gi)
    if path.exists():
        return gi, 'exists', 0.0
    t0 = time.time()
    try:
        tmp = common.SCRATCH / 'tmp' / ('w%d' % os.getpid())
        cfas, clips = [], []
        for name in g['files']:
            c, k, pattern, meta = common.decode(folder, name, tmp)
            cfas.append(c)
            clips.append(k)
        reg = register.member_residuals(cfas, clips, pattern)
        ga, gb, sa, sb = bands.assemble_greens(cfas, reg['offsets'], pattern)
        if PLANT['blur'] > 0:  # control only: a planted Gaussian blur of both greens (2-D, per image)
            from scipy import ndimage
            ga = ndimage.gaussian_filter(ga, PLANT['blur'])
            gb = ndimage.gaussian_filter(gb, PLANT['blur'])
        pp = bands.pair_powers(ga, gb)
        cl = np.zeros(ga.shape, bool)
        for k in clips:
            cl |= k[2:-2, 2:-2]
        ny, nx = pp['level'].shape
        clip_frac = cl[:ny * 256, :nx * 256].reshape(ny, 256, nx, 256).mean((1, 3))
        o1 = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G1'][0]
        o2 = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G2'][0]
        delta = ((o2[0] - o1[0]) / 2.0, (o2[1] - o1[1]) / 2.0)
        g1, _ = common.lattice(cfas[0], pattern, 'G1')
        g2, _ = common.lattice(cfas[0], pattern, 'G2')
        lp = bands.lattice_powers(g1, g2, delta)
        res_g = np.array([[reg['global'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
        res_r = np.array([[reg['regional'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
        eig = np.array([[reg['eig'][(m, c)] for c in register.COLOURS] for m in range(1, 4)])
        save = {'pair_' + k: v.astype(np.float32) for k, v in pp.items()}
        save.update({'lat_' + k: v.astype(np.float32) for k, v in lp.items()
                     if k in ('cross', 'auto', 'prof_cross', 'prof_auto', 'level')})
        save.update(clip_frac=clip_frac.astype(np.float32), offsets=np.array(reg['offsets']),
                    luma_shift=np.array(reg['luma_shift']), res_global=res_g, res_regional=res_r.astype(np.float32),
                    res_eig=eig.astype(np.float32), raw_max=np.array(meta['raw_max']),
                    pattern=np.array([[c for c in row] for row in pattern]))
        for name, (t, l, h, w) in ROIS.items():
            # assembled greens are cropped by 2 px: active (y, x) is green (y - 2, x - 2)
            save['crop_%s_a' % name] = ga[t - 2:t - 2 + h, l - 2:l - 2 + w].astype(np.float32)
            save['crop_%s_b' % name] = gb[t - 2:t - 2 + h, l - 2:l - 2 + w].astype(np.float32)
            save['cfa0_%s' % name] = cfas[0][t:t + h, l:l + w].astype(np.float32)
            save['clip_%s' % name] = cl[t - 2:t - 2 + h, l - 2:l - 2 + w]
        if first:
            c0 = cfas[0]
            H, W = c0.shape
            save['preview'] = c0[:H // 8 * 8, :W // 8 * 8].reshape(H // 8, 8, W // 8, 8).mean((1, 3)).astype(np.float16)
        np.savez_compressed(str(path) + '.part.npz', **save)
        os.replace(str(path) + '.part.npz', path)
        return gi, 'ok', time.time() - t0
    except Exception:
        return gi, 'error ' + traceback.format_exc(), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('out')
    ap.add_argument('--rois', default='')
    ap.add_argument('--workers', type=int, default=5)
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--delete-after', type=float, default=0.0)
    ap.add_argument('--plant-blur', type=float, default=0.0, help='control only: Gaussian sigma (px) on both greens')
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rois = json.loads(pathlib.Path(a.rois).read_text()) if a.rois else {}
    # 2026-12-09 03:16: the host ran out of memory with three reductions beside another lane's render:
    # one reduction at a time (a lock file; a stale lock whose process is gone is taken over), 3 workers
    a.workers = min(a.workers, int(os.environ.get('RIG_REDUCE_WORKERS', '3')))
    lockf = common.SCRATCH.parent / 'reduce.lock'
    if os.environ.get('RIG_REDUCE_NOLOCK'):
        # the rig is idle and memory is free: the caller runs a bounded number of reductions in parallel
        run(a, out, rois)
        return
    while True:
        try:
            fd = os.open(str(lockf), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                import psutil
                if not psutil.pid_exists(int(lockf.read_text() or 0)):
                    lockf.unlink()
                    continue
            except (ValueError, OSError):
                pass
            time.sleep(5)
    try:
        run(a, out, rois)
    finally:
        lockf.unlink()


def run(a, out, rois):
    G = common.groups(a.folder)
    json.dump(G, open(out / 'groups.json', 'w'), indent=0)
    man = json.loads((pathlib.Path(a.folder) / 'manifest.json').read_text())
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    jobs = [(a.folder, str(out), i, g, i == 0) for i, g in enumerate(G) if g['members'] == 4 and i % a.every == 0]
    if a.limit:
        jobs = jobs[:a.limit]
    print('groups', len(G), 'jobs', len(jobs), flush=True)
    t0 = time.time()
    bad = 0
    with mp.Pool(a.workers, initializer=init, initargs=(rois, a.plant_blur)) as pool:
        for n, (gi, st, dt) in enumerate(pool.imap_unordered(work, jobs)):
            if st not in ('ok', 'exists'):
                bad += 1
            print('%d/%d group %d %s %.1f s (elapsed %.0f s)' % (n + 1, len(jobs), gi, st[:2000], dt, time.time() - t0), flush=True)
    done = sum(1 for j in jobs if (out / ('%04d.npz' % j[2])).exists())
    print('reduced', done, 'of', len(jobs), 'errors', bad, flush=True)
    if a.delete_after and a.plant_blur == 0 and bad == 0 and done == len(jobs) and len(G) == len(jobs):
        import rigx
        size = rigx.delete_capture(a.folder, a.delete_after)
        print('deleted', a.folder, size, 'bytes', flush=True)
    elif a.delete_after:
        print('NOT deleted (incomplete or errors)', flush=True)


if __name__ == '__main__':
    main()
