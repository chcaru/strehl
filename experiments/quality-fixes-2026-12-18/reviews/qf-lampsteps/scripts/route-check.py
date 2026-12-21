"""qf-review-lampsteps: check the lane's copy route on one frame, independently of the route's own assertion.

    python -I route-check.py <original .straw> <copied .straw> <expected gain>

Restores both files with the archive tool into a fresh scratch folder (a round trip through the packed copy, not the
route's in-memory buffer), decodes both with rawpy, copies raw_image_visible INSIDE the RawPy context, and checks
per CFA site of the visible area:
  - sites with the original at or over KEEP = 512 + 0.95 * (15360 - 512): unchanged;
  - sites over black and under KEEP: new - 512 == rint(g * (old - 512)) exactly, and the fitted ratio
    sum(new - 512) / sum(old - 512) per site;
  - sites at or under black: unchanged.
Also prints the black levels and white level rawpy reports for both, and the number of sites in each class.
A failing input: the same check with a wrong expected gain (g + 0.01) must report mismatches.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

ARCHIVE = 'C:/strehl-scratch/impl/wt/qf-lampsteps/target/release/strehl-raw-archive.exe'
BLACK, WHITE = 512.0, 15360.0
KEEP = BLACK + 0.95 * (WHITE - BLACK)


def decode(straw, tmp):
    d = pathlib.Path(tempfile.mkdtemp(dir=tmp))
    subprocess.run([ARCHIVE, 'restore', str(straw), '--output-dir', str(d)], check=True, capture_output=True)
    arw = next(d.glob('*.ARW'))
    with rawpy.imread(str(arw)) as r:
        vis = r.raw_image_visible.copy()
        info = (list(r.black_level_per_channel), r.white_level, r.raw_pattern.tolist())
    shutil.rmtree(d, ignore_errors=True)
    return vis.astype(np.float64), info


def main():
    old_p, new_p, g = sys.argv[1], sys.argv[2], float(sys.argv[3])
    tmp = 'C:/strehl-scratch/impl/qf-review-lampsteps/tmp'
    old, io = decode(old_p, tmp)
    new, inn = decode(new_p, tmp)
    print('original: black %s white %s pattern %s' % io)
    print('copy:     black %s white %s pattern %s' % inn)
    assert old.shape == new.shape
    for gg, label in ((g, 'expected'), (g + 0.01, 'FAILING INPUT (g + 0.01)')):
        print('--', label, 'gain %.4f' % gg)
        for sy in (0, 1):
            for sx in (0, 1):
                o, n = old[sy::2, sx::2], new[sy::2, sx::2]
                clip = o >= KEEP
                low = o <= BLACK
                mid = ~clip & ~low
                want = np.rint((o[mid] - BLACK) * gg) + BLACK
                bad = int((n[mid] != want).sum())
                ratio = (n[mid] - BLACK).sum() / (o[mid] - BLACK).sum()
                print('site y%d x%d: clipped %d (changed %d), under black %d (changed %d), scaled %d: '
                      'mismatched %d, ratio of sums %.6f' % (
                          sy, sx, int(clip.sum()), int((n[clip] != o[clip]).sum()), int(low.sum()),
                          int((n[low] != o[low]).sum()), int(mid.sum()), bad, ratio))


if __name__ == '__main__':
    main()
