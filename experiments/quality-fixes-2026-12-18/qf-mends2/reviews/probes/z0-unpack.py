"""The packed TIFFs once as arrays in the scratch, in the frame of the lane's finished arrays (row less 181, 44 columns off)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, tifffile, pathlib
O = pathlib.Path('G:/strehl-work/qf-review-mends2/out/s'); st = 'G:/strehl-work/qf-stripes/final/green-scarab-a2-no-grid-CANDIDATE-before-specks'
for n, f in {'sp1': st + '.tif', 'sp2': st + '-2.tif', 'sp3': st + '-3.tif', 'placed': 'G:/strehl-work/finals-2026-12-28/green-scarab-a2-no-grid-mended.tif'}.items():
    if not (O / f'{n}.npy').exists(): a = tifffile.imread(f); print(n, a.shape, a.dtype); np.save(O / f'{n}.npy', a[:9143, 44:44 + 6336]); del a
