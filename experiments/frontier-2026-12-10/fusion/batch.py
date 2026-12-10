"""Fusion lane: render a stack's default master, its odd/even half-stack masters and a run of single planes
through the whole stack's own geometry (STREHL_FRAME_PARITY), and keep only crops.

  python batch.py <name> <capture> <tiles.json> <first plane> <last plane> [--skip-halves]

tiles.json: [[y0, x0], ...] crop origins in master px (crop size CROP). Each render goes through render.py
(desktop settings, render.lock per render). After each render the crops are written to
C:/strehl-scratch/frontier/fusion/crops/<name>/<tag>.npy (float32, n x CROP x CROP x 3, linear master RGB) and the
master and result TIFFs are deleted. Resumable: an existing crop file skips its render.

Arms:
  def            every plane, default settings (restoration and glint layer on)
  fold           every plane, STREHL_OPTICAL_RESTORE=off (fold only; also no glint layer)
  def-even/odd   STREHL_FRAME_PARITY=even|odd, default settings
  fold-even/odd  the same, fold only
  p<k>           STREHL_FRAME_PARITY=k-k, fold only, lateral colour reused from `def`
"""
import json
import pathlib
import subprocess
import os
import sys
import time

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')
CROP = 384

name, capture, tiles_path, first, last = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
skip_halves = '--skip-halves' in sys.argv
tiles = json.load(open(tiles_path))
out_dir = SCR / 'crops' / name
out_dir.mkdir(parents=True, exist_ok=True)


def render(tag, *env):
    dst = out_dir / (tag + '.npy')
    if dst.exists():
        return True
    full = name + '-' + tag
    p = subprocess.run([sys.executable, str(HERE / 'render.py'), full, capture, '--master', *env], capture_output=True, text=True)
    print(p.stdout.strip()[-300:], p.stderr.strip()[-300:], flush=True)
    rdir = SCR / 'out' / full
    m = rdir / 'master.tiff'
    if p.returncode != 0 or not m.exists():
        print('FAILED', tag, flush=True)
        return False
    a = tifffile.memmap(str(m))
    H, W = a.shape[:2]
    stack = np.zeros((len(tiles), CROP, CROP, 3), np.float32)
    for n, (y0, x0) in enumerate(tiles):
        assert 0 <= y0 and y0 + CROP <= H and 0 <= x0 and x0 + CROP <= W, (y0, x0, H, W)
        stack[n] = a[y0:y0 + CROP, x0:x0 + CROP, :3]
    del a
    np.save(str(dst) + '.part.npy', stack)
    pathlib.Path(str(dst) + '.part.npy').replace(dst)
    for f in ('master.tiff', 'result.tiff'):
        (rdir / f).unlink(missing_ok=True)
    return True


ok = render('def')
def_log = SCR / 'out' / (name + '-def') / 'log.txt'
render('fold', 'STREHL_OPTICAL_RESTORE=off')
if not skip_halves:
    for par in ('even', 'odd'):
        render('def-' + par, 'STREHL_FRAME_PARITY=' + par)
        render('fold-' + par, 'STREHL_FRAME_PARITY=' + par, 'STREHL_OPTICAL_RESTORE=off')
# single planes: a few per hold of render.lock (each is a 3 s fold inside a 40 s start-up; taking the lock
# once per plane loses most races against lanes that hold it for minutes)
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
todo = [k for k in range(first, last + 1) if not (out_dir / ('p%03d.npy' % k)).exists()]
CHUNK = 4
for c0 in range(0, len(todo), CHUNK):
    chunk = todo[c0:c0 + CHUNK]
    while True:
        while QUIET.exists() or RENDER_LOCK.exists():
            time.sleep(0.02)
        try:
            fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            continue
        os.write(fd, ('frontier-fusion %s planes %d-%d %s\n' % (name, chunk[0], chunk[-1], time.strftime('%Y-%m-%d %H:%M:%S'))).encode())
        os.close(fd)
        if QUIET.exists():
            RENDER_LOCK.unlink(missing_ok=True)
            continue
        break
    try:
        os.environ['FUSION_LOCK_HELD'] = '1'
        for k in chunk:
            render('p%03d' % k, 'STREHL_FRAME_PARITY=%d-%d' % (k, k), 'STREHL_OPTICAL_RESTORE=off',
                   'STREHL_REUSE_CA_FROM=' + str(def_log))
    finally:
        os.environ.pop('FUSION_LOCK_HELD', None)
        RENDER_LOCK.unlink(missing_ok=True)
print('batch done', flush=True)
