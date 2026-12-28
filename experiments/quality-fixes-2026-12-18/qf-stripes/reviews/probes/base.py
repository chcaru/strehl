"""The reviewer's ground: guard, the bench of the reviewed tree, the pictures. Read only outside qf-review-stripes."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
import json, pathlib, numpy as np, cv2, tifffile
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-stripes/scripts')
import bench; from bench import stripes
T = sys.modules['bench.stripes']; G = pathlib.Path('G:/strehl-work'); R = G / 'qf-review-stripes'; A_ = G / 'qf-stripes'
CH = G / 'finals-2026-12-26/green-scarab-a2.tif'; NEW = G / 'finals-2026-12-27/green-scarab-a2-glints.tif'; CAND = A_ / 'final/green-scarab-a2-no-grid-CANDIDATE.tif'
BCH = G / 'finals-2026-12-26/sternocera-b-deep.tiff'; BNEW = G / 'finals-2026-12-27/black-jewel-beetle-CANDIDATE/sternocera-b-deep-newer-merge.tif'
C27 = G / 'qf-c27/masters'; MCH = C27 / 'green-scarab/ring-floor-hits/master.tiff'; MNEW = G / 'qf-scarabglints/mixed-final/master.tiff'; MCAND = A_ / 'final/merge/master.tiff'
ON = next((G / 'qf-scarabglints/whole/green-scarab').glob('hand-*')) / 'master.tiff'; PIT = G / 'qf-pitcard/whole/scarab-cure3/master.tiff'
def pic(f):
    """The finished picture as a file mapped in my scratch, [y, x, 3] u16."""
    n = R / 'out' / (pathlib.Path(f).stem + '.npy')
    if not n.exists(): np.save(n, tifffile.imread(f))
    return np.load(n, mmap_mode='r')
