"""One window of one stack, opened up: the placed planes as the fold sees them, the plane the merge took at each scale, and the master's crop, as plain arrays.

    python -B window.py <capture folder> <warp map> <out folder> <x,y,w,h> [x,y,w,h ...] [--set NAME=VALUE ...] [--exe <program>] [--upright]

Rectangles are in the master's own px (--upright: in the picture turned a quarter to the left, as the crops of these lanes are named). They are widened to whole blocks of
256 px and by 256 px a side, since the coarse scales look that far. Whole stack, on the card, under the shared lock (render.py).

WRITTEN, a folder w0, w1, ... for each rectangle, native .npy (read planes.npy with mmap_mode='r'):
  window.json         rect_px (the widened rectangle, master px), asked_px, rect_half_px, stride of the scales, plane numbers with their first frame, beta and power of the
                      weights by scale, the switches, the program's SHA-256
  planes.npy          (plane, 13, h, w) f32, DN above black, placed: twelve site planes and the luma's noise variance. h and w are half the master's: each colour is measured at all
                      four px of every 2 x 2. fold.picture(planes[j][:12]) puts them into the picture's px, 3 x 2h x 2w. Camera colour, no white balance
  fold.npy            (3, 2h, 2w) the fold as the program's card left it, in the picture's px, DN, camera colour: before the glint layer, the restoration and the colour finish
  fold-planes.npy, blend-<k>.npy     the same as twelve planes; the program's own maps of how far a scale trusts its choice (1) or takes the mean of all planes (0)
  took-<k>.npy        (3, h', w') f32 at scale k: the plane with the most weight (-1: none, the mean of all is used), the mean plane by weight, the spread by weight.
                      Scale k's px (i, j) lies at master px x0 + 2 * 2^k * j, y0 + 2 * 2^k * i. Scale 7 is the base
  weights-<k>.npy     with --weights: (plane, h', w') the fold's weight of every plane, before the haze rule's gains
  master.npy          (3, 2h, 2w) the finished linear master's crop, linear sRGB
Where the last clamp wrote the px: fold-planes == planes[:, :12].min(0) (or max), to the bit.

WHAT A LANE MUST KNOW
  - The program must be built from a tree with crates/strehl-gpu/src/fold-dump.rs. STREHL_FOLD_DUMP unset, that code lays out nothing and runs nothing.
  - Everything comes out of the one run that made the master: the card's own weights, and the haze rule's gains by the engine's own functions from the evidence the card filed.
    'took' knows today's fold and STREHL_PYRAMID_COARSE_EVIDENCE. A new rule that changes weights AFTER the fold (at the finish) must be added to took() in that file.
  - Planes hold everything done to a frame before the fold: the four shots joined, the short exposures joined in, the placement, the flat field. Not the glint layer.
  - Four-shot or carried-colour stacks on the card only (twelve planes). Not tried on others. The processor's fold writes nothing.
Costs are in the record, qf-pitfloor.md.
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys
import time

import numpy as np
import tifffile

import render


def widen(r):
    x, y, w, h = r
    a, b = max(x // 2 - 128, 0) // 128 * 128, max(y // 2 - 128, 0) // 128 * 128
    c, d = min(-(-(x + w) // 2 + 0) + 128, 4752), min((y + h + 1) // 2 + 128, 3168)
    c, d = min(-(-c // 128) * 128, 4752), min(-(-d // 128) * 128, 3168)
    return a, b, c - a, d - b


def main():
    a = argparse.ArgumentParser()
    a.add_argument('capture'), a.add_argument('map'), a.add_argument('out', type=pathlib.Path), a.add_argument('rects', nargs='+')
    a.add_argument('--set', nargs='*', default=[]), a.add_argument('--exe', default=str(render.S / 'bin/strehl-fold-dump.exe')), a.add_argument('--upright', action='store_true'), a.add_argument('--weights', action='store_true')
    a = a.parse_args()
    asked = [tuple(map(int, r.split(','))) for r in a.rects]
    if a.upright:
        asked = [(9504 - y - h, x, h, w) for x, y, w, h in asked]
    R = [widen(r) for r in asked]
    a.out.mkdir(parents=True, exist_ok=True)
    tmp, work = a.out / 'tmp', a.out / 'work'
    for d in (tmp, work):
        shutil.rmtree(d, ignore_errors=True)
    work.mkdir()
    shutil.copyfile(a.map, work / 'warpmap.txt')
    env = render.clean() | render.ENV | dict(s.split('=', 1) for s in a.set)
    env |= dict(STREHL_CACHE_DIR=str(work / 'cache'), STREHL_WARPMAP=str(work / 'warpmap.txt'), STREHL_FOLD_DUMP=str(tmp), STREHL_FOLD_DUMP_RECTS=';'.join('%d,%d,%d,%d' % r for r in R))
    t0 = time.time()
    rc = render.job('window ' + a.out.name, 27, [a.exe, 'stack', a.capture, '--merge', 'pyramid', '--srgb', '--out', a.out / 'result.tiff', '--linear-master', a.out / 'master.tiff'], env, a.out / 'render.log')
    (a.out / 'result.tiff').unlink(missing_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    if rc:
        sys.exit('render: exit %s, see %s' % (rc, a.out / 'render.log'))
    pack(a.out, asked, R, a.exe, {k: v for k, v in env.items() if k.startswith('STREHL') and 'FOLD_DUMP' not in k and 'CACHE' not in k}, a.capture, a.weights)
    print('render and arrays, wall %.0f s (not a timing)' % (time.time() - t0))


def pack(out, asked, R, exe, switches, capture, weights):
    """The hook's files to arrays."""
    import fold
    tmp = out / 'tmp'
    nums = lambda q: [float(v) for v in q.split(',')]      # noqa: E731
    t = open(tmp / 'fold-dump.txt').read()
    fr = [(nums(b), nums(p)) for b, p in re.findall(r'^frame \d+ beta \[(.*?)\] p \[(.*?)\]', t, re.M)]
    ruled = {int(r): eval(q) for r, q in re.findall(r'^rect (\d+) .* rule (\[.*\])', t, re.M)}
    n = len(fr)
    master = tifffile.memmap(out / 'master.tiff', mode='r')
    g = out / 'result.four-shot-groups.json'
    names = [re.split(r'[\\/]', q['member1'])[-1] for q in json.load(open(g))['groups']] if g.exists() else None
    for r, (x, y, w, h) in enumerate(R):
        d = out / ('w%d' % r)
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        sz = [(-(-(y + h) // 2 ** k) - (y >> k), -(-(x + w) // 2 ** k) - (x >> k)) for k in range(8)]
        maps = [(k, what, a * b) for k, (a, b) in enumerate(sz) for what in (('weights', 'evidence') if k in ruled[r] else ('weights',))]
        rec = np.memmap(tmp / ('r%d-frames.f32' % r), '<f4', 'r').reshape(n, 13 * h * w + sum(q for *_, q in maps))
        A = np.lib.format.open_memmap(d / 'planes.npy', 'w+', np.float32, (n, 13, h, w))
        for j in range(n):
            A[j] = rec[j, :13 * h * w].reshape(13, h, w)
        A.flush()
        at = 13 * h * w
        for k, what, q in maps:
            if weights:
                np.save(d / ('%s-%d.npy' % (what, k)), rec[:, at:at + q].reshape(n, *sz[k]))
            at += q
        del rec, A
        v = np.fromfile(tmp / ('r%d-finish.f32' % r), '<f4')
        np.save(d / 'fold-planes.npy', v[:12 * h * w].reshape(12, h, w))
        np.save(d / 'fold.npy', fold.picture(v[:12 * h * w].reshape(12, h, w)))
        took, at, a3 = np.fromfile(tmp / ('r%d-took.f32' % r), '<f4'), 12 * h * w, 0
        for k, (a, b) in enumerate(sz):
            np.save(d / ('blend-%d.npy' % k), v[at:at + a * b].reshape(a, b))
            np.save(d / ('took-%d.npy' % k), took[a3:a3 + 3 * a * b].reshape(3, a, b))
            at, a3 = at + a * b, a3 + 3 * a * b
        assert at == len(v) and a3 == len(took), 'the files do not have the sizes expected'
        np.save(d / 'master.npy', np.moveaxis(np.asarray(master[2 * y:2 * (y + h), 2 * x:2 * (x + w)]), 2, 0))
        json.dump(dict(rect_px=[2 * x, 2 * y, 2 * w, 2 * h], asked_px=asked[r], rect_half_px=[x, y, w, h], stride_px=[2 ** (k + 1) for k in range(8)], capture=str(capture),
                       planes=names or n, beta_and_power=fr, switches=switches, program_sha256=hashlib.sha256(open(exe, 'rb').read()).hexdigest()), open(d / 'window.json', 'w'), indent=1)
    shutil.rmtree(tmp)


if __name__ == '__main__':
    main()
