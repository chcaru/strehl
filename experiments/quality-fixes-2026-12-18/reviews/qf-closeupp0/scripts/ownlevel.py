"""Review of qf-closeupp0: finished light, close-up against published, cell by cell over the animal (64 px of the close-up).
python -I ownlevel.py <published avif> <reg> label=<avif> ..."""
import json, sys
import cv2, numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
M = np.array(json.load(open(sys.argv[2]))['M_close_to_wide']); N = 64
c = lambda a: a[:6336 // N * N].reshape(6336 // N, N, 9504 // N * N // N if 0 else -1, 1) if 0 else cv2.resize(a, (9504 // N, 6336 // N), interpolation=cv2.INTER_AREA)
p = c(cv2.warpAffine(P.load(sys.argv[1]) @ P.LUM, M, (9504, 6336), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP))
for s in sys.argv[3:]:
    n, f = s.split('=', 1); q = c(P.load(f) @ P.LUM); l = (p > 2) & (q > 2); e = np.log2(q / p)[l]
    print('%-18s over published: median %+.2f stops, of the sums %+.2f, 10 %% %+.2f, 90 %% %+.2f (%d cells)' % (n, np.median(e), np.log2(q[l].sum() / p[l].sum()), *np.percentile(e, [10, 90]), l.sum()))
