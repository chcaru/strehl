import json, numpy as np, pathlib
H = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); d = pathlib.Path('G:/strehl-work/qf-pitfit/folds/p3-scarab-pits'); e = np.fromfile(d / 'light-processor.f32', '<f4').reshape(12, 900, 1002); p = np.load(H / 'scarab-page.npy'); q = np.abs(e - p).max(0); L = np.load(H / 'scarab-loose-0.npy'); from numpy.lib.stride_tricks import sliding_window_view as sw
L5 = sw(np.pad(L, 2), (5, 5)).any((-1, -2)); far = q > 2; print('sites over 2 DN: %d, of which with a sample beside them that only a plane without weight let in: %.2f (all sites %.2f)' % (far.sum(), L5[far].mean(), L5.mean()))
i = np.argwhere(far); print(i[:12].tolist(), p.max(0)[far][:12])
