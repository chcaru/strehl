"""Review of qf-closeupp0: the black snout and the eye, close-up against published: what is exactly black, and how dark it was.
python -I darkpart.py <survey master> <survey finished> <published master> <published finished> <reg>"""
import json, sys
import cv2, numpy as np, tifffile
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
ms, mp = (tifffile.imread(sys.argv[i]).max(-1) for i in (1, 3)); fs, fp = (P.load(sys.argv[i]).max(-1) for i in (2, 4)); M = np.array(json.load(open(sys.argv[5]))['M_close_to_wide'])
w = lambda a: cv2.warpAffine(np.ascontiguousarray(a), M, (9504, 6336), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
mp, fp = w(mp), w(fp)
for n, (x0, y0, x1, y1) in {'black of the snout': (4900, 5600, 7700, 5950), 'eye': (5000, 4850, 5650, 5100), 'mouth end': (7550, 4750, 7850, 5000), 'wing case at the left': (0, 5000, 500, 5400)}.items():
    c = np.s_[y0:y1, x0:x1]
    for k, m, f in (('close-up', ms, fs), ('published', mp, fp)):
        print('%-22s %-10s exactly black %.3f, under 0.05 nits %.3f; brightest channel of the master: 10 %% %.6f, median %.6f, 90 %% %.6f; finished median %.2f nits, 90 %% %.2f' % (n, k, (f[c] <= 0).mean(), (f[c] < .05).mean(), *np.percentile(m[c], [10, 50, 90]), np.median(f[c]), np.percentile(f[c], 90)))
