"""Review of qf-closeupp0: which recipe is the published file's?
python -I pubdiff.py <published avif> label=<avif> ... : difference in PQ, and stops by brightness; lit px only for the stops"""
import sys
import cv2, numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupp0/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
a = P.load(sys.argv[1]); la = a @ P.LUM; ka = P.pq_enc(la)
for s in sys.argv[2:]:
    n, p = s.split('=', 1); b = P.load(p); lb = b @ P.LUM; d = np.abs(P.pq_enc(lb) - ka)
    q = (la > .5) & (lb > .5); e = np.log2(lb[q] / la[q])
    print('%s: PQ difference median %.5f, 99 %% %.5f, largest %.3f; px over 0.01: %.4f; lit px in stops: median %+.2f, 5 %% %+.2f, 95 %% %+.2f, spread %.2f' % (n, np.median(d), np.percentile(d, 99), d.max(), (d > .01).mean(), np.median(e), *np.percentile(e, [5, 95]), e.std()))
    # local contrast: log luminance less its 24 px blur, spread over lit px
    f = lambda l: np.log2(np.maximum(l, .05)); g = lambda l: f(l) - cv2.GaussianBlur(f(l), (0, 0), 24)
    ga, gb = g(la)[q], g(lb)[q]
    print('   spread of log light within 24 px, published %.3f, %s %.3f' % (ga.std(), n, gb.std()))
    t = np.digitize(np.log2(la[q]), np.arange(-1, 10))
    print('   by published brightness (nits from): ' + ', '.join('%.1f: %+.2f' % (2.0 ** (k - 2), np.median(e[t == k])) for k in range(1, 12) if (t == k).sum() > 1000))
